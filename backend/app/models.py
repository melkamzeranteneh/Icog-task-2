
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class IntakeIn(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    kind: str = Field(..., pattern="^(idea|task|skill|hobby)$")
    metadata: Optional[dict] = None


class TaskOut(BaseModel):
    id: str
    title: str
    description: Optional[str] = None
    created_at: datetime
    status: str
    source: str


class SkillOut(BaseModel):
    id: str
    name: str
    level: int = Field(..., ge=0, le=100)
    updated_at: datetime


class HobbyOut(BaseModel):
    id: str
    name: str
    notes: Optional[str] = None
    logged_at: datetime


class MemoryOut(BaseModel):
    skills: List[SkillOut] = []
    tasks: List[TaskOut] = []
    hobbies: List[HobbyOut] = []
    preferences: dict = {}
