# log_service.py
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, Depends, status
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, DateTime, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, Session

DATABASE_URL = "sqlite:///./logs.db"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

app = FastAPI(title="Log Service")


class LogEntry(Base):
    __tablename__ = "logs"

    id = Column(Integer, primary_key=True, index=True)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    service = Column(String, nullable=False)
    user = Column(String, nullable=True)
    action = Column(String, nullable=False)
    details = Column(String, nullable=True)


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class LogCreate(BaseModel):
    service: str
    action: str
    user: Optional[str] = None
    details: Optional[str] = None


class LogOut(BaseModel):
    id: int
    timestamp: datetime
    service: str
    user: Optional[str]
    action: str
    details: Optional[str]

    class Config:
        orm_mode = True


@app.post("/logs", response_model=LogOut, status_code=status.HTTP_201_CREATED)
def create_log(log_in: LogCreate, db: Session = Depends(get_db)):
    log = LogEntry(
        service=log_in.service,
        action=log_in.action,
        user=log_in.user,
        details=log_in.details,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@app.get("/logs", response_model=List[LogOut])
def list_logs(limit: int = 100, db: Session = Depends(get_db)):
    logs = (
        db.query(LogEntry)
        .order_by(LogEntry.timestamp.desc())
        .limit(limit)
        .all()
    )
    return logs


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("log_service:app", host="0.0.0.0", port=8003)
