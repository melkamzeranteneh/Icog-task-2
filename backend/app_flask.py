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

logging.basicConfig(level=logging.INFO)
app = Flask(__name__)
CORS(app)

# Shared memory store file
MEMORY_PATH = "e:/New/Icog-task-2/backend/data/memory.json"
memory = MemoryStore(MEMORY_PATH)
executor = WorkflowExecutor(memory=memory)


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
