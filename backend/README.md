
# Backend - Skill & Career Tracker API

Run steps (PowerShell):

1. Create and activate a venv (optional but recommended):

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Set `OPENAI_API_KEY` in environment if you want OpenAI usage (the app
   falls back to deterministic generators if key is missing).

3. Run the server:

```powershell
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Notes about optional LangChain / Pydantic v2:

- The core `requirements.txt` pins `pydantic==1.10.x` to keep the default
   environment simple and compatible with the current FastAPI code.
- If you want to install LangChain or other newer libraries that require
   `pydantic>=2.7.4`, create a separate virtualenv and install
   `requirements-optional.txt` there (see that file for recommended pins).
- Installing the optional requirements into the same environment as the
   core requirements will produce pydantic/FastAPI version conflicts.

Example (PowerShell):

```powershell
# create isolated env for LangChain
python -m venv .venv-langchain
.\.venv-langchain\Scripts\Activate.ps1
python -m pip install --upgrade pip setuptools wheel
python -m pip install -r requirements-optional.txt
```

Or use the provided helper script `run-langchain.ps1` from the `backend`
folder which automates venv creation and installation using
`requirements-langchain-pydantic2.txt`.

```powershell
cd E:\New\Icog-task-2\backend
.\run-langchain.ps1
```

Flask-based lightweight backend (no Pydantic/FastAPI)
--------------------------------------------------

If you'd like to avoid any Pydantic / FastAPI version complications, a
minimal Flask backend is provided in `app_flask.py`. It uses the same
file-based `MemoryStore` and the deterministic `WorkflowExecutor` but
accepts plain JSON dicts.

To run (recommended for a simple, dependency-light environment):

```powershell
cd E:\New\Icog-task-2\backend
python -m pip install --user -r requirements-flask.txt
python app_flask.py
```

This starts a development server at `http://127.0.0.1:8000` with the
endpoints: `/intake`, `/tasks`, `/skills`, `/hobbies`, `/memory`.


Files of interest:
- `app/main.py` : FastAPI endpoints
- `app/memory.py`: Safe JSON memory store
- `app/langgraph_workflow.py`: Deterministic workflow implementation
- `app/models.py`: Pydantic models for API types
