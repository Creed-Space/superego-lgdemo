import traceback
from typing import Annotated, Optional

from fastapi import APIRouter, Header, HTTPException, Response, status
from langgraph.checkpoint.base import BaseCheckpointSaver
from pydantic import BaseModel, Field, SecretStr

from backend_models import SESSION_ID_PATTERN
from keystore import keystore

# Create the router instance
router = APIRouter(prefix="/api/key", tags=["api_key"])

# The shared checkpointer is set by backend_server_async.py. Compiled graphs are
# stored per opaque session in the keystore and are never assigned globally.
checkpointer_instance: Optional[BaseCheckpointSaver] = None


# Model for API key submission
class ApiKeyRequest(BaseModel):
    api_key: SecretStr = Field(min_length=1, max_length=8192)


SessionHeader = Annotated[
    str,
    Header(
        alias="X-Session-ID",
        min_length=64,
        max_length=64,
        pattern=SESSION_ID_PATTERN,
    ),
]


async def reinitialize_models(session_id: str, generation: int) -> bool:
    """Reinitialize the models and workflow with the new API key.

    This function is called when the API key is set through the API endpoint.
    It recreates the models and workflow using the new API key.

    Args:
        session_id: The session ID associated with the API key
    """
    # Import here to avoid circular imports
    from superego_core_async import create_models, create_workflow

    try:
        api_key = keystore.get_key(session_id)
        if not api_key:
            return False
        checkpointer = checkpointer_instance
        if checkpointer is None:
            return False

        superego_model, inner_model = create_models(api_key)
        if superego_model is not None and inner_model is not None:
            (
                new_graph_app,
                returned_checkpointer,
                new_inner_agent_app,
            ) = await create_workflow(
                superego_model=superego_model,
                inner_model=inner_model,
                checkpointer=checkpointer,
            )
            if returned_checkpointer is not checkpointer:
                return False
            return keystore.set_runtime(
                session_id,
                generation,
                new_graph_app,
                new_inner_agent_app,
            )
        return False
    except Exception:
        print("Error reinitializing session workflow")
        traceback.print_exc()
        return False


@router.post("/set")
async def set_api_key(request: ApiKeyRequest, x_session_id: SessionHeader):
    """Bind one API key and compiled workflow to one opaque session."""
    try:
        api_key = request.api_key.get_secret_value()
        generation, key_changed = keystore.set_key(x_session_id, api_key)
        if key_changed or keystore.get_runtime(x_session_id) is None:
            success = await reinitialize_models(x_session_id, generation)
            if not success:
                raise HTTPException(
                    status_code=503,
                    detail="The session workflow could not be initialized. Retry the request.",
                )
        return {
            "status": "success",
            "message": "API key and workflow are ready for this session",
        }
    except HTTPException:
        raise
    except Exception:
        print("Error setting API key")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/check")
async def check_api_key(x_session_id: SessionHeader):
    """Check whether this bearer session has a ready workflow."""
    has_key = keystore.has_key(x_session_id)
    ready = keystore.get_runtime(x_session_id) is not None

    if has_key and ready:
        return {
            "status": "success",
            "message": "API key and workflow are ready",
            "has_key": True,
            "ready": True,
        }
    return {
        "status": "needs_api_key",
        "message": "Set an API key for this session",
        "has_key": has_key,
        "ready": False,
    }


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def clear_api_key(x_session_id: SessionHeader):
    """Remove the API key and compiled workflow for this session."""
    keystore.delete_key(x_session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
