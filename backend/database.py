from sqlmodel import create_engine, Session
from sqlmodel import SQLModel
from pathlib import Path

DB_FILE = Path(__file__).resolve().parent / "rpa_admin.db"
DATABASE_URL = f"sqlite:///{DB_FILE}"

engine = create_engine(DATABASE_URL, echo=False)

def init_db():
    SQLModel.metadata.create_all(engine)

def get_session():
    return Session(engine)
