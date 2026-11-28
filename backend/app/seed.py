from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import SessionLocal,Base,engine
from .models import User
from .auth import hash_password
import os
Base.metadata.create_all(engine)
db=SessionLocal()
if not db.scalar(select(User).where(User.email=='demo@gapfinder.ai')):
    pw=os.getenv('DEMO_STUDENT_PASSWORD')
    if not os.getenv('RAILWAY_ENVIRONMENT') or pw:
        db.add(User(name='Demo Student',email='demo@gapfinder.ai',password_hash=hash_password(pw or 'GapFinderDemo!2026')))
        db.commit()
        print('Seeded demo@gapfinder.ai')
    else:
        print('Skipped demo account; set DEMO_STUDENT_PASSWORD to enable it.')
db.close()
