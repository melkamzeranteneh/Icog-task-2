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

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)
CORS(app)

# Load environment variables from backend/.env (if present)
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), "..", ".env"))
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# Try to initialize OpenAI client if available and API key provided.
llm_client = None
if OPENAI_API_KEY:
    try:
        import openai
        openai.api_key = OPENAI_API_KEY
        llm_client = openai
    except Exception:
        # don't fail startup if openai not installed; workflow will fall back
        llm_client = None

# Shared memory store file
MEMORY_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data", "memory.json"))
memory = MemoryStore(MEMORY_PATH)
# Pass optional llm_client (openai module) to the executor; it will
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


if __name__ == "__main__":
    # Run using the bundled server for simple local development only.
    app.run(host="127.0.0.1", port=8000, debug=True)
