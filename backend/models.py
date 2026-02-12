from sqlmodel import SQLModel, Field, Relationship
from typing import Optional, List
from datetime import datetime

class Shop(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    code: Optional[str] = None
    tasks: List["Task"] = Relationship(back_populates="shop")

class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    schedule_uuid: Optional[str] = None
    robot_uuid: Optional[str] = None
    shop_id: Optional[int] = Field(default=None, foreign_key="shop.id")
    last_status: Optional[str] = None
    last_run_at: Optional[datetime] = None
    shop: Optional[Shop] = Relationship(back_populates="tasks")
    runs: List["TaskRun"] = Relationship(back_populates="task")

class TaskRun(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    task_id: int = Field(foreign_key="task.id")
    started_at: datetime = Field(default_factory=datetime.utcnow)
    finished_at: Optional[datetime] = None
    status: Optional[str] = None
    detail: Optional[str] = None
    external_run_id: Optional[str] = None
    task: Optional[Task] = Relationship(back_populates="runs")
