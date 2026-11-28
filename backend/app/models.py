import uuid, enum
from datetime import datetime
from sqlalchemy import String, Text, Integer, Float, Boolean, ForeignKey, JSON, DateTime, Enum
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .database import Base

def uid(): return str(uuid.uuid4())

class User(Base):
    __tablename__='users'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    email:Mapped[str]=mapped_column(String,unique=True,index=True)
    name:Mapped[str]=mapped_column(String)
    password_hash:Mapped[str]=mapped_column(String)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    documents:Mapped[list['Document']]=relationship(back_populates='owner',cascade='all, delete-orphan')

class Document(Base):
    __tablename__='documents'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    filename:Mapped[str]=mapped_column(String)
    kind:Mapped[str]=mapped_column(String,default='textbook')
    status:Mapped[str]=mapped_column(String,default='processing')
    file_path:Mapped[str]=mapped_column(String)
    text:Mapped[str|None]=mapped_column(Text,nullable=True)
    duplicate_of:Mapped[str|None]=mapped_column(String,nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    owner:Mapped['User']=relationship(back_populates='documents')
    chunks:Mapped[list['DocumentChunk']]=relationship(back_populates='document',cascade='all, delete-orphan')

class DocumentChunk(Base):
    __tablename__='document_chunks'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    document_id:Mapped[str]=mapped_column(ForeignKey('documents.id'),index=True)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    page_number:Mapped[int]=mapped_column(Integer,default=1)
    section_title:Mapped[str|None]=mapped_column(String,nullable=True)
    topic_id:Mapped[str|None]=mapped_column(String,nullable=True)
    text:Mapped[str]=mapped_column(Text)
    document:Mapped['Document']=relationship(back_populates='chunks')

class Topic(Base):
    __tablename__='topics'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    subject:Mapped[str]=mapped_column(String)
    name:Mapped[str]=mapped_column(String)
    parent_id:Mapped[str|None]=mapped_column(ForeignKey('topics.id'),nullable=True)
    evidence:Mapped[list|None]=mapped_column(JSON,nullable=True)

class Quiz(Base):
    __tablename__='quizzes'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    title:Mapped[str]=mapped_column(String)
    status:Mapped[str]=mapped_column(String,default='active')
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
    questions:Mapped[list['QuizQuestion']]=relationship(back_populates='quiz',cascade='all, delete-orphan')

class QuizQuestion(Base):
    __tablename__='quiz_questions'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    quiz_id:Mapped[str]=mapped_column(ForeignKey('quizzes.id'),index=True)
    topic_id:Mapped[str|None]=mapped_column(String,nullable=True)
    topic_name:Mapped[str]=mapped_column(String)
    difficulty:Mapped[str]=mapped_column(String)
    kind:Mapped[str]=mapped_column(String,default='mcq')
    text:Mapped[str]=mapped_column(Text)
    options:Mapped[list|None]=mapped_column(JSON,nullable=True)
    answer:Mapped[str]=mapped_column(Text)
    explanation:Mapped[str]=mapped_column(Text)
    rubric:Mapped[str|None]=mapped_column(Text,nullable=True)
    citations:Mapped[list|None]=mapped_column(JSON,nullable=True)
    quiz:Mapped['Quiz']=relationship(back_populates='questions')

class QuizAttempt(Base):
    __tablename__='quiz_attempts'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    quiz_id:Mapped[str]=mapped_column(ForeignKey('quizzes.id'),index=True)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    score:Mapped[float]=mapped_column(Float,default=0)
    answers:Mapped[list|None]=mapped_column(JSON,nullable=True)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

class RevisionPlan(Base):
    __tablename__='revision_plans'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    user_id:Mapped[str]=mapped_column(ForeignKey('users.id'),index=True)
    title:Mapped[str]=mapped_column(String)
    created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)

class RevisionTask(Base):
    __tablename__='revision_tasks'
    id:Mapped[str]=mapped_column(String,primary_key=True,default=uid)
    plan_id:Mapped[str]=mapped_column(ForeignKey('revision_plans.id'),index=True)
    topic_name:Mapped[str]=mapped_column(String)
    day:Mapped[int]=mapped_column(Integer)
    action:Mapped[str]=mapped_column(Text)
    completed:Mapped[bool]=mapped_column(Boolean,default=False)
