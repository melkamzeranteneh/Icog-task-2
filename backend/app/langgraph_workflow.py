
"""A deterministic, debuggable mini-LangGraph implementation.

Implements a sequence of named nodes which operate on a context dict and may
read/write memory. This is intentionally simple and deterministic so behavior
is reproducible and easy to debug.
"""

from dataclasses import dataclass
from typing import Callable
import hashlib
import uuid
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class Node:
    name: str
    fn: Callable[[dict], dict]


class WorkflowExecutor:
    def __init__(self, memory):
        self.memory = memory

    def _deterministic_id(self, seed: str) -> str:
        # Create deterministic ID from seed using sha1 -> hex -> uuid5-like
        h = hashlib.sha1(seed.encode("utf-8")).hexdigest()
        return str(uuid.UUID(h[0:32]))

    def _generate_tasks_from_text(self, title: str, description: str | None) -> list[dict]:
        # Simple deterministic splitter: split by sentences and emit short tasks.
        text = (title + (" - " + description if description else ""))
        # Use SHA1 digest to create deterministic but unique ids
        chunks = [s.strip() for s in text.replace("\n", " ").split(".") if s.strip()]
        tasks = []
        for i, c in enumerate(chunks[:5]):
            tid = self._deterministic_id(f"task:{text}:{i}")
            tasks.append({
                "id": tid,
                "title": c[:120],
                "description": c[:1000],
                "created_at": datetime.utcnow().isoformat(),
                "status": "todo",
                "source": "auto"
            })
        if not tasks:
            # fallback single task
            tid = self._deterministic_id(f"task:{text}:0")
            tasks.append({
                "id": tid,
                "title": title,
                "description": description,
                "created_at": datetime.utcnow().isoformat(),
                "status": "todo",
                "source": "auto"
            })
        return tasks

    def run_intake(self, intake: dict) -> dict:
        # Build execution context from a plain dict (Flask/JSON friendly)
        context: dict = {"intake": dict(intake or {})}

        # Nodes in deterministic order
        nodes = [
            Node("classification", self._node_classification),
            Node("memory_read", self._node_memory_read),
            Node("task_generation", self._node_task_generation),
            Node("memory_write", self._node_memory_write),
        ]

        for node in nodes:
            logger.info("Running node %s", node.name)
            context = node.fn(context)

        # Return primary generated task or a minimal ack
        if "generated_tasks" in context and context["generated_tasks"]:
            return context["generated_tasks"][0]
        return {"id": str(uuid.uuid4()), "title": "ok", "description": None, "created_at": datetime.utcnow().isoformat(), "status": "noop", "source": "workflow"}

    # Node implementations
    def _node_classification(self, ctx: dict) -> dict:
        intake = ctx["intake"]
        kind = intake.get("kind")
        # Deterministic classification: respect declared kind, else classify heuristically
        if kind in {"idea", "task", "skill", "hobby"}:
            cls = kind
        else:
            text = intake.get("title", "") + " " + (intake.get("description") or "")
            cls = "idea"
            if "practice" in text.lower() or "learn" in text.lower():
                cls = "skill"
            if "watch" in text.lower() or "play" in text.lower():
                cls = "hobby"
        ctx["classification"] = cls
        return ctx

    def _node_memory_read(self, ctx: dict) -> dict:
        ctx["memory_snapshot"] = self.memory.load()
        return ctx

    def _node_task_generation(self, ctx: dict) -> dict:
        kind = ctx["classification"]
        intake = ctx["intake"]
        if kind in ("idea", "task"):
            tasks = self._generate_tasks_from_text(intake.get("title", ""), intake.get("description"))
            ctx["generated_tasks"] = tasks
        elif kind == "skill":
            # create or bump skill
            name = intake.get("metadata", {}).get("skill_name") or intake.get("title")
            # deterministic level bump: hash of title mod 5
            import hashlib
            level = (int(hashlib.sha1(name.encode()).hexdigest(), 16) % 5) + 1
            ctx["skill_update"] = {"id": self._deterministic_id(f"skill:{name}"), "name": name, "level": level, "updated_at": datetime.utcnow().isoformat()}
        elif kind == "hobby":
            name = intake.get("metadata", {}).get("hobby_name") or intake.get("title")
            ctx["hobby_log"] = {"id": self._deterministic_id(f"hobby:{name}:{int(datetime.utcnow().timestamp())}"), "name": name, "notes": intake.get("description"), "logged_at": datetime.utcnow().isoformat()}
        return ctx

    def _node_memory_write(self, ctx: dict) -> dict:
        mem = ctx.get("memory_snapshot", {"skills": [], "tasks": [], "hobbies": [], "preferences": {}})
        changed = False
        if "generated_tasks" in ctx:
            mem["tasks"].extend(ctx["generated_tasks"])
            changed = True
        if "skill_update" in ctx:
            su = ctx["skill_update"]
            # replace or append
            skills = [s for s in mem.get("skills", []) if s.get("id") != su["id"]]
            skills.append(su)
            mem["skills"] = skills
            changed = True
        if "hobby_log" in ctx:
            mem.setdefault("hobbies", []).append(ctx["hobby_log"])
            changed = True

        if changed:
            self.memory.save(mem)
        ctx["memory_final"] = mem
        return ctx
