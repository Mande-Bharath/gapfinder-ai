from sqlalchemy.orm import Session
from sqlalchemy import select
from .database import SessionLocal,Base,engine
from .models import User
from .auth import hash_password
import os
Base.metadata.create_all(engine)
db=SessionLocal()
demo=db.scalar(select(User).where(User.email=='demo@gapfinder.ai'))
pw=os.getenv('DEMO_STUDENT_PASSWORD')
if os.getenv('RAILWAY_ENVIRONMENT') or os.getenv('RENDER'):
    if pw:
        if demo:
            demo.password_hash=hash_password(pw)
        else:
            db.add(User(name='Demo Student',email='demo@gapfinder.ai',password_hash=hash_password(pw)))
        db.commit()
        print('Seeded demo@gapfinder.ai using configured password.')
    elif demo:
        db.delete(demo)
        db.commit()
        print('Removed demo account from production.')
else:
    if not demo:
        db.add(User(name='Demo Student',email='demo@gapfinder.ai',password_hash=hash_password(pw or 'GapFinderDemo!2026')))
        db.commit()
        print('Seeded demo@gapfinder.ai')
db.close()
