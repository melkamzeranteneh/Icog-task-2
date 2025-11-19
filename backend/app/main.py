
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import ValidationError
from .models import IntakeIn, TaskOut, SkillOut, HobbyOut, MemoryOut
from .memory import MemoryStore
from .langgraph_workflow import WorkflowExecutor
from .utils import safe_execute
import logging

logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Skill & Career Tracker API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Single shared memory store (file-based). Initialize at startup.
memory = MemoryStore("e:/New/Icog-task-2/backend/data/memory.json")
executor = WorkflowExecutor(memory=memory)


@app.post("/intake", response_model=TaskOut)
def intake(payload: IntakeIn):
    """Accept an idea or intake item and run the deterministic LangGraph workflow.

    The workflow classifies the input and writes to memory, optionally
    generating follow-up tasks or skill/hobby updates.
    """
    try:
        result = safe_execute(lambda: executor.run_intake(payload))
        return result
    except ValidationError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as exc:
        logging.exception("Intake failed")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/tasks", response_model=list[TaskOut])
def list_tasks():
    try:
        tasks = memory.load().get("tasks", [])
        return tasks
    except Exception as exc:
        logging.exception("List tasks failed")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/skills", response_model=list[SkillOut])
def list_skills():
    try:
        skills = memory.load().get("skills", [])
        return skills
    except Exception as exc:
        logging.exception("List skills failed")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/hobbies", response_model=list[HobbyOut])
def list_hobbies():
    try:
        hobbies = memory.load().get("hobbies", [])
        return hobbies
    except Exception as exc:
        logging.exception("List hobbies failed")
        raise HTTPException(status_code=500, detail=str(exc))


@app.get("/memory", response_model=MemoryOut)
def get_memory():
    try:
        mem = memory.load()
        return mem
    except Exception as exc:
        logging.exception("Get memory failed")
        raise HTTPException(status_code=500, detail=str(exc))
