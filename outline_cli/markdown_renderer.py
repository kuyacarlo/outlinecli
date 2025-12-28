"""Enhanced markdown renderer for Outline content."""

import re
from typing import Optional, List
from rich.markdown import Markdown
from rich.console import Console


class MarkdownRenderer:
    """Enhanced markdown renderer with Outline-specific features."""

    def __init__(self, console: Optional[Console] = None):
        """Initialize the markdown renderer."""
        self.console = console or Console()

    def render_outline_content(self, content: str) -> Markdown:
        """Render Outline-specific markdown content."""
        if not content:
            content = "*No content*"

        processed_content = self._preprocess_outline_content(content)

        return Markdown(processed_content)

    def _preprocess_outline_content(self, content: str) -> str:
        """Preprocess Outline-specific content formatting."""

        content = re.sub(r"```(\w+)?\n", r"```\n", content)

        content = re.sub(r"`([^`]+)`", r"`\1`", content)

        content = re.sub(r"\*\*([^*]+)\*\*", r"**\1**", content)
        content = re.sub(r"\*([^*]+)\*", r"*\1*", content)

        content = re.sub(r"^(#{1,6})\s*(.+)$", r"\1 \2", content, flags=re.MULTILINE)

        content = re.sub(r"^[\-\*]\s+(.+)$", r"- \1", content, flags=re.MULTILINE)
        content = re.sub(r"^\d+\.\s+(.+)$", r"1. \1", content, flags=re.MULTILINE)

        content = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r"[\1](\2)", content)

        content = re.sub(r"^>\s+(.+)$", r"> \1", content, flags=re.MULTILINE)

        return content

    def format_document_preview(
        self, title: str, content: str, max_length: int = 200
    ) -> str:
        """Format a document preview with title and content snippet."""
        if not content:
            return f"**{title}**\n\n*No content*"

        plain_content = re.sub(r"[#*`\[\]()_-]", "", content)
        plain_content = re.sub(r"\s+", " ", plain_content).strip()

        if len(plain_content) > max_length:
            plain_content = plain_content[:max_length] + "..."

        return f"**{title}**\n\n{plain_content}"

    def extract_tags_from_content(self, content: str) -> List[str]:
        """Extract tags from Outline content."""
        tags = []

        hashtag_pattern = r"#(\w+)"
        tags.extend(re.findall(hashtag_pattern, content))

        mention_pattern = r"@(\w+)"
        tags.extend(re.findall(mention_pattern, content))

        return list(set(tags))  # Remove duplicates
