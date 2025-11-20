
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
    def __init__(self, memory, llm_client=None):
        """memory: MemoryStore
        llm_client: optional OpenAI client module (the `openai` package). If
        provided the executor will attempt to use it for richer task
        generation. If not provided, behavior is fully deterministic.
        """
        self.memory = memory
        self.llm = llm_client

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
                "source": "auto",
                # heuristic difficulty level (1-5) based on sentence length
                "level": max(1, min(5, int(len(c) / 40) + 1)),
                # simple type inference
                "type": "task" if len(c.split()) > 3 else "microtask",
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
                "source": "auto",
                "level": 2,
                "type": "task",
            })
        return tasks

    def _generate_tasks_from_llm(self, title: str, description: str | None) -> list[dict]:
        """Ask the OpenAI client (if available) to produce a JSON array of
        short tasks. If anything fails we fall back to the deterministic
        splitter above.
        """
        if not self.llm:
            return self._generate_tasks_from_text(title, description)

        prompt = (
            f"You are a task generation assistant. Given the idea or note below, "
            f"produce a JSON array (no surrounding text) of up to 5 short task objects\n"
            f"each with keys: id,title,description. Be concise.\n\n"
            f"Input Title: {title}\nInput Description: {description or ''}\n"
        )

        try:
            # include a short memory snapshot to help the LLM produce tasks
            mem = self.memory.load()
            import json as _json
            mem_summary = _json.dumps(mem, ensure_ascii=False)[:3000]
            prompt = prompt + f"\n\nUserMemory: {mem_summary}\n"

            resp = self.llm.ChatCompletion.create(
                model="gpt-3.5-turbo",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=300,
            )
            text = resp["choices"][0]["message"]["content"].strip()
            # Expecting JSON array; try to parse
            import json
            parsed = json.loads(text)
            out = []
            for i, item in enumerate(parsed[:5]):
                # Ensure minimal keys and deterministic id if missing
                tid = item.get("id") or self._deterministic_id(f"task:{title}:{i}")
                out.append({
                    "id": tid,
                    "title": str(item.get("title", "") )[:120],
                    "description": item.get("description", "")[:1000],
                    "created_at": datetime.utcnow().isoformat(),
                    "status": "todo",
                    "source": "llm",
                    # allow LLM to suggest 'level' and 'type'
                    "level": int(item.get("level", 2)) if str(item.get("level", "")).isdigit() else 2,
                    "type": item.get("type", "task"),
                })
            if out:
                return out
        except Exception:
            # any failure falls back to deterministic generator
            return self._generate_tasks_from_text(title, description)


    def run_intake(self, intake: dict) -> dict:
        # Build execution context from a plain dict (Flask/JSON friendly)
        context: dict = {"intake": dict(intake or {})}

        # Nodes in deterministic order. Read memory first so LLMs can use it
        # to better understand the user's history and preferences.
        nodes = [
            Node("memory_read", self._node_memory_read),
            Node("classification", self._node_classification),
            Node("project_recommendation", self._node_project_recommendation),
            Node("task_generation", self._node_task_generation),
            Node("memory_write", self._node_memory_write),
        ]

        for node in nodes:
            logger.info("Running node %s", node.name)
            context = node.fn(context)

        # Return a rich summary including generated tasks and recommendations
        resp = {
            "classification": context.get("classification"),
            "generated_tasks": context.get("generated_tasks", []),
            "recommendations": context.get("recommendations", []),
            "memory": context.get("memory_final", context.get("memory_snapshot")),
        }
        # for backward compatibility provide a primary_task shortcut
        if resp["generated_tasks"]:
            resp["primary_task"] = resp["generated_tasks"][0]
        return resp

    # Node implementations
    def _node_classification(self, ctx: dict) -> dict:
        intake = ctx["intake"]
        # If the intake explicitly declares a kind, respect it.
        kind = intake.get("kind")
        if kind in {"idea", "task", "skill", "hobby"}:
            ctx["classification"] = kind
            return ctx

        # If an LLM client is available, prefer it for robust extraction/classification
        if self.llm:
            try:
                payload_text = (intake.get("title", "") + "\n" + (intake.get("description") or "")).strip()
                # include a short user memory snapshot to help with classification
                mem = ctx.get("memory_snapshot") or self.memory.load()
                import json as _json
                mem_summary = _json.dumps(mem, ensure_ascii=False)[:2000]

                prompt = (
                    "You are an assistant that extracts intent from a short diary-style "
                    "note and may use the user's memory/profile to improve classification. "
                    "Return a JSON object with keys: classification (one of 'idea','task','skill','hobby'),"
                    " title (short), description (longer), and optional metadata (object). Do not include extra text.\n\n"
                    f"UserMemory: {mem_summary}\n"
                    f"Input:\n{payload_text}\n"
                )
                resp = self.llm.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.0,
                    max_tokens=400,
                )
                text = resp["choices"][0]["message"]["content"].strip()
                import json
                parsed = json.loads(text)
                # update intake fields if provided
                cls = parsed.get("classification") or "idea"
                ctx["intake"]["title"] = parsed.get("title", ctx["intake"].get("title"))
                ctx["intake"]["description"] = parsed.get("description", ctx["intake"].get("description"))
                ctx["intake"]["metadata"] = parsed.get("metadata", ctx["intake"].get("metadata", {}))
                ctx["classification"] = cls
                return ctx
            except Exception:
                # fall through to deterministic heuristic
                pass

        # Deterministic fallback heuristic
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
        # attach a small memory summary for LLM prompts
        mem = ctx.get("memory_snapshot", {}) or {}
        skills = mem.get("skills", [])
        skill_names = ", ".join([s.get("name") for s in skills if s.get("name")])
        self._memory_for_prompt = f"skills: {skill_names}; tasks_count: {len(mem.get('tasks', []))}"

        if kind in ("idea", "task"):
            if self.llm:
                tasks = self._generate_tasks_from_llm(intake.get("title", ""), intake.get("description"))
            else:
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

    def _node_project_recommendation(self, ctx: dict) -> dict:
        """Produce project recommendations based on user's skills and the intake.

        If an LLM client is available, ask it to return a JSON array of up to 4
        recommended projects. Otherwise use a deterministic template-based
        fallback so behavior is reproducible.
        """
        mem = ctx.get("memory_snapshot", {}) or {}
        skills = mem.get("skills", [])
        intake = ctx.get("intake", {})
        recommendations = []

        # If LLM available, ask it to suggest short projects (JSON array)
        if self.llm:
            try:
                skill_names = ", ".join([s.get("name") for s in skills if s.get("name")])
                import json as _json
                # Provide a truncated but comprehensive memory JSON for the LLM
                mem_json = _json.dumps(mem or {}, ensure_ascii=False)
                mem_summary = mem_json[:6000]
                prompt = (
                    "You are an expert coach and project recommender. Analyze the user's full memory JSON (skills, tasks, hobbies, preferences) "
                    "and the diary entry. Recommend up to 4 project ideas tailored to the user's demonstrated skills, interests, and growth areas."
                    " For each recommended project, return a JSON object (no surrounding text) with the following keys:"
                    " id, title, description, deliverables, success_criteria, estimated_time, required_skills (array), difficulty_level (1-5), and a short rationale linking it to the user's memory."
                    " The `description` should be 3-6 sentences describing the project goal, suggested approach, and an outline of implementation steps."
                    " `deliverables` should be a short array of concrete outputs (e.g., 'README', 'demo', 'tests')."
                    " `success_criteria` should be a short array of measurable acceptance criteria."
                    " Be specific and practical; do not invent facts not supported by the memory. Return only a JSON array.")
                prompt = prompt + f"\n\nUserMemory: {mem_summary}\nSkills: {skill_names}\nDiary Entry Title: {intake.get('title', '')}\nDiary Entry: {intake.get('description', '')}\n"
                resp = self.llm.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=800,
                )
                text = resp["choices"][0]["message"]["content"].strip()
                import json
                parsed = json.loads(text)
                out = []
                for i, item in enumerate(parsed[:4]):
                    pid = item.get("id") or self._deterministic_id(f"project:{intake.get('title', '')}:{i}")
                    proj = {
                        "id": pid,
                        "title": str(item.get("title", ""))[:140],
                        # allow description to be longer and detailed
                        "description": item.get("description", "")[:4000],
                        "estimated_time": item.get("estimated_time", "1-2 weeks"),
                        "required_skills": item.get("required_skills", []),
                        "deliverables": item.get("deliverables", []),
                        "success_criteria": item.get("success_criteria", item.get("acceptance_criteria", [])),
                        "rationale": item.get("rationale", item.get("evidence", "")),
                        "source": "llm",
                    }
                    try:
                        diff = int(item.get("difficulty_level", item.get("difficulty", 2)))
                    except Exception:
                        diff = 2
                    proj["difficulty_level"] = max(1, min(5, diff))
                    out.append(proj)
                if out:
                    ctx["recommendations"] = out
                    return ctx
            except Exception:
                # fall through to deterministic fallback
                pass

        # Deterministic fallback: craft simple project suggestions from top skills
        for i, s in enumerate((skills or [])[:4]):
            name = s.get("name") or f"Skill{i+1}"
            pid = self._deterministic_id(f"project:{name}:{i}")
            title = f"Build a small {name} project"
            desc = (
                f"Create a small project to practice {name}. Focus on a minimal demo, README, "
                "and a short write-up of lessons learned. Aim for clear scope and one main feature."
            )
            estimated = "2-7 days"
            recommendations.append({
                "id": pid,
                "title": title,
                "description": desc,
                "estimated_time": estimated,
                "source": "deterministic",
            })

        # If user has no skills recorded, suggest beginner exploratory projects based on intake
        if not recommendations:
            pid = self._deterministic_id(f"project:explore:{intake.get('title','')}")
            recommendations.append({
                "id": pid,
                "title": f"Explore: {intake.get('title','Quick Project')}",
                "description": "A small exploratory project to try out the idea or learn the basics. Start with a tiny prototype and document findings.",
                "estimated_time": "1-3 days",
                "source": "deterministic",
            })

        ctx["recommendations"] = recommendations
        return ctx

    def _node_memory_write(self, ctx: dict) -> dict:
        mem = ctx.get("memory_snapshot", {"skills": [], "tasks": [], "hobbies": [], "preferences": {}})
        changed = False
        if "generated_tasks" in ctx:
            # sanitize generated tasks before writing
            cleaned = []
            for t in ctx["generated_tasks"]:
                title = (t.get("title") or "").strip().replace("\n", " ")
                description = (t.get("description") or "").strip().replace("\n", " ")
                # collapse multiple spaces
                import re
                title = re.sub(r"\s+", " ", title)
                description = re.sub(r"\s+", " ", description)
                nt = dict(t)
                nt["title"] = title
                nt["description"] = description
                cleaned.append(nt)
            mem["tasks"].extend(cleaned)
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
