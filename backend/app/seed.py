from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import SessionLocal,Base,engine
from .models import User
from .auth import hash_password
import os
Base.metadata.create_all(engine)
db=SessionLocal()
if not db.scalar(select(User).where(User.email=='demo@gapfinder.ai')):
    pw=os.getenv('DEMO_STUDENT_PASSWORD','GapFinderDemo!2026')
    db.add(User(name='Demo Student',email='demo@gapfinder.ai',password_hash=hash_password(pw)))
    db.commit()
print('Seeded demo@gapfinder.ai')
db.close()
