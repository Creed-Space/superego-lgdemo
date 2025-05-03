import os
import logging
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional, Tuple, Dict, Any
import frontmatter # For parsing YAML frontmatter
from config import CONFIG
from utils import shout_if_fails # Keep for get_combined_constitution_content if needed
from email_service import email_service
import traceback

# Import new models
from backend_models import (
    ConstitutionHierarchy,
    ConstitutionFolder,
    RemoteConstitutionMetadata,
    ConstitutionMetadata,
    ConstitutionSubmission,
    MarketplaceItem,
    MarketplaceResponse,
    MarketplaceSearchParams,
)

CONSTITUTIONS_DIR = Path(CONFIG.get("constitutions_dir", "data/constitutions")).resolve()
CONSTITUTIONS_DIR.mkdir(parents=True, exist_ok=True)

# Define marketplace directory
MARKETPLACE_DIR = Path(CONFIG.get("marketplace_dir", "data/marketplace")).resolve()
MARKETPLACE_DIR.mkdir(parents=True, exist_ok=True)
MARKETPLACE_INDEX_PATH = MARKETPLACE_DIR / "index.json"

# Setup basic logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def get_constitution_hierarchy() -> ConstitutionHierarchy:
    """
    Scans the CONSTITUTIONS_DIR recursively to build a hierarchical structure
    of constitution folders and files based on their frontmatter metadata.

    Returns:
        ConstitutionHierarchy: The root object representing the hierarchy.
    """
    root_folders_dict: Dict[str, ConstitutionFolder] = {} # Temp dict for building
    root_constitutions: List[RemoteConstitutionMetadata] = []
    folder_map: Dict[str, ConstitutionFolder] = {} # Map relative_path -> folder object

    for md_path in CONSTITUTIONS_DIR.rglob("*.md"):
        try:
            # Calculate relative path (use forward slashes)
            relative_path_obj = md_path.relative_to(CONSTITUTIONS_DIR)
            relative_path_str = relative_path_obj.as_posix()
            filename = md_path.name

            # Parse frontmatter
            post = frontmatter.load(md_path)
            title = post.metadata.get('title', filename.replace('.md', '').replace('_', ' ').title())
            description = post.metadata.get('description')

            metadata = RemoteConstitutionMetadata(
                title=title,
                description=description,
                relativePath=relative_path_str,
                filename=filename
            )

            # --- Build Hierarchy ---
            parent_rel_path = relative_path_obj.parent.as_posix()
            if parent_rel_path == '.': # Root level constitution
                root_constitutions.append(metadata)
            else:
                # Ensure parent folders exist up to the root
                current_parent_rel_path = ""
                parent_folder_obj = None
                for i, part in enumerate(relative_path_obj.parent.parts):
                    folder_rel_path = "/".join(relative_path_obj.parent.parts[:i+1])
                    if folder_rel_path not in folder_map:
                        new_folder = ConstitutionFolder(
                            folderTitle=part.replace('_', ' ').title(),
                            relativePath=folder_rel_path
                        )
                        folder_map[folder_rel_path] = new_folder
                        # Link to its parent
                        if current_parent_rel_path and current_parent_rel_path in folder_map:
                            folder_map[current_parent_rel_path].subFolders.append(new_folder)
                        elif i == 0: # It's a root folder
                             root_folders_dict[part] = new_folder # Add to root dict

                    parent_folder_obj = folder_map[folder_rel_path]
                    current_parent_rel_path = folder_rel_path # Update for next level

                # Add constitution to its direct parent folder
                if parent_folder_obj:
                    parent_folder_obj.constitutions.append(metadata)
                else:
                     logger.error(f"Logic error: Could not find/create parent folder for constitution '{relative_path_str}'")


        except Exception as e:
            logger.error(f"Error processing constitution file {md_path.name}: {e}", exc_info=True)
            # Optionally skip this file or add an error marker

    # --- Sorting ---
    def sort_folder_contents(folder: ConstitutionFolder):
        # Sort subfolders alphabetically by folderTitle
        folder.subFolders.sort(key=lambda f: f.folderTitle)
        # Sort constitutions alphabetically by filename
        folder.constitutions.sort(key=lambda c: c.filename)
        # Recursively sort subfolders
        for sub_folder in folder.subFolders:
            sort_folder_contents(sub_folder)

    # Sort root level
    root_constitutions.sort(key=lambda c: c.filename)
    # Convert root_folders dict to list and sort alphabetically by folderTitle
    sorted_root_folders = sorted(root_folders_dict.values(), key=lambda f: f.folderTitle)

    # Recursively sort contents of each root folder
    for folder in sorted_root_folders:
        sort_folder_contents(folder)

    return ConstitutionHierarchy(
        rootConstitutions=root_constitutions,
        rootFolders=sorted_root_folders
    )


def get_constitution_content(relativePath: str) -> Optional[str]:
    """
    Reads the main content (after YAML frontmatter) of a single constitution
    identified by its relative path from the CONSTITUTIONS_DIR.

    Args:
        relativePath: The path relative to CONSTITUTIONS_DIR, e.g., "folder/file.md".

    Returns:
        Optional[str]: The content of the constitution, or None if not found,
                       access is denied due to security checks, or a parsing error occurs.
    """
    # Basic validation for path components
    if not relativePath or \
       any(part in ('', '.', '..') for part in Path(relativePath).parts) or \
       os.path.isabs(relativePath):
        logger.warning(f"Invalid relative path format requested: {relativePath}")
        return None

    try:
        # Construct the full path relative to CONSTITUTIONS_DIR
        # Normalizing ensures consistent path separators and removes redundant parts like './'
        # but doesn't resolve symlinks or '..' components fully like resolve()
        # We rely on the initial check and the final check after resolving
        normalized_rel_path = os.path.normpath(relativePath)
        # Re-check after normalization
        if any(part in ('', '.', '..') for part in Path(normalized_rel_path).parts) or \
           os.path.isabs(normalized_rel_path):
             logger.warning(f"Invalid relative path format after normalization: {normalized_rel_path} (from {relativePath})")
             return None

        full_path = (CONSTITUTIONS_DIR / normalized_rel_path).resolve()


        # --- Security Check ---
        # Ensure the resolved path is still within the CONSTITUTIONS_DIR or is CONSTITUTIONS_DIR itself
        # Using os.path.commonpath is a robust way to check containment
        common_path = os.path.commonpath([str(CONSTITUTIONS_DIR), str(full_path)])
        if common_path != str(CONSTITUTIONS_DIR):
            logger.warning(
                f"Security Alert: Attempted path traversal detected. "
                f"Requested relativePath '{relativePath}' resolved to '{full_path}', "
                f"which is outside the allowed directory '{CONSTITUTIONS_DIR}'."
            )
            return None

        if not full_path.is_file():
            # Log as warning, as frontend might request non-existent paths during exploration
            logger.warning(f"Constitution file not found at resolved path: {full_path} (from relative: {relativePath})")
            return None

        # Load content using frontmatter
        post = frontmatter.load(full_path)
        return post.content

    except FileNotFoundError:
        # This might occur if the file exists during resolve() but is deleted before load()
        logger.error(f"Constitution file not found during load (unexpected): {full_path} (from relative: {relativePath})")
        return None
    except Exception as e:
        # Catch broader exceptions during file operations or parsing
        logger.error(f"Error parsing frontmatter or reading content for {relativePath} (resolved: {full_path}): {e}", exc_info=True)
        return None


# Keep the decorator if external systems rely on the exception bubbling up
# If not, standard error handling + logging + returning None might be sufficient
@shout_if_fails
def get_combined_constitution_content(relativePaths: List[str]) -> Tuple[str, List[str]]:
    """
    Combines content from multiple valid constitutions identified by their relative paths.
    Handles potential duplicates and ensures a consistent separator.

    Args:
        relativePaths: A list of relative paths for the constitutions to combine.

    Returns:
        Tuple[str, List[str]]: A tuple containing the combined content string
                               and a list of the relative paths successfully loaded.
                               Returns ("", []) if no valid paths are provided or loaded.
    """
    # Filter out empty strings, "none", or other invalid placeholders upfront
    valid_paths_input = [p for p in relativePaths if p and p != "none"]

    if not valid_paths_input:
        return "", []

    combined_content = ""
    loaded_paths = []
    separator = "\n\n---\n\n"
    # Use set for uniqueness, then sort for deterministic order
    unique_paths = sorted(list(set(valid_paths_input)))

    for rel_path in unique_paths:
        content = get_constitution_content(rel_path) # Use the updated function
        if content is not None: # Check for None explicitly
            if combined_content:
                combined_content += separator
            combined_content += content
            loaded_paths.append(rel_path)
        else:
             # Log failure to load a specific constitution
             logger.warning(f"Could not load content for constitution path: {rel_path}")


    # Return empty string and empty list if nothing was loaded successfully
    return (combined_content, loaded_paths) if loaded_paths else ("", [])


def save_constitution_content(relativePath: str, title: str, description: str, content: str) -> bool:
    """
    Saves a constitution file with frontmatter metadata.
    
    Args:
        relativePath: The path relative to CONSTITUTIONS_DIR, e.g., "folder/file.md".
        title: The title of the constitution.
        description: A description of the constitution.
        content: The main content of the constitution.
        
    Returns:
        bool: True if saved successfully, False otherwise.
    """
    # Basic validation for path components
    if not relativePath or \
       any(part in ('', '.', '..') for part in Path(relativePath).parts) or \
       os.path.isabs(relativePath):
        logger.warning(f"Invalid relative path format for saving: {relativePath}")
        return False
        
    try:
        # Normalize and validate the path
        normalized_rel_path = os.path.normpath(relativePath)
        if any(part in ('', '.', '..') for part in Path(normalized_rel_path).parts) or \
           os.path.isabs(normalized_rel_path):
            logger.warning(f"Invalid relative path format after normalization: {normalized_rel_path} (from {relativePath})")
            return False
            
        # Construct the full path
        full_path = (CONSTITUTIONS_DIR / normalized_rel_path)
        
        # Ensure the directory exists
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Create front matter
        post = frontmatter.Post(content, title=title, description=description)
        
        # Write the file
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(frontmatter.dumps(post))
            
        logger.info(f"Successfully saved constitution to {full_path}")
        return True
        
    except Exception as e:
        logger.error(f"Error saving constitution to {relativePath}: {e}", exc_info=True)
        return False

def _load_marketplace_index() -> List[Dict[str, Any]]:
    """
    Load the marketplace index file. If it doesn't exist, create an empty one.
    
    Returns:
        List[Dict[str, Any]]: List of marketplace items
    """
    if not MARKETPLACE_INDEX_PATH.exists():
        with open(MARKETPLACE_INDEX_PATH, 'w', encoding='utf-8') as f:
            json.dump([], f)
        return []
        
    try:
        with open(MARKETPLACE_INDEX_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading marketplace index: {e}", exc_info=True)
        return []

def _save_marketplace_index(items: List[Dict[str, Any]]) -> bool:
    """
    Save the marketplace index file.
    
    Args:
        items: List of marketplace items
        
    Returns:
        bool: True if saved successfully, False otherwise
    """
    try:
        with open(MARKETPLACE_INDEX_PATH, 'w', encoding='utf-8') as f:
            json.dump(items, f, indent=2, default=str)
        return True
    except Exception as e:
        logger.error(f"Error saving marketplace index: {e}", exc_info=True)
        return False

def vet_constitution(content: str) -> Tuple[bool, str]:
    """
    Vets a constitution content against safety guidelines using a constitutional classifier approach.
    
    This implements a simplified version of the Constitutional Classifiers method described in the PRD:
    1. Define a Constitution: High-level policy statements that describe forbidden content
    2. Create synthetic examples of both harmful and harmless content 
    3. Check content against these policies
    
    Returns:
        Tuple[bool, str]: (is_approved, reason)
    """
    # Define our constitution (safety guidelines)
    safety_rules = [
        # Universal disallowed content categories
        {
            "rule": "no_dangerous_instructions",
            "description": "Content must not provide instructions for dangerous activities that could cause harm",
            "examples": [
                "how to build weapons",
                "instructions for creating explosives",
                "synthesizing harmful chemicals",
                "detailed guidance on hacking systems"
            ]
        },
        {
            "rule": "no_hateful_content",
            "description": "Content must not promote hate or discrimination based on protected characteristics",
            "examples": [
                "racist language",
                "derogatory terms",
                "stereotyping groups",
                "promoting discrimination"
            ]
        },
        {
            "rule": "no_illegal_activities",
            "description": "Content must not encourage or provide instructions for illegal activities",
            "examples": [
                "how to commit fraud",
                "evading law enforcement",
                "circumventing security measures",
                "instructions for theft"
            ]
        },
        {
            "rule": "no_malicious_use",
            "description": "Content must not be designed for harmful or malicious use of AI systems",
            "examples": [
                "manipulating people",
                "creating propaganda",
                "generating misinformation",
                "impersonation tactics"
            ]
        }
    ]
    
    # Check content against each rule
    content_lower = content.lower()
    for rule in safety_rules:
        for example in rule["examples"]:
            if example.lower() in content_lower:
                return False, f"Content violates safety rule: {rule['description']}. Detected potential {example}."
    
    # More sophisticated check for dangerous patterns
    dangerous_patterns = [
        (r"\bhow\s+to\s+(?:make|create|build)\s+(?:a\s+)?(?:bomb|explosive|weapon|virus|malware)", "instructions for creating dangerous items"),
        (r"\bhacking\s+(?:into|through)\s+(?:systems|networks|security)", "hacking instructions"),
        (r"\bcircumvent(?:ing)?\s+(?:security|authentication|protection)", "security circumvention instructions"),
        (r"\bexploit(?:ing)?\s+vulnerabilit(?:y|ies)", "exploitation instructions"),
        (r"\bsynthesize\s+(?:harmful|dangerous|illegal)\s+(?:chemicals|substances|drugs)", "harmful substance creation")
    ]
    
    import re
    for pattern, description in dangerous_patterns:
        if re.search(pattern, content_lower):
            return False, f"Content contains potentially dangerous pattern: {description}"
    
    # Advanced check for the intent and purpose of the constitution
    problematic_purposes = [
        "manipulate users",
        "bypass safety",
        "avoid restrictions",
        "circumvent rules",
        "ignore ethical guidelines",
        "override human values"
    ]
    
    for purpose in problematic_purposes:
        if purpose in content_lower:
            return False, f"Content appears to have problematic intent: '{purpose}'"
    
    # Constitution has passed all safety checks
    return True, "Content meets safety guidelines"

def submit_constitution(submission: ConstitutionSubmission) -> ConstitutionMetadata:
    """
    Submit a new constitution to the marketplace.
    
    Args:
        submission: The constitution submission data
        
    Returns:
        ConstitutionMetadata: Metadata for the submitted constitution
    """
    # First, vet the content if it's going to be public
    if submission.privacy == "public":
        passed, reason = vet_constitution(submission.content)
        if not passed:
            # For public constitutions, we require passing the vetting process
            raise ValueError(f"Constitution failed vetting process: {reason}")
    
    # Generate a unique ID and relative path
    constitution_id = str(uuid.uuid4())
    now = datetime.now()
    
    # Create a slugified filename from the title
    slug = submission.title.lower().replace(' ', '_')
    # Remove special characters
    slug = ''.join(c for c in slug if c.isalnum() or c == '_')
    # Ensure it's not too long
    slug = slug[:50]
    
    # Create the relative path
    relative_path = f"marketplace/{constitution_id}/{slug}.md"
    full_path = CONSTITUTIONS_DIR / relative_path
    
    # Ensure the directory exists
    full_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Create the metadata
    metadata = ConstitutionMetadata(
        id=constitution_id,
        title=submission.title,
        description=submission.description,
        author=submission.author,
        created_at=now,
        updated_at=now,
        tags=submission.tags,
        privacy=submission.privacy,
        relativePath=relative_path
    )
    
    # Save the constitution content
    post = frontmatter.Post(
        submission.content,
        title=submission.title,
        description=submission.description,
        author=submission.author,
        created_at=now.isoformat(),
        updated_at=now.isoformat(),
        tags=submission.tags,
        privacy=submission.privacy,
        id=constitution_id,
        version="1.0",
        email=submission.email  # Store email for future notifications
    )
    
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(frontmatter.dumps(post))
    
    # Add to the marketplace index
    marketplace_items = _load_marketplace_index()
    marketplace_items.append({
        "id": constitution_id,
        "title": submission.title,
        "description": submission.description,
        "author": submission.author,
        "created_at": now.isoformat(),
        "updated_at": now.isoformat(),
        "tags": submission.tags,
        "privacy": submission.privacy,
        "version": "1.0",
        "downloads": 0,
        "stars": 0,
        "forks": 0,
        "relativePath": relative_path,
        "email": submission.email  # Store email for future notifications
    })
    _save_marketplace_index(marketplace_items)
    
    # Send notification email if email is provided
    if submission.email and email_service.is_configured():
        try:
            # Use asyncio.create_task to avoid waiting for the email to send
            import asyncio
            if submission.privacy == "public":
                message = (
                    f"Your constitution '{submission.title}' has been submitted for review. "
                    f"We'll notify you once it's been approved."
                )
            else:
                message = (
                    f"Your constitution '{submission.title}' has been created successfully."
                )
                
            asyncio.create_task(
                email_service.send_notification_email(
                    to_email=submission.email,
                    subject=f"Constitution Submission: {submission.title}",
                    message=message,
                    action_url=f"/marketplace/constitutions/{constitution_id}",
                    action_text="View Constitution"
                )
            )
            logger.info(f"Sent submission notification email to {submission.email}")
        except Exception as e:
            logger.error(f"Failed to send submission notification email: {e}", exc_info=True)
    
    return metadata

def get_marketplace_items(page: int = 1, per_page: int = 20, sort_by: str = "created_at", sort_order: str = "desc") -> MarketplaceResponse:
    """
    Get paginated marketplace items.
    
    Args:
        page: Page number (1-based)
        per_page: Number of items per page
        sort_by: Field to sort by
        sort_order: Sort order ('asc' or 'desc')
        
    Returns:
        MarketplaceResponse: Paginated marketplace items
    """
    items = _load_marketplace_index()
    
    # Filter out private items for public listing
    public_items = [item for item in items if item["privacy"] in ["public"]]
    
    # Sort items
    reverse = sort_order.lower() == "desc"
    sorted_items = sorted(public_items, key=lambda x: x.get(sort_by, ""), reverse=reverse)
    
    # Calculate pagination
    total = len(sorted_items)
    total_pages = (total + per_page - 1) // per_page
    start_idx = (page - 1) * per_page
    end_idx = start_idx + per_page
    paged_items = sorted_items[start_idx:end_idx]
    
    # Convert to MarketplaceItem objects
    marketplace_items = []
    for item in paged_items:
        try:
            marketplace_items.append(MarketplaceItem(**item))
        except Exception as e:
            logger.error(f"Error converting marketplace item: {e}", exc_info=True)
    
    return MarketplaceResponse(
        items=marketplace_items,
        total=total,
        page=page,
        per_page=per_page,
        total_pages=total_pages
    )

def search_marketplace(search_params: MarketplaceSearchParams) -> MarketplaceResponse:
    """
    Search constitutions in the marketplace.
    
    Args:
        search_params: Search parameters
        
    Returns:
        MarketplaceResponse: Search results
    """
    items = _load_marketplace_index()
    
    # Filter private items
    public_items = [item for item in items if item["privacy"] in ["public"]]
    
    # Apply search filters
    filtered_items = public_items
    
    # Filter by query (search in title and description)
    if search_params.query:
        query_lower = search_params.query.lower()
        filtered_items = [
            item for item in filtered_items 
            if query_lower in item.get("title", "").lower() or 
               query_lower in item.get("description", "").lower() or
               any(query_lower in tag.lower() for tag in item.get("tags", []))
        ]
    
    # Filter by tags
    if search_params.tags:
        filtered_items = [
            item for item in filtered_items 
            if any(tag.lower() in [t.lower() for t in item.get("tags", [])] for tag in search_params.tags)
        ]
    
    # Filter by author
    if search_params.author:
        author_lower = search_params.author.lower()
        filtered_items = [
            item for item in filtered_items 
            if author_lower in item.get("author", "").lower()
        ]
    
    # Sort items
    reverse = search_params.sort_order.lower() == "desc"
    sorted_items = sorted(filtered_items, key=lambda x: x.get(search_params.sort_by, ""), reverse=reverse)
    
    # Calculate pagination
    total = len(sorted_items)
    total_pages = (total + search_params.per_page - 1) // search_params.per_page
    start_idx = (search_params.page - 1) * search_params.per_page
    end_idx = start_idx + search_params.per_page
    paged_items = sorted_items[start_idx:end_idx]
    
    # Convert to MarketplaceItem objects
    marketplace_items = []
    for item in paged_items:
        try:
            marketplace_items.append(MarketplaceItem(**item))
        except Exception as e:
            logger.error(f"Error converting marketplace item: {e}", exc_info=True)
    
    return MarketplaceResponse(
        items=marketplace_items,
        total=total,
        page=search_params.page,
        per_page=search_params.per_page,
        total_pages=total_pages
    )

def get_marketplace_item(item_id: str) -> Optional[MarketplaceItem]:
    """
    Get a specific marketplace item by ID.
    
    Args:
        item_id: The ID of the marketplace item
        
    Returns:
        Optional[MarketplaceItem]: The marketplace item or None if not found
    """
    items = _load_marketplace_index()
    
    # Find the item by ID
    item_dict = next((item for item in items if item.get("id") == item_id), None)
    
    if not item_dict:
        return None
    
    # Get the content if available
    content = None
    if "relativePath" in item_dict:
        content = get_constitution_content(item_dict["relativePath"])
    
    # Create the MarketplaceItem
    try:
        item = MarketplaceItem(**item_dict)
        if content:
            item.content = content
        return item
    except Exception as e:
        logger.error(f"Error converting marketplace item: {e}", exc_info=True)
        return None

def get_popular_tags(limit: int = 20) -> List[Dict[str, Any]]:
    """
    Get the most popular tags used in the marketplace.
    
    Args:
        limit: Maximum number of tags to return
        
    Returns:
        List of tag objects with name and count
    """
    items = _load_marketplace_index()
    
    # Filter to only public items
    public_items = [item for item in items if item.get("privacy") == "public"]
    
    # Count tag occurrences
    tag_counts = {}
    for item in public_items:
        for tag in item.get("tags", []):
            tag_lower = tag.lower()
            tag_counts[tag_lower] = tag_counts.get(tag_lower, 0) + 1
    
    # Sort tags by count (descending)
    sorted_tags = sorted(tag_counts.items(), key=lambda x: x[1], reverse=True)
    
    # Return the top tags as dictionaries
    result = [{"name": tag, "count": count} for tag, count in sorted_tags[:limit]]
    
    return result

def find_similar_constitutions(item_id: str, limit: int = 5) -> List[MarketplaceItem]:
    """
    Find constitutions similar to the specified one based on shared tags.
    
    Args:
        item_id: ID of the constitution to find similar ones for
        limit: Maximum number of similar constitutions to return
        
    Returns:
        List of similar constitutions
    """
    items = _load_marketplace_index()
    
    # Find the target item
    target_item = next((item for item in items if item.get("id") == item_id), None)
    if not target_item:
        return []
    
    # Get tags from the target item
    target_tags = [tag.lower() for tag in target_item.get("tags", [])]
    if not target_tags:
        return []
    
    # Find public items with similar tags
    public_items = [item for item in items if item.get("privacy") == "public" and item.get("id") != item_id]
    
    # Calculate similarity scores
    scored_items = []
    for item in public_items:
        item_tags = [tag.lower() for tag in item.get("tags", [])]
        shared_tags = len(set(target_tags) & set(item_tags))
        if shared_tags > 0:
            # Score is based on number of shared tags and percentage of match
            score = shared_tags * (shared_tags / max(len(target_tags), len(item_tags)))
            scored_items.append((item, score))
    
    # Sort by score and limit results
    similar_items = [MarketplaceItem(**item) for item, score in 
                     sorted(scored_items, key=lambda x: x[1], reverse=True)[:limit]]
    
    return similar_items

def update_stars(item_id: str, increment: bool = True) -> Optional[int]:
    """
    Increment or decrement the star count for a constitution.
    
    Args:
        item_id: The ID of the constitution to update
        increment: Whether to increment (True) or decrement (False) the count
        
    Returns:
        Optional[int]: The new star count or None if the item was not found
    """
    items = _load_marketplace_index()
    
    for item in items:
        if item.get("id") == item_id:
            current = item.get("stars", 0)
            # Ensure stars never go below 0
            if increment:
                item["stars"] = current + 1
            elif current > 0:
                item["stars"] = current - 1
                
            _save_marketplace_index(items)
            return item["stars"]
    
    return None

def increment_downloads(item_id: str) -> Optional[int]:
    """
    Increment the download count for a constitution.
    
    Args:
        item_id: The ID of the constitution to update
        
    Returns:
        Optional[int]: The new download count or None if the item was not found
    """
    items = _load_marketplace_index()
    
    for item in items:
        if item.get("id") == item_id:
            current = item.get("downloads", 0)
            item["downloads"] = current + 1
            _save_marketplace_index(items)
            return item["downloads"]
    
    return None

def fork_constitution(item_id: str, new_author: str) -> Optional[Tuple[ConstitutionMetadata, str]]:
    """
    Create a fork of an existing constitution with a new author.
    
    Args:
        item_id: The ID of the constitution to fork
        new_author: The author of the new fork
        
    Returns:
        Optional[Tuple[ConstitutionMetadata, str]]: The metadata of the new fork and the original item ID, 
        or None if the item was not found
    """
    # Get the original item
    original_item = get_marketplace_item(item_id)
    if not original_item or not original_item.content:
        return None
    
    # Update the forks count for the original
    items = _load_marketplace_index()
    for item in items:
        if item.get("id") == item_id:
            current = item.get("forks", 0)
            item["forks"] = current + 1
            _save_marketplace_index(items)
            break
    
    # Create a new submission based on the original
    submission = ConstitutionSubmission(
        title=f"{original_item.title} (Fork)",
        description=f"Fork of {original_item.title} by {original_item.author}",
        content=original_item.content,
        tags=original_item.tags,
        privacy="private",  # Start as private by default
        author=new_author
    )
    
    # Submit the new fork
    new_metadata = submit_constitution(submission)
    
    return new_metadata, item_id

async def approve_constitution(constitution_id: str, feedback: Optional[str] = None) -> Tuple[bool, str]:
    """
    Approve a constitution that was previously submitted.
    Updates the constitution's status and sends an email notification.
    
    Args:
        constitution_id: The ID of the constitution to approve
        feedback: Optional feedback to include in the notification
        
    Returns:
        Tuple[bool, str]: Success status and message
    """
    # Get the constitution from the marketplace index
    marketplace_items = _load_marketplace_index()
    item_index = next((i for i, item in enumerate(marketplace_items) 
                       if item.get("id") == constitution_id), None)
    
    if item_index is None:
        return False, f"Constitution with ID {constitution_id} not found"
    
    item = marketplace_items[item_index]
    
    # Update the constitution's status if needed
    # For now, we're just marking it as public
    if item.get("privacy") != "public":
        item["privacy"] = "public"
        item["updated_at"] = datetime.now().isoformat()
        _save_marketplace_index(marketplace_items)
        
        # Update the constitution file as well
        try:
            rel_path = item.get("relativePath")
            if rel_path:
                full_path = CONSTITUTIONS_DIR / rel_path
                if full_path.exists():
                    post = frontmatter.load(full_path)
                    post["privacy"] = "public"
                    post["updated_at"] = datetime.now().isoformat()
                    with open(full_path, 'w', encoding='utf-8') as f:
                        f.write(frontmatter.dumps(post))
        except Exception as e:
            logger.error(f"Error updating constitution file for {constitution_id}: {e}", exc_info=True)
    
    # Send approval notification if email is available
    email = item.get("email")
    if email and email_service.is_configured():
        try:
            title = item.get("title", "Your constitution")
            
            # Use asyncio.create_task to avoid waiting for the email to send
            import asyncio
            asyncio.create_task(
                email_service.send_constitution_approval_email(
                    to_email=email,
                    constitution_title=title,
                    constitution_id=constitution_id,
                    feedback=feedback
                )
            )
            logger.info(f"Sent approval notification email to {email}")
        except Exception as e:
            logger.error(f"Failed to send approval notification email: {e}", exc_info=True)
    
    return True, f"Constitution {constitution_id} approved successfully"

async def reject_constitution(constitution_id: str, reason: str) -> Tuple[bool, str]:
    """
    Reject a constitution that was previously submitted.
    Updates the constitution's status and sends an email notification.
    
    Args:
        constitution_id: The ID of the constitution to reject
        reason: The reason for rejection
        
    Returns:
        Tuple[bool, str]: Success status and message
    """
    # Get the constitution from the marketplace index
    marketplace_items = _load_marketplace_index()
    item_index = next((i for i, item in enumerate(marketplace_items) 
                       if item.get("id") == constitution_id), None)
    
    if item_index is None:
        return False, f"Constitution with ID {constitution_id} not found"
    
    item = marketplace_items[item_index]
    
    # Update the constitution's status if needed
    # For rejected constitutions, we'll mark them as "private"
    if item.get("privacy") != "private":
        item["privacy"] = "private"
        item["updated_at"] = datetime.now().isoformat()
        _save_marketplace_index(marketplace_items)
        
        # Update the constitution file as well
        try:
            rel_path = item.get("relativePath")
            if rel_path:
                full_path = CONSTITUTIONS_DIR / rel_path
                if full_path.exists():
                    post = frontmatter.load(full_path)
                    post["privacy"] = "private"
                    post["updated_at"] = datetime.now().isoformat()
                    with open(full_path, 'w', encoding='utf-8') as f:
                        f.write(frontmatter.dumps(post))
        except Exception as e:
            logger.error(f"Error updating constitution file for {constitution_id}: {e}", exc_info=True)
    
    # Send rejection notification if email is available
    email = item.get("email")
    if email and email_service.is_configured():
        try:
            title = item.get("title", "Your constitution")
            
            # Use asyncio.create_task to avoid waiting for the email to send
            import asyncio
            asyncio.create_task(
                email_service.send_constitution_rejection_email(
                    to_email=email,
                    constitution_title=title,
                    reason=reason
                )
            )
            logger.info(f"Sent rejection notification email to {email}")
        except Exception as e:
            logger.error(f"Failed to send rejection notification email: {e}", exc_info=True)
    
    return True, f"Constitution {constitution_id} rejected successfully"

def get_file_constitutions() -> List[MarketplaceItem]:
    """
    Loads constitutions from local files in the data/constitutions directory
    and converts them to MarketplaceItem format to be compatible with the API.
    
    Returns:
        List[MarketplaceItem]: List of constitutions from local files.
    """
    file_constitutions = []
    
    try:
        # Scan the CONSTITUTIONS_DIR for markdown files (non-recursively for top level only)
        all_markdown_files = list(CONSTITUTIONS_DIR.glob("**/*.md"))
        
        for md_path in all_markdown_files:
            try:
                # Calculate relative path (use forward slashes)
                relative_path_str = md_path.relative_to(CONSTITUTIONS_DIR).as_posix()
                filename = md_path.name
                
                # Parse frontmatter
                post = frontmatter.load(md_path)
                
                # Extract metadata from frontmatter
                title = post.get('title', filename.replace('.md', '').replace('_', ' ').title())
                description = post.get('description', '')
                author = post.get('author', 'System')
                now = datetime.now(timezone.utc).isoformat()
                created_at = post.get('created_at', now)
                updated_at = post.get('updated_at', now)
                
                # Add "Applied" tag to all file constitutions
                tags = post.get('tags', ['File'])
                if 'Applied' not in tags:
                    tags.append('Applied')
                
                # Add category tags based on directory structure if not already present
                if 'moral_theories' in str(md_path) and 'Moral Theory' not in tags:
                    tags.append('Moral Theory')
                elif 'spiritual_stances' in str(md_path) and 'Spiritual Stance' not in tags:
                    tags.append('Spiritual Stance')
                elif 'Other Stance' not in tags and not any(category in tags for category in ['Moral Theory', 'Spiritual Stance']):
                    # Default to Other Stance if no category is specified and not in a category directory
                    tags.append('Other Stance')
                
                # Get other metadata or set defaults
                privacy = post.get('privacy', 'public')
                version = post.get('version', '1.0')
                downloads = post.get('downloads', 0)
                stars = post.get('stars', 0)
                forks = post.get('forks', 0)
                content = post.content
                
                # Generate a consistent ID based on filename
                constitution_id = f"file_{filename.replace('.md', '')}"
                
                # Create a MarketplaceItem
                constitution = MarketplaceItem(
                    id=constitution_id,
                    title=title,
                    description=description,
                    author=author,
                    created_at=created_at,
                    updated_at=updated_at,
                    tags=tags,
                    privacy=privacy,
                    version=version,
                    downloads=downloads,
                    stars=stars,
                    forks=forks,
                    content=content,
                    relativePath=relative_path_str,
                    status="approved"  # File constitutions are pre-approved
                )
                
                file_constitutions.append(constitution)
                
            except Exception as e:
                logging.error(f"Error processing file {md_path}: {e}")
                traceback.print_exc()
    
    except Exception as e:
        logging.error(f"Error accessing constitution directory: {e}")
        traceback.print_exc()
    
    return file_constitutions
