from fastapi import FastAPI, UploadFile, File, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from sqlalchemy import select, func
import fitz, hashlib, os, re
from .database import Base, engine, get_db
from .models import *
from .schemas import *
from .auth import *
from .gemini import gemini
from .config import validate_production_settings

validate_production_settings()
Base.metadata.create_all(engine)
os.makedirs('uploads',exist_ok=True)
app=FastAPI(title='GapFinder AI',version='1.0')
_default_origins='http://localhost:5173,http://127.0.0.1:5173,http://localhost:5174,http://127.0.0.1:5174'
_allowed_origins=[origin.strip() for origin in os.getenv('CORS_ORIGINS',_default_origins).split(',') if origin.strip()]
app.add_middleware(CORSMiddleware,allow_origins=_allowed_origins,allow_credentials=True,allow_methods=['*'],allow_headers=['*'])

@app.get('/')
def root():
    return {'name':'GapFinder AI','api':'/docs','health':'/api/v1/health'}

@app.get('/api/v1/health')
def health(): return {'status':'ok','database':'connected','gemini_configured':bool(gemini.available)}

@app.post('/api/v1/auth/register')
def register(data:Register,db:Session=Depends(get_db)):
    if db.scalar(select(User).where(User.email==data.email.lower())): raise HTTPException(409,'Email already registered')
    u=User(name=data.name,email=data.email.lower(),password_hash=hash_password(data.password)); db.add(u); db.commit(); db.refresh(u)
    return {'access_token':create_token(u.id),'token_type':'bearer','user':{'id':u.id,'name':u.name,'email':u.email}}
@app.post('/api/v1/auth/login')
def login(data:Login,db:Session=Depends(get_db)):
    u=db.scalar(select(User).where(User.email==data.email.lower()))
    if not u or not verify_password(data.password,u.password_hash): raise HTTPException(401,'Invalid email or password')
    return {'access_token':create_token(u.id),'token_type':'bearer','user':{'id':u.id,'name':u.name,'email':u.email}}
@app.post('/api/v1/auth/logout')
def logout(user=Depends(get_current_user)): return {'ok':True}
@app.get('/api/v1/auth/me')
def me(user=Depends(get_current_user)): return {'id':user.id,'name':user.name,'email':user.email}

@app.post('/api/v1/documents/upload')
async def upload(kind:str='textbook',file:UploadFile=File(...),user=Depends(get_current_user),db:Session=Depends(get_db)):
    if not file.filename.lower().endswith(('.pdf','.txt')): raise HTTPException(400,'Only PDF and plain-text documents are accepted')
    content=await file.read()
    if len(content)>20*1024*1024: raise HTTPException(413,'Maximum file size is 20 MB')
    digest=hashlib.sha256(content).hexdigest()
    existing=db.scalar(select(Document).where(Document.user_id==user.id,Document.file_path==digest))
    if existing:
        return {'id':existing.id,'filename':existing.filename,'status':existing.status,'duplicate':True,'message':'Duplicate document detected'}
    path=os.path.join('uploads',f'{uid()}_{file.filename}')
    open(path,'wb').write(content)
    text=''
    if file.filename.lower().endswith('.pdf'):
        try:
            pdf=fitz.open(stream=content,filetype='pdf')
            pages=[]
            for i,page in enumerate(pdf,1):
                t=page.get_text('text').strip()
                if t: pages.append(f'[Page {i}]\n{t}')
            text='\n\n'.join(pages)
        except Exception as e: raise HTTPException(400,f'Unable to read PDF: {e}')
    else: text=content.decode('utf-8','replace')
    if not text.strip():
        d=Document(user_id=user.id,filename=file.filename,kind=kind,status='ocr_required',file_path=digest,text=''); db.add(d); db.commit(); db.refresh(d)
        return {'id':d.id,'filename':d.filename,'status':'ocr_required','duplicate':False,'message':'No extractable text; OCR is required'}
    d=Document(user_id=user.id,filename=file.filename,kind=kind,status='completed',file_path=digest,text=text); db.add(d); db.flush()
    paragraphs=re.split(r'\n\s*\n',text)
    for i,p in enumerate(paragraphs):
        p=p.strip()
        if p:
            page_match=re.search(r'^\[Page (\d+)\]',p)
            page=int(page_match.group(1)) if page_match else 1
            db.add(DocumentChunk(document_id=d.id,user_id=user.id,page_number=page,text=p[:5000]))
    db.commit(); db.refresh(d)
    return {'id':d.id,'filename':d.filename,'status':d.status,'duplicate':False}

@app.get('/api/v1/documents')
def docs(user=Depends(get_current_user),db:Session=Depends(get_db)): return [{'id':d.id,'filename':d.filename,'kind':d.kind,'status':d.status,'created_at':d.created_at.isoformat()} for d in db.scalars(select(Document).where(Document.user_id==user.id).order_by(Document.created_at.desc()))]
@app.get('/api/v1/documents/{id}')
def doc(id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    d=db.get(Document,id)
    if not d or d.user_id!=user.id: raise HTTPException(404,'Document not found')
    return {'id':d.id,'filename':d.filename,'kind':d.kind,'status':d.status,'text':d.text[:5000] if d.text else ''}
@app.get('/api/v1/documents/{id}/status')
def doc_status(id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    d=db.get(Document,id)
    if not d or d.user_id!=user.id: raise HTTPException(404,'Document not found')
    return {'id':d.id,'status':d.status}
@app.delete('/api/v1/documents/{id}')
def delete_doc(id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    d=db.get(Document,id)
    if not d or d.user_id!=user.id: raise HTTPException(404,'Document not found')
    db.delete(d); db.commit(); return {'ok':True}

@app.get('/api/v1/topics')
def topics(user=Depends(get_current_user),db:Session=Depends(get_db)):
    return [{'id':t.id,'subject':t.subject,'name':t.name,'parent_id':t.parent_id,'evidence':t.evidence or []} for t in db.scalars(select(Topic).where(Topic.user_id==user.id))]
@app.post('/api/v1/topics/analyze')
def analyze_topics(document_id:str|None=None,user=Depends(get_current_user),db:Session=Depends(get_db)):
    docs=db.scalars(select(Document).where(Document.user_id==user.id,Document.status=='completed')).all()
    if document_id:
        docs=[d for d in docs if d.id==document_id]
    if not docs: raise HTTPException(400,'Upload a completed document before analyzing topics')
    text='\n'.join(d.text or '' for d in docs)
    result=gemini.extract_topics(text)
    if not result:
        # Deterministic fallback based on document headings and safe generic labels
        lines=[re.sub(r'\s+',' ',l).strip(' #-') for l in text.splitlines()]
        names=[]
        for l in lines:
            if 3<len(l)<90 and re.search(r'[A-Za-z]',l): names.append(l)
        names=list(dict.fromkeys(names))[:8]
        result={'subject':'Uploaded Subject','topics':names or ['Main Concepts','Key Definitions','Practice Questions']}
    subject=result.get('subject','Uploaded Subject')
    subject_topic=Topic(user_id=user.id,subject=subject,name=subject)
    db.add(subject_topic); db.flush()
    for name in result.get('topics',[]):
        evidence=[{'document':d.filename,'page':c.page_number,'text':c.text[:300],'citation':f"[{d.filename}, Page {c.page_number}]"} for d in docs for c in d.chunks if name.lower() in c.text.lower()][:3]
        db.add(Topic(user_id=user.id,subject=subject,name=str(name)[:200],parent_id=subject_topic.id,evidence=evidence))
    db.commit()
    return topics(user,db)
@app.patch('/api/v1/topics/{id}')
def update_topic(id:str,data:TopicUpdate,user=Depends(get_current_user),db:Session=Depends(get_db)):
    t=db.get(Topic,id)
    if not t or t.user_id!=user.id: raise HTTPException(404,'Topic not found')
    if data.name: t.name=data.name
    if data.subject: t.subject=data.subject
    db.commit(); return {'id':t.id,'subject':t.subject,'name':t.name,'parent_id':t.parent_id,'evidence':t.evidence or []}

@app.post('/api/v1/retrieval/search')
def retrieval(query:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    chunks=db.scalars(select(DocumentChunk).where(DocumentChunk.user_id==user.id)).all()
    terms=[x.lower() for x in re.findall(r'[a-zA-Z]{3,}',query)]
    scored=[]
    for c in chunks:
        text=c.text.lower(); score=sum(text.count(t) for t in terms)
        if score: scored.append((score,c))
    scored.sort(key=lambda x:x[0],reverse=True)
    out=[]
    for _,c in scored[:10]:
        d=db.get(Document,c.document_id)
        if d: out.append({'chunk_id':c.id,'text':c.text,'document':d.filename,'page':c.page_number,'citation':f'[{d.filename}, Page {c.page_number}]'})
    if not out: return {'results':[],'answer':'Insufficient information in your uploaded study material to provide a reliable answer.'}
    context='\n'.join(r['citation']+' '+r['text'] for r in out[:5])
    return {'results':out,'answer':gemini.answer(query,context)}

@app.post('/api/v1/quizzes/generate')
def generate_quiz(data:QuizGenerate,user=Depends(get_current_user),db:Session=Depends(get_db)):
    chunks=db.scalars(select(DocumentChunk).where(DocumentChunk.user_id==user.id)).all()
    if not chunks: raise HTTPException(400,'Upload and process a document before generating a quiz')
    context='\n'.join(f'[{c.id}] {c.text[:700]}' for c in chunks[:12])
    generated=gemini.generate_quiz(context,data.count)
    if not generated:
        generated=[]
        for i,c in enumerate(chunks[:data.count]):
            sentence=re.split(r'[.!?]',c.text.strip())[0][:160]
            if not sentence: continue
            generated.append({'topic':'Uploaded Material','subtopic':'Key concept','difficulty':['easy','medium','hard'][i%3],'type':'conceptual','question':f'Explain this concept from your study material: {sentence}','answer':sentence,'options':None,'explanation':sentence,'rubric':'State the key concept supported by the source.','citations':[{'chunk_id':c.id,'citation':'source chunk'}]})
    q=Quiz(user_id=user.id,title='Grounded Diagnostic Assessment'); db.add(q); db.flush()
    for item in generated:
        db.add(QuizQuestion(quiz_id=q.id,topic_name=item.get('topic','Uploaded Material'),difficulty=item.get('difficulty','medium'),kind=item.get('type','conceptual'),text=item['question'],options=item.get('options'),answer=item.get('answer',''),explanation=item.get('explanation',''),rubric=item.get('rubric',''),citations=item.get('citations',[])))
    db.commit(); db.refresh(q)
    return get_quiz(q.id,user,db)
@app.get('/api/v1/quizzes')
def quizzes(user=Depends(get_current_user),db:Session=Depends(get_db)): return [{'id':q.id,'title':q.title,'status':q.status,'question_count':len(q.questions)} for q in db.scalars(select(Quiz).where(Quiz.user_id==user.id).order_by(Quiz.created_at.desc()))]
@app.get('/api/v1/quizzes/{id}')
def get_quiz(id:str,user=Depends(get_current_user),db:Session=Depends(get_db)):
    q=db.get(Quiz,id)
    if not q or q.user_id!=user.id: raise HTTPException(404,'Quiz not found')
    return {'id':q.id,'title':q.title,'questions':[{'id':x.id,'topic':x.topic_name,'difficulty':x.difficulty,'type':x.kind,'question':x.text,'options':x.options} for x in q.questions]}
@app.post('/api/v1/quizzes/{id}/submit')
def submit_quiz(id:str,data:QuizSubmit,user=Depends(get_current_user),db:Session=Depends(get_db)):
    q=db.get(Quiz,id)
    if not q or q.user_id!=user.id: raise HTTPException(404,'Quiz not found')
    total=len(q.questions); correct=0; details=[]
    for x in q.questions:
        ans=str(data.answers.get(x.id,'')).strip(); ok=(x.kind=='mcq' and ans.lower()==str(x.answer).strip().lower()) or (x.kind!='mcq' and bool(ans) and ans.lower() in str(x.answer).lower())
        if ok: correct+=1
        details.append({'question_id':x.id,'topic':x.topic_name,'correct':ok,'answer':ans,'correct_answer':x.answer,'explanation':x.explanation,'citations':x.citations or []})
    score=round(correct/total*100,1) if total else 0
    db.add(QuizAttempt(quiz_id=id,user_id=user.id,score=score,answers=details)); db.commit()
    return {'score':score,'correct':correct,'total':total,'details':details}

@app.get('/api/v1/diagnosis')
def diagnosis(user=Depends(get_current_user),db:Session=Depends(get_db)):
    attempts=db.scalars(select(QuizAttempt).where(QuizAttempt.user_id==user.id).order_by(QuizAttempt.created_at)).all()
    groups={}
    for a in attempts:
        for d in (a.answers or []):
            groups.setdefault(d['topic'],[]).append(d)
    out=[]
    for topic,items in groups.items():
        correct=sum(1 for i in items if i['correct']); mastery=round(100*(0.35+0.65*(correct/len(items))),1)
        status='INSUFFICIENT DATA' if len(items)<2 else ('WEAK' if mastery<55 else 'MEDIUM' if mastery<78 else 'STRONG')
        out.append({'topic':topic,'mastery':mastery,'status':status,'attempted':len(items),'correct':correct,'incorrect':len(items)-correct,'reason':f'{correct} of {len(items)} answers were correct across recorded quiz attempts.','action':'Revise this topic with source citations, then retake a targeted quiz.'})
    return {'topics':out,'overall_mastery':round(sum(x['mastery'] for x in out)/len(out),1) if out else 0}
@app.post('/api/v1/revision-plans/generate')
def revision(user=Depends(get_current_user),db:Session=Depends(get_db)):
    p=RevisionPlan(user_id=user.id,title='Adaptive Five-Day Revision Plan'); db.add(p); db.flush()
    report=diagnosis(user,db); weak=[t for t in report['topics'] if t['status']=='WEAK'] or report['topics'][:3]
    names=[t['topic'] for t in weak][:5] or ['Uploaded Material']
    for i,name in enumerate(names): db.add(RevisionTask(plan_id=p.id,topic_name=name,day=(i%5)+1,action=f'Review source material for {name}, complete one practice exercise, and retake a targeted quiz.'))
    db.commit(); db.refresh(p)
    return {'id':p.id,'title':p.title,'tasks':[{'id':t.id,'topic':t.topic_name,'day':t.day,'action':t.action,'completed':t.completed} for t in db.scalars(select(RevisionTask).where(RevisionTask.plan_id==p.id))]}
@app.get('/api/v1/revision-plans')
def revisions(user=Depends(get_current_user),db:Session=Depends(get_db)):
    plans=[]
    for p in db.scalars(select(RevisionPlan).where(RevisionPlan.user_id==user.id).order_by(RevisionPlan.created_at.desc())):
        plans.append({'id':p.id,'title':p.title,'tasks':[{'id':t.id,'topic':t.topic_name,'day':t.day,'action':t.action,'completed':t.completed} for t in db.scalars(select(RevisionTask).where(RevisionTask.plan_id==p.id))]})
    return plans
@app.patch('/api/v1/revision-tasks/{id}')
def task_update(id:str,completed:bool,user=Depends(get_current_user),db:Session=Depends(get_db)):
    t=db.get(RevisionTask,id)
    if not t: raise HTTPException(404,'Task not found')
    p=db.get(RevisionPlan,t.plan_id)
    if not p or p.user_id!=user.id: raise HTTPException(404,'Task not found')
    t.completed=completed; db.commit(); return {'id':t.id,'completed':t.completed}
@app.post('/api/v1/tutor/ask')
def tutor(data:TutorAsk,user=Depends(get_current_user),db:Session=Depends(get_db)):
    r=retrieval(data.question,user,db)
    if r['results']: return {'answer':gemini.answer(f'Explain {data.topic}. {data.question}', '\n'.join(x['citation']+' '+x['text'] for x in r['results'][:5])), 'citations':r['results'][:5]}
    return {'answer':'Insufficient information in your uploaded study material to provide a reliable answer.','citations':[]}
@app.get('/api/v1/analytics/dashboard')
def dashboard(user=Depends(get_current_user),db:Session=Depends(get_db)):
    report=diagnosis(user,db); topics_count=db.scalar(select(func.count(Topic.id)).where(Topic.user_id==user.id)) or 0
    attempts=db.scalar(select(func.count(QuizAttempt.id)).where(QuizAttempt.user_id==user.id)) or 0
    return {'overall_mastery':report['overall_mastery'],'total_subjects':len(set(t.subject for t in db.scalars(select(Topic).where(Topic.user_id==user.id)).all())),'uploaded_documents':db.scalar(select(func.count(Document.id)).where(Document.user_id==user.id)) or 0,'completed_quizzes':attempts,'weak_topics':sum(t['status']=='WEAK' for t in report['topics']),'medium_topics':sum(t['status']=='MEDIUM' for t in report['topics']),'strong_topics':sum(t['status']=='STRONG' for t in report['topics']),'topics':report['topics'],'recent_attempts':[{'score':a.score,'created_at':a.created_at.isoformat()} for a in db.scalars(select(QuizAttempt).where(QuizAttempt.user_id==user.id).order_by(QuizAttempt.created_at.desc()).limit(5))]}
@app.get('/api/v1/analytics/progress')
def progress(user=Depends(get_current_user),db:Session=Depends(get_db)):
    return [{'date':a.created_at.strftime('%Y-%m-%d'),'score':a.score} for a in db.scalars(select(QuizAttempt).where(QuizAttempt.user_id==user.id).order_by(QuizAttempt.created_at))]

_dist = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'frontend', 'dist'))
if not os.path.isdir(_dist):
    _dist = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'frontend', 'dist'))

@app.get('/{full_path:path}', include_in_schema=False)
def spa(full_path: str):
    if full_path.startswith('api/'):
        raise HTTPException(404, 'Not Found')
    candidate = os.path.join(_dist, full_path)
    if full_path and os.path.isfile(candidate):
        return FileResponse(candidate)
    index = os.path.join(_dist, 'index.html')
    if os.path.isfile(index):
        return FileResponse(index)
    raise HTTPException(404, 'Frontend build not found')
