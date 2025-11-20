"""Lightweight Flask backend alternative.

This file provides the same REST endpoints as the FastAPI app but avoids
Pydantic and FastAPI. It uses the existing `MemoryStore` and the
deterministic `WorkflowExecutor` (which now accepts plain dicts).

Run (PowerShell):
  cd backend
  python app_flask.py

"""
from flask import Flask, request, jsonify
from flask_cors import CORS
import logging
from app.memory import MemoryStore
from app.langgraph_workflow import WorkflowExecutor
from dotenv import load_dotenv
import os
from app.llm_dispatcher import create_dispatcher

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)
CORS(app)

# Load environment variables from backend/.env (if present)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Initialize a dispatcher that will try configured providers (OpenAI, Gemini, Tavily)
llm_client = create_dispatcher()
if llm_client:
    # `create_dispatcher` binds ChatCompletion.create on the returned object
    app.logger.info("LLM dispatcher initialized with providers: %s", getattr(llm_client, 'providers', []))
else:
    app.logger.info("No LLM providers available; behavior will be deterministic")

# Shared memory store file
MEMORY_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "memory.json"))
memory = MemoryStore(MEMORY_PATH)
# Pass optional llm_client (dispatcher) to the executor; it will
# use it if present, otherwise fall back to deterministic generators.
executor = WorkflowExecutor(memory=memory, llm_client=llm_client)
app.logger.info("Using memory file: %s", MEMORY_PATH)


@app.route("/intake", methods=["POST"])
def intake():
    payload = request.get_json(force=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "Invalid JSON payload"}), 400
    try:
        result = executor.run_intake(payload)
        return jsonify(result)
    except Exception as exc:
        logging.exception("Intake failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/tasks", methods=["GET"])
def list_tasks():
    try:
        tasks = memory.load().get("tasks", [])
        return jsonify(tasks)
    except Exception as exc:
        logging.exception("List tasks failed")
        return jsonify({"error": str(exc)}), 500



@app.route("/tasks/<task_id>/complete", methods=["POST"])
def complete_task(task_id):
    try:
        def updater(state):
            tasks = state.get("tasks", [])
            updated = False
            for t in tasks:
                if str(t.get("id")) == str(task_id):
                    t["status"] = "done"
                    updated = True
            state["tasks"] = tasks
            if not updated:
                # if task not found, append a marker (or return error)
                pass
            return state

        memory.update(updater)
        return jsonify({"ok": True})
    except Exception as exc:
        logging.exception("Complete task failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/skills", methods=["GET"])
def list_skills():
    try:
        skills = memory.load().get("skills", [])
        return jsonify(skills)
    except Exception as exc:
        logging.exception("List skills failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/hobbies", methods=["GET"])
def list_hobbies():
    try:
        # Load raw memory
        mem = memory.load()
        raw_hobbies = mem.get("hobbies", [])

        # If an LLM dispatcher is available, ask it to analyze the full memory
        # and extract concise hobby names/interests. Otherwise return stored hobbies.
        if llm_client:
            try:
                import json
                mem_json = json.dumps(mem, ensure_ascii=False)
                prompt = (
                    "You are an assistant that extracts a user's hobbies and interests from their stored memory JSON.\n"
                    "Analyze the memory (skills, tasks, hobbies, preferences) and return a JSON array (no surrounding text) of unique hobby objects with keys: name, notes (short), evidence (short text explaining why you think this is a hobby)."
                    "Be concise and avoid inventing facts not supported by the memory.\n\n"
                    f"Memory: {mem_json}\n"
                )
                resp = llm_client.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.0,
                    max_tokens=300,
                )
                text = resp["choices"][0]["message"]["content"].strip()
                parsed = json.loads(text)
                # Normalize to expected shape
                out = []
                for i, item in enumerate(parsed[:50]):
                    name = item.get("name") or item.get("title") or str(item)
                    out.append({
                        "id": self._deterministic_id(f"hobby:{name}:{i}") if hasattr(self, '_deterministic_id') else str(i),
                        "name": name,
                        "notes": item.get("notes") or item.get("evidence") or "",
                        "evidence": item.get("evidence", ""),
                        "source": "llm",
                    })
                if out:
                    return jsonify(out)
            except Exception:
                logging.exception("LLM hobby extraction failed; returning stored hobbies")

        return jsonify(raw_hobbies)
    except Exception as exc:
        logging.exception("List hobbies failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/memory", methods=["GET"])
def get_memory():
    try:
        mem = memory.load()
        return jsonify(mem)
    except Exception as exc:
        logging.exception("Get memory failed")
        return jsonify({"error": str(exc)}), 500



@app.route("/quote", methods=["GET"])
def get_quote():
    """Return a short, single-line personalized quote. Use the LLM when available,
    otherwise return a deterministic fallback.
    """
    try:
        mem = memory.load()
        # If we have an LLM client and API key, ask it to generate a short quote
        if llm_client:
            try:
                import json
                mem_summary = json.dumps(mem, ensure_ascii=False)[:2000]
                prompt = (
                    "You are a friendly assistant that writes a short inspirational or practical quote "
                    "(1-2 sentences) personalized to the user's recent skills and activities. "
                    "Use the user's memory to make it relevant but keep it concise. Return only the quote text."\
                    f"\n\nUserMemory: {mem_summary}\n"
                )
                resp = llm_client.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.7,
                    max_tokens=80,
                )
                text = resp["choices"][0]["message"]["content"].strip()
                return jsonify({"quote": text, "source": "llm"})
            except Exception:
                # fall through to deterministic
                pass

        # Deterministic fallback: pick a quote based on a hash of memory
        import hashlib, time
        h = hashlib.sha1(str(mem).encode("utf-8")).hexdigest()
        choices = [
            "Small steps every day build big skills.",
            "Try a tiny project today — finish it and learn more.",
            "Focus on one feature and make it delightful.",
            "Document what you learn; it doubles the value of practice.",
        ]
        idx = int(h, 16) % len(choices)
        return jsonify({"quote": choices[idx], "source": "deterministic"})
    except Exception as exc:
        logging.exception("Quote generation failed")
        return jsonify({"quote": "Keep building. Small progress is progress.", "source": "error"})


if __name__ == "__main__":
    # Run using the bundled server for simple local development only.
    app.run(host="127.0.0.1", port=8000, debug=True)
