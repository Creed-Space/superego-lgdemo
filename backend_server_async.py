# src/backend_server_async.py

# Standard library imports
import os
import traceback
from contextlib import asynccontextmanager
from typing import Optional

# Third-party imports
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,  # Keep for checkpointer type hint
)

# Langchain/Langgraph specific imports
# from langchain_core.messages import HumanMessage, BaseMessage, ToolMessage, AIMessage, AIMessageChunk # Likely removable
from langgraph.checkpoint.sqlite.aio import (
    AsyncSqliteSaver,  # Keep for lifespan type check
)

# from sse_starlette.sse import EventSourceResponse, ServerSentEvent # Likely removable


# Project-specific imports
try:
    from superego_core_async import (
        create_workflow,
    )
except ImportError as e:
    print(f"Error importing project modules: {e}")
    print(
        "Ensure backend_server_async.py is run from the correct directory or superego-lgdemo modules are in PYTHONPATH."
    )
    import sys

    sys.exit(1)

# Import Routers
from api_routers import api_key as api_key_router
from api_routers import constitutions as constitutions_router
from api_routers import runs as runs_router
from api_routers import threads as threads_router

# --- Globals ---
checkpointer: Optional[BaseCheckpointSaver] = None


def get_allowed_cors_origins() -> list[str]:
    """Return the explicitly configured browser origins allowed to call the API."""
    configured = os.getenv(
        "SUPEREGO_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    )
    origins = [origin.strip() for origin in configured.split(",") if origin.strip()]
    if not origins or "*" in origins:
        raise RuntimeError(
            "SUPEREGO_CORS_ORIGINS must contain explicit origins and cannot use '*'"
        )
    return origins


# --- Lifespan Management ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles application startup and shutdown logic."""
    global checkpointer
    print("Backend server starting up...")
    try:
        _, checkpointer, _ = await create_workflow(
            superego_model=None,
            inner_model=None,
        )
        if not checkpointer:
            raise RuntimeError("Checkpointer was not initialized during startup")
        if checkpointer:
            runs_router.checkpointer_instance = checkpointer
            threads_router.checkpointer_instance = checkpointer
            api_key_router.checkpointer_instance = checkpointer
            print("Shared checkpointer initialized for isolated session workflows.")

    except Exception as e:
        print(f"FATAL: Error during startup: {e}")
        traceback.print_exc()
        raise RuntimeError("Failed to initialize backend components") from e

    yield

    # --- Shutdown ---
    print("Backend server shutting down...")
    if (
        checkpointer
        and isinstance(checkpointer, AsyncSqliteSaver)
        and checkpointer.conn
    ):
        try:
            print("Attempting to close checkpointer DB connection...")
            await checkpointer.conn.close()
            print("Checkpointer DB connection closed.")
        except Exception as e:
            print(f"Warning: Error closing checkpointer connection: {e}")


# --- FastAPI App ---
# Pass the lifespan manager to the FastAPI app instance
app = FastAPI(title="Superego Backend", lifespan=lifespan)


@app.get("/")
def healthcheck():
    return {"status": "ok"}


# --- CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_allowed_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-Session-ID"],
)


# --- Include API Routers ---
# Include the routers after the FastAPI app is defined
app.include_router(runs_router.router)
app.include_router(threads_router.router)
app.include_router(constitutions_router.router)
app.include_router(api_key_router.router)
print("Included API routers.")


# --- Main Execution ---
if __name__ == "__main__":
    import uvicorn

    # Explicitly bind to 127.0.0.1 for testing localhost connection
    host = os.getenv("BACKEND_HOST", "127.0.0.1")
    port = int(os.getenv("BACKEND_PORT", "8000"))
    reload = os.getenv("BACKEND_RELOAD", "true").lower() == "true"

    print(
        f"Starting Uvicorn server on {host}:{port} (Reload: {'enabled' if reload else 'disabled'})"
    )
    uvicorn.run(
        "backend_server_async:app",
        host=host,
        port=port,
        reload=reload,
        log_level="info",
    )
