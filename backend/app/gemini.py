import json
import time
try:
    from google import genai
except Exception:
    genai=None
from .config import settings

class GeminiService:
    def __init__(self):
        self.available=bool(settings.gemini_api_key and genai)
        self.client=genai.Client(api_key=settings.gemini_api_key) if self.available else None
    def _generate(self, prompt):
        for attempt in range(3):
            try:
                return self.client.models.generate_content(model=settings.gemini_model, contents=prompt)
            except Exception:
                if attempt == 2:
                    return None
                time.sleep(1 + attempt)
        return None

    def _json(self,prompt):
        if not self.available: return None
        try:
            r=self._generate(prompt)
            if r is None or not getattr(r, 'text', None): return None
            text=r.text.strip()
            if text.startswith('```'): text=text.split('```')[1].strip().removeprefix('json').strip()
            return json.loads(text)
        except Exception: return None
    def extract_topics(self,text):
        return self._json(f'Extract a subject and hierarchical topic names only from this uploaded study text. Return JSON {{"subject":"...","topics":["..."]}}. Text: {text[:12000]}')
    def generate_quiz(self,text,count):
        data=self._json(f'Generate exactly {count} grounded quiz questions from only this material. Return a JSON array. Each item: topic,subtopic,difficulty (easy/medium/hard),type (mcq/conceptual),question,options,answer,explanation,rubric,citations. Material: {text[:16000]}')
        return data if isinstance(data,list) else None
    def answer(self,question,context):
        if not self.available:
            return 'Insufficient information in your uploaded study material to provide a reliable answer.' if not context else f'Based on the uploaded excerpts: {context[:700]}'
        try:
            r=self._generate(f'Answer only using these uploaded excerpts. If evidence is insufficient, say exactly: Insufficient information in your uploaded study material to provide a reliable answer. Include citations. Excerpts: {context[:16000]} Question: {question}')
            return r.text if r is not None and getattr(r, 'text', None) else 'Insufficient information in your uploaded study material to provide a reliable answer.'
        except Exception:
            return 'Insufficient information in your uploaded study material to provide a reliable answer.'
gemini=GeminiService()
