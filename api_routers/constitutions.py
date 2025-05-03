# api_routers/constitutions.py
import logging
import traceback
import uuid
from typing import List, Optional, Dict, Any
from fastapi import APIRouter, HTTPException, Path as FastApiPath, UploadFile, File, Form, Body
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

# Project-specific imports
from backend_models import ConstitutionHierarchy, ConstitutionMetadata, ConstitutionSubmission, MarketplaceItem, MarketplaceResponse, MarketplaceSearchParams
try:
    from constitution_utils import (
        get_constitution_hierarchy, 
        get_constitution_content, 
        save_constitution_content, 
        get_marketplace_items, 
        search_marketplace, 
        get_marketplace_item, 
        submit_constitution,
        get_popular_tags,
        find_similar_constitutions,
        update_stars,
        increment_downloads,
        fork_constitution,
        approve_constitution,
        reject_constitution,
        get_file_constitutions
    )
except ImportError as e:
    print(f"Error importing constitution_utils in constitutions router: {e}")
    # Handle appropriately, maybe raise an error or log
    raise

# Define models for approval/rejection
class ConstitutionApproval(BaseModel):
    feedback: Optional[str] = None

class ConstitutionRejection(BaseModel):
    reason: str

router = APIRouter()

@router.get("/api/constitutions", response_model=ConstitutionHierarchy)
async def get_constitutions_endpoint():
    """Returns a hierarchical structure of available constitutions."""
    try:
        # Call the new utility function that returns the hierarchy directly
        hierarchy = get_constitution_hierarchy()
        return hierarchy
    except Exception as e:
        logging.error(f"Error loading constitutions in endpoint: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to load constitutions: {str(e)}")

@router.get("/api/constitutions/{relativePath:path}/content", response_model=str)
async def get_constitution_content_endpoint(
    relativePath: str = FastApiPath(..., title="The relative path of the constitution")
):
    """Returns the raw text content of a single constitution."""
    try:
        content = get_constitution_content(relativePath)
        if content is None:
            raise HTTPException(status_code=404, detail=f"Constitution '{relativePath}' not found or invalid.")
        return PlainTextResponse(content=content)
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting content for constitution {relativePath}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to load content for constitution '{relativePath}'.")

@router.post("/api/marketplace/constitutions", response_model=ConstitutionMetadata)
async def submit_constitution_endpoint(
    title: str = Form(...),
    description: str = Form(...),
    content: str = Form(...),
    tags: List[str] = Form(...),
    privacy: str = Form(...),
    author: str = Form(...),
    email: Optional[str] = Form(None)
):
    """Submits a new constitution to the marketplace."""
    try:
        submission = ConstitutionSubmission(
            title=title,
            description=description,
            content=content,
            tags=tags,
            privacy=privacy,
            author=author,
            email=email
        )
        result = submit_constitution(submission)
        return result
    except Exception as e:
        logging.error(f"Error submitting constitution: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to submit constitution: {str(e)}")

@router.get("/api/marketplace/constitutions", response_model=MarketplaceResponse)
async def get_marketplace_items_endpoint(
    page: int = 1,
    per_page: int = 20,
    sort_by: str = "created_at",
    sort_order: str = "desc"
):
    """Returns paginated marketplace items."""
    try:
        result = get_marketplace_items(page, per_page, sort_by, sort_order)
        return result
    except Exception as e:
        logging.error(f"Error getting marketplace items: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get marketplace items: {str(e)}")

@router.post("/api/marketplace/search", response_model=MarketplaceResponse)
async def search_marketplace_endpoint(
    search_params: MarketplaceSearchParams = Body(...)
):
    """Searches constitutions in the marketplace based on provided parameters."""
    try:
        result = search_marketplace(search_params)
        return result
    except Exception as e:
        logging.error(f"Error searching marketplace: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to search marketplace: {str(e)}")

@router.get("/api/marketplace/constitutions/{id}", response_model=MarketplaceItem)
async def get_marketplace_item_endpoint(
    id: str
):
    """Returns a specific marketplace item by ID."""
    try:
        result = get_marketplace_item(id)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Constitution with ID '{id}' not found.")
        return result
    except HTTPException:
        raise
    except Exception as e:
        logging.error(f"Error getting marketplace item {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get marketplace item: {str(e)}")

@router.get("/api/marketplace/tags", response_model=List[Dict[str, Any]])
async def get_popular_tags_endpoint(
    limit: int = 20
):
    """Returns the most popular tags used in the marketplace."""
    try:
        result = get_popular_tags(limit)
        return result
    except Exception as e:
        logging.error(f"Error getting popular tags: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to get popular tags: {str(e)}")

@router.get("/api/marketplace/constitutions/{id}/similar", response_model=List[MarketplaceItem])
async def get_similar_constitutions_endpoint(
    id: str,
    limit: int = 5
):
    """Returns constitutions similar to the specified one."""
    try:
        result = find_similar_constitutions(id, limit)
        return result
    except Exception as e:
        logging.error(f"Error finding similar constitutions for {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to find similar constitutions: {str(e)}")

@router.post("/api/marketplace/constitutions/{id}/star", response_model=Dict[str, Any])
async def star_constitution_endpoint(
    id: str,
    increment: bool = True
):
    """Updates the star count for a constitution."""
    try:
        new_count = update_stars(id, increment)
        if new_count is None:
            raise HTTPException(status_code=404, detail=f"Constitution with ID '{id}' not found.")
        return {"id": id, "stars": new_count}
    except Exception as e:
        logging.error(f"Error starring constitution {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to update star count: {str(e)}")

@router.post("/api/marketplace/constitutions/{id}/download", response_model=Dict[str, Any])
async def download_constitution_endpoint(
    id: str
):
    """Increments the download count for a constitution."""
    try:
        new_count = increment_downloads(id)
        if new_count is None:
            raise HTTPException(status_code=404, detail=f"Constitution with ID '{id}' not found.")
        return {"id": id, "downloads": new_count}
    except Exception as e:
        logging.error(f"Error updating download count for {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to update download count: {str(e)}")

@router.post("/api/marketplace/constitutions/{id}/fork", response_model=ConstitutionMetadata)
async def fork_constitution_endpoint(
    id: str,
    author: str = Form(...)
):
    """Creates a fork of an existing constitution."""
    try:
        result = fork_constitution(id, author)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Constitution with ID '{id}' not found.")
        new_metadata, original_id = result
        return new_metadata
    except Exception as e:
        logging.error(f"Error forking constitution {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to fork constitution: {str(e)}")

@router.post("/api/marketplace/constitutions/{id}/approve", response_model=Dict[str, Any])
async def approve_constitution_endpoint(
    id: str,
    approval: ConstitutionApproval = Body(...)
):
    """Approves a constitution and sends a notification email."""
    try:
        success, message = await approve_constitution(id, approval.feedback)
        if not success:
            raise HTTPException(status_code=404, detail=message)
        return {"id": id, "status": "approved", "message": message}
    except Exception as e:
        logging.error(f"Error approving constitution {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to approve constitution: {str(e)}")

@router.post("/api/marketplace/constitutions/{id}/reject", response_model=Dict[str, Any])
async def reject_constitution_endpoint(
    id: str,
    rejection: ConstitutionRejection = Body(...)
):
    """Rejects a constitution and sends a notification email."""
    try:
        success, message = await reject_constitution(id, rejection.reason)
        if not success:
            raise HTTPException(status_code=404, detail=message)
        return {"id": id, "status": "rejected", "message": message}
    except Exception as e:
        logging.error(f"Error rejecting constitution {id}: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to reject constitution: {str(e)}")

@router.get("/api/file-constitutions", response_model=List[MarketplaceItem])
async def get_file_constitutions_endpoint():
    """Returns constitutions from the local file system."""
    try:
        file_constitutions = get_file_constitutions()
        return file_constitutions
    except Exception as e:
        logging.error(f"Error loading file constitutions in endpoint: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Failed to load file constitutions: {str(e)}")
