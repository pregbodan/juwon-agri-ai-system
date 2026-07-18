from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pymongo import MongoClient
from app.config import settings

engine = create_engine(
    settings.POSTGRES_URL,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

mongo_client = MongoClient(settings.MONGO_URL, serverSelectionTimeoutMS=2000)
mongo_db = mongo_client[settings.MONGO_DB_NAME]


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_mongo():
    return mongo_db
