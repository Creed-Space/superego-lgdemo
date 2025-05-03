from mcp.server.fastmcp import FastMCP
from constitution_utils import (
    get_available_constitutions,
    get_constitution_content,
    get_combined_constitution_content,
    get_marketplace_item,
)

# Create an MCP server
app = FastMCP("Constitution Server")

@app.resource("constitutions://list")
def list_constitutions() -> str:
    """List all available constitutions"""
    constitutions = get_available_constitutions()
    return "\n".join([f"- {k}: {v}" for k, v in constitutions.items()])

@app.resource("constitutions://{constitution_id}")
def get_constitution(constitution_id: str) -> str:
    """Get a specific constitution by ID"""
    content = get_constitution_content(constitution_id)
    if content is None:
        raise ValueError(f"Constitution {constitution_id} not found")
    return content

@app.resource("constitutions://combine/{constitution_ids}")
def combine_constitutions(constitution_ids: str) -> str:
    """Combine multiple constitutions (IDs separated by '+')"""
    ids = constitution_ids.split('+')
    content, loaded_ids = get_combined_constitution_content(ids)
    if not loaded_ids:
        raise ValueError("No valid constitutions found")
    return f"Combined constitutions ({', '.join(loaded_ids)}):\n\n{content}"

@app.resource("marketplace://{item_id}")
def get_marketplace_constitution(item_id: str) -> str:
    """Get a constitution from the marketplace by ID"""
    item = get_marketplace_item(item_id)
    if not item or not item.content:
        raise ValueError(f"Marketplace constitution {item_id} not found")
    return f"# {item.title}\n\n{item.content}"

@app.resource("marketplace://list")
def list_marketplace_constitutions() -> str:
    """List public constitutions from the marketplace"""
    from constitution_utils import get_marketplace_items
    
    result = get_marketplace_items(page=1, per_page=50, sort_by="created_at", sort_order="desc")
    if not result.items:
        return "No public constitutions found in the marketplace"
    
    return "\n".join([f"- {item.id}: {item.title} (by {item.author})" for item in result.items])

if __name__ == "__main__":
    app.run() 