"""MCP server for Outline CLI integration."""

import os
from typing import Optional, List, Dict, Any
from mcp.server.fastmcp import FastMCP
from .config import Config
from .outline_client import OutlineClient

mcp = FastMCP("Outline CLI MCP Server")


def _get_client() -> OutlineClient:
    """Create and return an authenticated Outline client.

    Uses OUTLINE_SERVER_NAME environment variable if set by 'outlinecli mcp servername'.
    Otherwise uses the active server from configuration.

    Returns:
        OutlineClient: Authenticated client instance.

    Raises:
        Exception: If configuration is invalid or server not found.
    """
    config = Config()

    server_name = os.getenv("OUTLINE_SERVER_NAME")
    if server_name:
        config.load_config(server_name=server_name)
    else:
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


def _find_all_occurrences(text: str, search_string: str) -> List[int]:
    """Find all occurrences of a string in text.

    Args:
        text: The text to search in.
        search_string: The string to search for (case-insensitive).

    Returns:
        List of character positions where the string was found.
    """
    search_lower = search_string.lower()
    text_lower = text.lower()
    positions = []
    start = 0

    while True:
        pos = text_lower.find(search_lower, start)
        if pos == -1:
            break
        positions.append(pos)
        start = pos + 1

    return positions


def _find_occurrence(text: str, search_string: str, occurrence: int) -> int:
    """Find a specific occurrence of a string in text.

    Args:
        text: The text to search in.
        search_string: The string to search for (case-insensitive).
        occurrence: Which occurrence to find (1=first, 2=second, -1=all).
                   If positive and multiple matches exist, raises error with info.

    Returns:
        int: Position of the found occurrence.

    Raises:
        Exception: If no matches found or if occurrence is positive with multiple matches.
    """
    positions = _find_all_occurrences(text, search_string)

    if not positions:
        raise Exception(
            f"String '{search_string}' not found in document. "
            "Please check the search string."
        )

    if occurrence == -1:
        # For -1, return first position but signal to caller that all should be processed
        return positions[0]

    if len(positions) > 1:
        # Multiple matches - provide helpful context
        excerpts = []
        for i, pos in enumerate(positions[:5], 1):  # Show first 5
            start_ctx = max(0, pos - 30)
            end_ctx = min(len(text), pos + len(search_string) + 30)
            prefix = "..." if start_ctx > 0 else ""
            suffix = "..." if end_ctx < len(text) else ""
            excerpts.append(f"  #{i}: {prefix}{text[start_ctx:end_ctx]}{suffix}")

        if len(positions) > 5:
            excerpts.append(f"  ... and {len(positions) - 5} more")

        raise Exception(
            f"Found {len(positions)} occurrences of '{search_string}'. "
            f"Please specify which occurrence using the 'occurrence' parameter.\n"
            f"Found at:\n" + "\n".join(excerpts)
        )

    return positions[0]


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

    Returns the base URL of the currently active Outline server.
    Use this to construct document URLs: {domain}/doc/{id}

    Returns:
        The Outline domain URL (e.g., https://doc.example.com).
    """
    config = Config()
    server_name = os.getenv("OUTLINE_SERVER_NAME")
    config.load_config(server_name=server_name if server_name else None)
    return config.base_url


@mcp.tool()
def get_server_info() -> Dict[str, str]:
    """Get information about the currently active Outline server.

    Returns:
        Dict with server name and domain URL.

    Raises:
        Exception: If configuration is invalid.
    """
    config = Config()
    server_name = os.getenv("OUTLINE_SERVER_NAME")
    config.load_config(server_name=server_name if server_name else None)

    return {
        "name": config.active_server or "default",
        "domain": config.base_url,
    }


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
def search_in_document(
    identifier: str,
    keywords: List[str],
    context_chars: int = 500,
    max_matches: int = 50,
) -> List[Dict[str, Any]]:
    """Search for keywords in a document and return excerpts with context.

    Token-efficient alternative to reading full documents when looking for
    specific information. Returns only relevant excerpts with surrounding context.

    NOTE: If you need context_chars > 3000, consider using get_document() instead
    as it will be more efficient to retrieve the full document content.

    Args:
        identifier: Document ID or search query.
        keywords: List of keywords to search for (case-insensitive).
        context_chars: Number of characters before/after each match (default: 500, max: 3000).
        max_matches: Maximum number of matches to return (default: 50, max: 200).

    Returns:
        List of match excerpts, each containing:
        - keyword: The matched keyword
        - excerpt: Text with context around the match
        - position: Character position in the document

    Raises:
        Exception: If document not found or search returns multiple results.
    """
    if context_chars > 3000:
        context_chars = 3000
    elif context_chars < 1:
        context_chars = 500

    if max_matches > 200:
        max_matches = 200
    elif max_matches < 1:
        max_matches = 50

    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    text = doc.get("text", "")
    results = []

    for keyword in keywords:
        keyword_lower = keyword.lower()
        start = 0

        while len(results) < max_matches:
            pos = text.lower().find(keyword_lower, start)

            if pos == -1:
                break

            start_pos = max(0, pos - context_chars)
            end_pos = min(len(text), pos + len(keyword) + context_chars)

            excerpt = text[start_pos:end_pos]

            prefix = "..." if start_pos > 0 else ""
            suffix = "..." if end_pos < len(text) else ""

            results.append(
                {
                    "keyword": keyword,
                    "excerpt": f"{prefix}{excerpt}{suffix}",
                    "position": pos,
                }
            )

            start = pos + 1

        if len(results) >= max_matches:
            break

    return results[:max_matches]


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


@mcp.tool()
def insert_after(
    identifier: str,
    search_string: str,
    text_to_insert: str,
    occurrence: int = 1,
) -> str:
    """Insert text after a specific string in a document.

    Automatically adds a space between the search string and inserted text
    if the search string doesn't already end with whitespace.

    Args:
        identifier: Document ID or search query.
        search_string: The string to search for (case-insensitive).
        text_to_insert: The text to insert after the search string.
        occurrence: Which occurrence to modify (1=first, 2=second, etc.).
                   Default is 1. If multiple matches exist, you must specify.

    Returns:
        Confirmation message with details of the insertion.

    Raises:
        Exception: If document not found, search string not found, or ambiguous.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    text = doc.get("text", "")
    pos = _find_occurrence(text, search_string, occurrence)

    # Find the actual string in original case
    actual_end = pos + len(search_string)

    # Auto-add space if needed
    separator = " " if not text[actual_end : actual_end + 1].isspace() else ""

    new_text = text[:actual_end] + separator + text_to_insert + text[actual_end:]

    client.update_document(document_id, text=new_text)

    return (
        f"Inserted text after '{search_string}' in document '{doc.get('title', 'Untitled')}'. "
        f"Added {len(text_to_insert)} characters."
    )


@mcp.tool()
def insert_before(
    identifier: str,
    search_string: str,
    text_to_insert: str,
    occurrence: int = 1,
) -> str:
    """Insert text before a specific string in a document.

    Automatically adds a space between the inserted text and search string
    if the search string doesn't already start with whitespace.

    Args:
        identifier: Document ID or search query.
        search_string: The string to search for (case-insensitive).
        text_to_insert: The text to insert before the search string.
        occurrence: Which occurrence to modify (1=first, 2=second, etc.).
                   Default is 1. If multiple matches exist, you must specify.

    Returns:
        Confirmation message with details of the insertion.

    Raises:
        Exception: If document not found, search string not found, or ambiguous.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    text = doc.get("text", "")
    pos = _find_occurrence(text, search_string, occurrence)

    # Auto-add space if needed
    separator = (
        " "
        if not text[pos - 1 : pos].isspace() and not text_to_insert.endswith(" ")
        else ""
    )

    new_text = text[:pos] + text_to_insert + separator + text[pos:]

    client.update_document(document_id, text=new_text)

    return (
        f"Inserted text before '{search_string}' in document '{doc.get('title', 'Untitled')}'. "
        f"Added {len(text_to_insert)} characters."
    )


@mcp.tool()
def replace_text(
    identifier: str,
    search_string: str,
    replacement: str,
    occurrence: int = 1,
) -> str:
    """Replace a specific occurrence of a string in a document.

    Args:
        identifier: Document ID or search query.
        search_string: The string to replace (case-insensitive).
        replacement: The text to replace it with.
        occurrence: Which occurrence to replace (1=first, 2=second, etc., -1=all).
                   Default is 1. If multiple matches exist, you must specify.

    Returns:
        Confirmation message with details of the replacement.

    Raises:
        Exception: If document not found, search string not found, or ambiguous.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    text = doc.get("text", "")

    if occurrence == -1:
        # Replace all occurrences
        positions = _find_all_occurrences(text, search_string)
        if not positions:
            raise Exception(
                f"String '{search_string}' not found in document. "
                "Please check the search string."
            )

        # Replace all (in reverse order to maintain positions)
        new_text = text
        for pos in reversed(positions):
            new_text = (
                new_text[:pos] + replacement + new_text[pos + len(search_string) :]
            )

        client.update_document(document_id, text=new_text)

        return (
            f"Replaced all {len(positions)} occurrences of '{search_string}' "
            f"in document '{doc.get('title', 'Untitled')}'."
        )
    else:
        # Replace specific occurrence
        pos = _find_occurrence(text, search_string, occurrence)
        new_text = text[:pos] + replacement + text[pos + len(search_string) :]

        client.update_document(document_id, text=new_text)

        return (
            f"Replaced occurrence #{occurrence} of '{search_string}' "
            f"in document '{doc.get('title', 'Untitled')}'."
        )


@mcp.tool()
def delete_between(
    identifier: str,
    start_marker: str,
    end_marker: str,
    occurrence: int = 1,
) -> str:
    """Delete text between two markers in a document.

    Useful for removing sections between specific delimiters.
    The markers themselves are NOT removed.

    Args:
        identifier: Document ID or search query.
        start_marker: The starting marker string (case-insensitive).
        end_marker: The ending marker string (case-insensitive).
        occurrence: Which occurrence of start_marker to use (1=first, 2=second, etc.).
                   Default is 1. If multiple matches exist, you must specify.

    Returns:
        Confirmation message with details of the deletion.

    Raises:
        Exception: If document not found, markers not found, or ambiguous.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    text = doc.get("text", "")

    start_pos = _find_occurrence(text, start_marker, occurrence)
    start_pos += len(start_marker)

    # Find end_marker after start_pos
    end_search = text.lower().find(end_marker.lower(), start_pos)
    if end_search == -1:
        raise Exception(
            f"End marker '{end_marker}' not found after start marker '{start_marker}'. "
            "Please check the markers."
        )

    deleted_text = text[start_pos:end_search]
    new_text = text[:start_pos] + text[end_search:]

    client.update_document(document_id, text=new_text)

    return (
        f"Deleted {len(deleted_text)} characters between '{start_marker}' and '{end_marker}' "
        f"in document '{doc.get('title', 'Untitled')}'."
    )


@mcp.tool()
def append(
    identifier: str,
    text: str,
) -> str:
    """Append text to the end of a document.

    Adds two newlines before the appended text for separation if needed.

    Args:
        identifier: Document ID or search query.
        text: The text to append.

    Returns:
        Confirmation message with details of the append.

    Raises:
        Exception: If document not found.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    current_text = doc.get("text", "")

    # Add separator if document is not empty and doesn't end with newlines
    if current_text and not current_text.endswith("\n\n"):
        separator = "\n\n" if current_text and not current_text.endswith("\n") else "\n"
        new_text = current_text + separator + text
    else:
        new_text = current_text + text

    client.update_document(document_id, text=new_text)

    return (
        f"Appended {len(text)} characters to document '{doc.get('title', 'Untitled')}'."
    )


@mcp.tool()
def prepend(
    identifier: str,
    text: str,
) -> str:
    """Prepend text to the beginning of a document.

    Adds two newlines after the prepended text for separation if needed.

    Args:
        identifier: Document ID or search query.
        text: The text to prepend.

    Returns:
        Confirmation message with details of the prepend.

    Raises:
        Exception: If document not found.
    """
    client = _get_client()
    document_id = _resolve_document_id(identifier)
    doc = client.get_document(document_id)

    current_text = doc.get("text", "")

    # Add separator if document is not empty
    if current_text:
        separator = "\n\n"
        new_text = text + separator + current_text
    else:
        new_text = text + current_text

    client.update_document(document_id, text=new_text)

    return f"Prepended {len(text)} characters to document '{doc.get('title', 'Untitled')}'."


def main():
    """Entry point for running the MCP server."""
    mcp.run()


if __name__ == "__main__":
    main()
