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
        hobbies = memory.load().get("hobbies", [])
        return jsonify(hobbies)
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


@app.route("/quote", methods=["GET"], endpoint="quote")
def get_quote():
    try:
        mem = memory.load()
        skills = [s.get("name") for s in mem.get("skills", []) if s.get("name")]
        skills_str = ", ".join(skills)
        # Prefer LLM-generated quote when available
        if llm_client:
            try:
                prompt = (
                    "Produce a short (1-2 sentence) inspirational quote encouraging the user "
                    "to learn, build, and iterate. Tailor it to the user's skills if available. "
                    f"Skills: {skills_str}\n\nKeep it fresh and motivating."
                )
                resp = llm_client.ChatCompletion.create(
                    model="gpt-3.5-turbo",
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.8,
                    max_tokens=60,
                )
                text = resp["choices"][0]["message"]["content"].strip()
                return jsonify({"quote": text})
            except Exception:
                # fallthrough to fallback quote
                logging.exception("LLM quote generation failed")

        # deterministic fallback
        fallback = "Keep experimenting — small projects lead to big growth."
        return jsonify({"quote": fallback})
    except Exception as exc:
        logging.exception("Quote failed")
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
