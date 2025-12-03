# task_service.py
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Depends, Header, status
from jose import jwt, JWTError
from pydantic import BaseModel
from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    create_engine,
)
from sqlalchemy.orm import declarative_base, relationship, sessionmaker, Session

DATABASE_URL = "sqlite:///./tasks.db"

SECRET_KEY = "super_secret_key_change_me"  # ten sam co w auth_service
ALGORITHM = "HS256"

engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

app = FastAPI(title="Task Service")


class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    owner_id = Column(Integer, index=True, nullable=False)

    tasks = relationship("Task", back_populates="subject", cascade="all, delete-orphan")


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    description = Column(String, nullable=True)
    deadline = Column(DateTime, nullable=False)
    subject_id = Column(Integer, ForeignKey("subjects.id"), nullable=False)
    owner_id = Column(Integer, index=True, nullable=False)

    subject = relationship("Subject", back_populates="tasks")


Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


class SubjectCreate(BaseModel):
    name: str


class SubjectOut(BaseModel):
    id: int
    name: str

    class Config:
        orm_mode = True


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    deadline: datetime  # np. "2025-12-31T23:59"
    subject_id: int


class TaskOut(BaseModel):
    id: int
    title: str
    description: Optional[str]
    deadline: datetime
    subject_id: int
    subject_name: str

    class Config:
        orm_mode = True


class UserTokenData(BaseModel):
    user_id: int
    username: str


def get_current_user(authorization: str = Header(...)) -> UserTokenData:
    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")
    token = authorization.split(" ", 1)[1]
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("user_id")
        username = payload.get("sub")
        if user_id is None or username is None:
            raise JWTError()
        return UserTokenData(user_id=user_id, username=username)
    except JWTError:
        raise HTTPException(status_code=401, detail="Could not validate credentials")


@app.post("/subjects", response_model=SubjectOut, status_code=status.HTTP_201_CREATED)
def create_subject(
    subject_in: SubjectCreate,
    db: Session = Depends(get_db),
    current_user: UserTokenData = Depends(get_current_user),
):
    subject = Subject(name=subject_in.name, owner_id=current_user.user_id)
    db.add(subject)
    db.commit()
    db.refresh(subject)
    return subject


@app.get("/subjects", response_model=List[SubjectOut])
def list_subjects(
    db: Session = Depends(get_db),
    current_user: UserTokenData = Depends(get_current_user),
):
    subjects = (
        db.query(Subject)
        .filter(Subject.owner_id == current_user.user_id)
        .order_by(Subject.name)
        .all()
    )
    return subjects


@app.delete("/subjects/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(
    subject_id: int,
    db: Session = Depends(get_db),
    current_user: UserTokenData = Depends(get_current_user),
):
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id, Subject.owner_id == current_user.user_id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    db.delete(subject)
    db.commit()
    return


@app.post("/tasks", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
def create_task(
    task_in: TaskCreate,
    db: Session = Depends(get_db),
    current_user: UserTokenData = Depends(get_current_user),
):
    subject = (
        db.query(Subject)
        .filter(Subject.id == task_in.subject_id, Subject.owner_id == current_user.user_id)
        .first()
    )
    if not subject:
        raise HTTPException(status_code=404, detail="Subject not found")
    task = Task(
        title=task_in.title,
        description=task_in.description,
        deadline=task_in.deadline,
        subject_id=subject.id,
        owner_id=current_user.user_id,
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return TaskOut(
        id=task.id,
        title=task.title,
        description=task.description,
        deadline=task.deadline,
        subject_id=task.subject_id,
        subject_name=subject.name,
    )


@app.get("/tasks", response_model=List[TaskOut])
def list_tasks(
    db: Session = Depends(get_db),
    current_user: UserTokenData = Depends(get_current_user),
):
    tasks = (
        db.query(Task)
        .join(Subject)
        .filter(Task.owner_id == current_user.user_id)
        .order_by(Task.deadline)
        .all()
    )
    result: List[TaskOut] = []
    for t in tasks:
        result.append(
            TaskOut(
                id=t.id,
                title=t.title,
                description=t.description,
                deadline=t.deadline,
                subject_id=t.subject_id,
                subject_name=t.subject.name,
            )
        )
    return result


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
    current_user: UserTokenData = Depends(get_current_user),
):
    task = (
        db.query(Task)
        .filter(Task.id == task_id, Task.owner_id == current_user.user_id)
        .first()
    )
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    db.delete(task)
    db.commit()
    return


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("task_service:app", host="0.0.0.0", port=8002)
