from sqlalchemy import select, create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session

SQLALCHEMY_URL = "sqlite:///project.db"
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
        
def init_db():
    from app.models import user, ticket, resolution 
    
    Base.metadata.create_all(bind=engine)
  
    
# def fill_db_test():
#     init_db()
    # db = next(get_db())
    # user.
    # db.add()
