from sqlalchemy import select, create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
import os

SQLALCHEMY_URL = os.getenv("DB_PATH", "sqlite:///project.db")
engine = create_engine(SQLALCHEMY_URL, echo=False, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
        
async def init_db():
    from app.models import user, ticket, resolution, telegram_token
    
    Base.metadata.create_all(bind=engine)
  
    
# def fill_db_test():
#     init_db()
    # db = next(get_db())
    # user.
    # db.add()
