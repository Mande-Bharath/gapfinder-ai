from pydantic import BaseModel, EmailStr, Field
from typing import Any, Optional

class Register(BaseModel):
    name:str
    email:EmailStr
    password:str=Field(min_length=8)
class Login(BaseModel):
    email:EmailStr
    password:str
class Token(BaseModel):
    access_token:str
    token_type:str='bearer'
class UserOut(BaseModel):
    id:str
    name:str
    email:str
class TopicOut(BaseModel):
    id:str
    subject:str
    name:str
    parent_id:Optional[str]=None
    evidence:Optional[list[Any]]=None
class TopicUpdate(BaseModel):
    name:Optional[str]=None
    subject:Optional[str]=None
class QuizGenerate(BaseModel):
    topic_id:Optional[str]=None
    count:int=Field(default=5,ge=1,le=20)
class QuizSubmit(BaseModel):
    answers:dict[str,str]
class TutorAsk(BaseModel):
    topic:str
    question:str
