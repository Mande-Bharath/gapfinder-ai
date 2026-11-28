from datetime import datetime,timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .config import settings
from .database import get_db
from .models import User

pwd=CryptContext(schemes=['bcrypt'],deprecated='auto')
bearer=HTTPBearer()
def hash_password(p:str): return pwd.hash(p)
def verify_password(p,h): return pwd.verify(p,h)
def create_token(user_id:str):
    return jwt.encode({'sub':user_id,'exp':datetime.utcnow()+timedelta(days=7)},settings.secret_key,algorithm='HS256')
def get_current_user(credentials:HTTPAuthorizationCredentials=Depends(bearer),db:Session=Depends(get_db)):
    try:
        payload=jwt.decode(credentials.credentials,settings.secret_key,algorithms=['HS256'])
        user=db.get(User,payload['sub'])
        if not user: raise Exception()
        return user
    except (JWTError,Exception):
        raise HTTPException(401,'Invalid or expired session')
