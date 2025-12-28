"""Outline API client implementation."""

import requests
from typing import Dict, List, Optional, Any
from .config import Config


class OutlineClient:
    """Client for interacting with the Outline API."""

    def __init__(self, config: Config):
        """Initialize the Outline client."""
        self.config = config
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.config.api_key}",
                "Content-Type": "application/json",
            }
        )

    def _make_request(
        self, method: str, params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Make a request to the Outline API."""
        url = f"{self.config.base_url}/api/{method}"

        try:
            response = self.session.post(url, json=params or {})
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            raise Exception(f"API request failed: {e}")

    def get_documents_list(self, limit: int = 25, offset: int = 0) -> List[Dict]:
        """Get list of documents."""
        params = {"limit": limit, "offset": offset}
        result = self._make_request("documents.list", params)
        return result.get("data", [])

    def get_document(self, document_id: str) -> Dict[str, Any]:
        """Get a specific document by ID."""
        params = {"id": document_id}
        response = self._make_request("documents.info", params)

        if "data" in response:
            return response["data"]
        return response

    def create_document(
        self,
        title: str,
        text: str,
        collection_id: Optional[str] = None,
        publish: bool = True,
    ) -> Dict[str, Any]:
        """Create a new document."""
        params = {"title": title, "text": text, "publish": publish}
        if collection_id:
            params["collectionId"] = collection_id

        response = self._make_request("documents.create", params)

        if "data" in response:
            return response["data"]
        return response

    def create_subdocument(
        self,
        title: str,
        text: str,
        parent_document_id: str,
        collection_id: Optional[str] = None,
        publish: bool = True,
    ) -> Dict[str, Any]:
        """Create a new subdocument under a parent document."""
        params = {
            "title": title,
            "text": text,
            "parentDocumentId": parent_document_id,
            "publish": publish,
        }
        if collection_id:
            params["collectionId"] = collection_id

        response = self._make_request("documents.create", params)

        if "data" in response:
            return response["data"]
        return response

    def update_document(
        self, document_id: str, title: Optional[str] = None, text: Optional[str] = None
    ) -> Dict[str, Any]:
        """Update an existing document."""
        params = {"id": document_id}
        if title:
            params["title"] = title
        if text:
            params["text"] = text
        response = self._make_request("documents.update", params)

        if "data" in response:
            return response["data"]
        return response

    def delete_document(self, document_id: str) -> Dict[str, Any]:
        """Delete a document."""
        params = {"id": document_id}
        response = self._make_request("documents.delete", params)

        if "data" in response:
            return response["data"]
        return response

    def search_documents(self, query: str, limit: int = 25) -> List[Dict]:
        """Search for documents."""
        params = {"query": query, "limit": limit}
        result = self._make_request("documents.search", params)

        search_results = result.get("data", [])

        documents = []
        for search_result in search_results:
            if "document" in search_result:
                doc = search_result["document"]
                doc["search_ranking"] = search_result.get("ranking", 0)
                doc["search_context"] = search_result.get("context", "")
                documents.append(doc)
            elif isinstance(search_result, dict):
                documents.append(search_result)

        return documents

    def get_collections_list(self) -> List[Dict]:
        """Get list of collections."""
        result = self._make_request("collections.list")
        return result.get("data", [])

    def get_collection(self, collection_id: str) -> Dict[str, Any]:
        """Get a specific collection by ID."""
        params = {"id": collection_id}
        return self._make_request("collections.info", params)

    def create_collection(self, name: str, description: str = "") -> Dict[str, Any]:
        """Create a new collection."""
        params = {"name": name, "description": description}
        return self._make_request("collections.create", params)

    def get_document_revisions(self, document_id: str) -> List[Dict]:
        """Get revision history for a document."""
        params = {"id": document_id}
        result = self._make_request("documents.revisions", params)
        return result.get("data", [])

    def create_quick_note(
        self, title: str, content: str, collection_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Create a quick note/document."""
        return self.create_document(title, content, collection_id)
