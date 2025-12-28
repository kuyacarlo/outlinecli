"""MCP server for Outline CLI integration."""

from typing import Optional, List, Dict, Any
from mcp.server.fastmcp import FastMCP
from .config import Config
from .outline_client import OutlineClient

mcp = FastMCP("Outline CLI MCP Server")


def _get_client() -> OutlineClient:
    """Create and return an authenticated Outline client.

    Returns:
        OutlineClient: Authenticated client instance.

    Raises:
        Exception: If configuration is invalid.
    """
    config = Config()
    config.load_config()

    if not config.is_configured():
        raise Exception(
            "Outline client is not configured. Please run 'outlinecli setup' first."
        )

    return OutlineClient(config)


def _resolve_document_id(identifier: str) -> str:
    """Resolve document identifier to ID.

    Args:
        identifier: Document ID or search query.

    Returns:
        str: Resolved document ID.

    Raises:
        Exception: If document cannot be found or multiple matches exist.
    """
    client = _get_client()

    try:
        client.get_document(identifier)
        return identifier
    except Exception:
        pass

    search_results = client.search_documents(identifier, limit=5)

    if not search_results:
        raise Exception(f"No documents found matching '{identifier}'")

    if len(search_results) == 1:
        return search_results[0]["id"]

    titles = [doc.get("title", "Untitled") for doc in search_results]
    raise Exception(
        f"Multiple documents match '{identifier}': {', '.join(titles)}. "
        "Please be more specific or use the document ID directly."
    )


def _extract_meta(doc: Dict) -> Dict[str, str]:
    """Extract minimal metadata from document.

    Args:
        doc: Document dictionary.

    Returns:
        Dict with id, title, and updatedAt.
    """
    return {
        "id": doc.get("id"),
        "title": doc.get("title", "Untitled"),
        "updatedAt": str(doc.get("updatedAt", "")),
    }


def _search_by_keywords(
    client: OutlineClient, keywords: List[str], mode: str, limit: int
) -> List[Dict]:
    """Search documents by keywords in titles.

    Args:
        client: OutlineClient instance.
        keywords: List of keywords to search for.
        mode: "or" (any keyword matches) or "and" (all keywords must match).
        limit: Maximum results to return.

    Returns:
        List of documents with minimal metadata.
    """
    all_docs = client.get_documents_list(limit=100)
    results = []

    for doc in all_docs:
        title = doc.get("title", "").lower()
        keywords_lower = [k.lower() for k in keywords]

        if mode == "and":
            if all(kw in title for kw in keywords_lower):
                results.append(_extract_meta(doc))
        else:
            if any(kw in title for kw in keywords_lower):
                results.append(_extract_meta(doc))

    return results[:limit]


@mcp.tool()
def list_documents(limit: int = 25) -> List[Dict[str, Any]]:
    """List recent documents from Outline.

    WARNING: Returns full document data including text (high token usage).
    Consider using list_titles_only() for token efficiency.

    Args:
        limit: Maximum number of documents to return (default: 25, max: 100).

    Returns:
        List of documents with id, title, updatedAt, and collection info.

    Raises:
        Exception: If API request fails.
    """
    client = _get_client()

    if limit > 100:
        limit = 100
    elif limit < 1:
        limit = 25

    return client.get_documents_list(limit=limit)


@mcp.tool()
def list_collections() -> List[Dict[str, Any]]:
    """List all collections in Outline.

    Returns:
        List of collections with id, name, description, and documentCount.

    Raises:
        Exception: If API request fails.
    """
    client = _get_client()
    return client.get_collections_list()


@mcp.tool()
def search_documents(query: str, limit: int = 25) -> List[Dict[str, Any]]:
    """Search for documents by query string.

    WARNING: Returns full documents with text (high token usage).
    Consider using search_titles() or flex_search() for token efficiency.

    Args:
        query: Search query string.
        limit: Maximum number of results to return (default: 25, max: 100).

    Returns:
        List of matching documents with relevance ranking and context.

    Raises:
        Exception: If API request fails.
    """
    client = _get_client()

    if limit > 100:
        limit = 100
    elif limit < 1:
        limit = 25

    return client.search_documents(query, limit)


@mcp.tool()
def get_document(identifier: str) -> Dict[str, Any]:
    """Get a document by ID or search query.

    WARNING: Returns complete document including full text (high token usage).
    Consider using get_document_meta() + get_document_content() for selective access.

    If identifier is a document ID, retrieves that document directly.
    If identifier is a search query, searches and returns the best match.
    For search queries, returns the single best result or raises error if ambiguous.

    Args:
        identifier: Document ID (e.g., 'abcd1234') or search query string.

    Returns:
        Complete document data including id, title, text, and metadata.

    Raises:
        Exception: If document not found or search returns multiple results.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    return client.get_document(document_id)


@mcp.tool()
def create_document(
    title: str, content: str, collection_id: Optional[str] = None
) -> Dict[str, Any]:
    """Create a new document in Outline.

    WARNING: Returns full document data (high token usage).
    Consider using get_document_meta after creation for metadata only.

    Args:
        title: Document title.
        content: Document content in Markdown format.
        collection_id: Optional collection ID to add document to.

    Returns:
        Created document data with id, title, and URL.

    Raises:
        Exception: If creation fails or collection is invalid.
    """
    client = _get_client()
    return client.create_document(title, content, collection_id, publish=True)


@mcp.tool()
def create_subdocument(
    title: str,
    content: str,
    parent_document_id: str,
    collection_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Create a new subdocument under a parent document.

    WARNING: Returns full document data (high token usage).
    Consider using get_document_meta after creation for metadata only.

    Args:
        title: Subdocument title.
        content: Subdocument content in Markdown format.
        parent_document_id: Parent document ID or search query.
        collection_id: Optional collection ID (defaults to parent's collection).

    Returns:
        Created subdocument data with id, title, and URL.

    Raises:
        Exception: If creation fails or parent document is invalid.
    """
    client = _get_client()
    resolved_parent_id = _resolve_document_id(parent_document_id)
    return client.create_subdocument(
        title, content, resolved_parent_id, collection_id, publish=True
    )


@mcp.tool()
def update_document(
    identifier: str,
    title: Optional[str] = None,
    content: Optional[str] = None,
) -> Dict[str, Any]:
    """Update an existing document.

    WARNING: Returns full document data (high token usage).
    Consider using get_document_meta after update for metadata only.

    Args:
        identifier: Document ID or search query to identify the document.
        title: New title (optional, set to None to keep current).
        content: New content in Markdown format (optional, set to None to keep current).

    Returns:
        Updated document data.

    Raises:
        Exception: If document not found or update fails.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    return client.update_document(document_id, title=title, text=content)


@mcp.tool()
def get_collection(collection_id: str) -> Dict[str, Any]:
    """Get details of a specific collection.

    Args:
        collection_id: The ID of the collection.

    Returns:
        Collection data with id, name, description, and document count.

    Raises:
        Exception: If collection not found.
    """
    client = _get_client()
    return client.get_collection(collection_id)


@mcp.tool()
def get_domain() -> str:
    """Get the configured Outline domain URL.

    Returns the base URL of the configured Outline instance.
    Use this to construct document URLs: {domain}/doc/{id}

    Returns:
        The Outline domain URL (e.g., https://doc.example.com).
    """
    config = Config()
    config.load_config()
    return config.base_url


@mcp.tool()
def list_titles_only(limit: int = 50) -> List[Dict[str, str]]:
    """List documents with id, title, and updatedAt only.

    Use this for minimal token usage when you just need to browse documents.
    For full document data, use list_documents (higher token cost).

    Args:
        limit: Maximum number of documents to return (default: 50, max: 100).

    Returns:
        List of documents with id, title, and updatedAt only.

    Raises:
        Exception: If API request fails.
    """
    client = _get_client()

    if limit > 100:
        limit = 100
    elif limit < 1:
        limit = 50

    docs = client.get_documents_list(limit=limit)
    return [_extract_meta(doc) for doc in docs]


@mcp.tool()
def list_collections_light() -> List[Dict[str, Any]]:
    """List collections with id, name, and documentCount only.

    Use this for minimal token usage when listing collections.

    Returns:
        List of collections with id, name, and documentCount only.

    Raises:
        Exception: If API request fails.
    """
    client = _get_client()
    collections = client.get_collections_list()
    return [
        {
            "id": c.get("id"),
            "name": c.get("name"),
            "documentCount": c.get("documentCount", 0),
        }
        for c in collections
    ]


@mcp.tool()
def search_titles(query: str, limit: int = 25) -> List[Dict[str, str]]:
    """Search in document titles only, returns [{id, title, updatedAt}].

    Use this for token-efficient title searching.
    For full-text search, use search_documents (higher token cost).

    Args:
        query: Search query string (searches in titles only).
        limit: Maximum number of results to return (default: 25, max: 100).

    Returns:
        List of matching documents with id, title, and updatedAt only.

    Raises:
        Exception: If API request fails.
    """
    client = _get_client()

    if limit > 100:
        limit = 100
    elif limit < 1:
        limit = 25

    all_docs = client.get_documents_list(limit=100)
    query_lower = query.lower()

    results = [
        _extract_meta(doc)
        for doc in all_docs
        if query_lower in doc.get("title", "").lower()
    ]

    return results[:limit]


@mcp.tool()
def get_document_meta(identifier: str) -> Dict[str, str]:
    """Get document metadata without content text.

    Use this to get document information without loading the full content.
    Use get_document_content() to retrieve the text separately.

    Args:
        identifier: Document ID or search query.

    Returns:
        Document metadata: {id, title, createdAt, updatedAt, collectionId}.

    Raises:
        Exception: If document not found or search returns multiple results.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    return {
        "id": doc.get("id"),
        "title": doc.get("title", "Untitled"),
        "createdAt": str(doc.get("createdAt", "")),
        "updatedAt": str(doc.get("updatedAt", "")),
        "collectionId": doc.get("collectionId", ""),
    }


@mcp.tool()
def flex_search(
    keywords: List[str], mode: str = "or", limit: int = 25
) -> List[Dict[str, str]]:
    """Search documents by keywords in titles.

    Args:
        keywords: List of keywords to search for.
        mode: "or" (any keyword matches) or "and" (all keywords must match).
        limit: Maximum number of results to return (default: 25, max: 100).

    Returns:
        List of matching documents with id, title, and updatedAt.

    Raises:
        Exception: If API request fails or mode is invalid.
    """
    if mode not in ("or", "and"):
        raise Exception(f"Invalid mode '{mode}'. Use 'or' or 'and'.")

    if limit > 100:
        limit = 100
    elif limit < 1:
        limit = 25

    client = _get_client()
    return _search_by_keywords(client, keywords, mode, limit)


@mcp.tool()
def get_document_preview(identifier: str, chars: int = 500) -> Dict[str, str]:
    """Get first N characters of document content.

    Use this to peek at document content without loading full text.

    Args:
        identifier: Document ID or search query.
        chars: Number of characters to return (default: 500, max: 5000).

    Returns:
        Dict with id, title, and preview (first N characters of content).

    Raises:
        Exception: If document not found or search returns multiple results.
    """
    if chars > 5000:
        chars = 5000
    elif chars < 1:
        chars = 500

    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    text = doc.get("text", "")
    preview = text[:chars] + ("..." if len(text) > chars else "")

    return {
        "id": doc.get("id"),
        "title": doc.get("title", "Untitled"),
        "preview": preview,
    }


@mcp.tool()
def get_document_content(identifier: str) -> str:
    """Get document content text only (no metadata).

    Use with get_document_meta() for structured access to avoid unnecessary tokens.

    Args:
        identifier: Document ID or search query.

    Returns:
        Document content text in Markdown format.

    Raises:
        Exception: If document not found or search returns multiple results.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    return doc.get("text", "")


@mcp.tool()
def delete_document(identifier: str) -> str:
    """Delete a document by ID or search query.

    WARNING: This action is irreversible and will permanently delete the document.

    Args:
        identifier: Document ID or search query to identify the document.

    Returns:
        Confirmation message with deleted document title.

    Raises:
        Exception: If document not found or deletion fails.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)

    doc = client.get_document(document_id)
    title = doc.get("title", "Untitled")

    client.delete_document(document_id)

    return f"Document '{title}' has been deleted."


def main():
    """Entry point for running the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
