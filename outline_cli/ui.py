"""Rich-based UI components for the Outline client."""

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich.tree import Tree
from rich.prompt import Prompt, Confirm
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.markdown import Markdown
from typing import List, Dict, Optional
from datetime import datetime


class OutlineUI:
    """Beautiful UI for the Outline client using Rich."""

    def __init__(self):
        """Initialize the UI with a Rich console."""
        self.console = Console()
        self.primary_color = "bright_blue"
        self.secondary_color = "green"
        self.warning_color = "yellow"
        self.error_color = "red"

    def show_welcome(self):
        """Display welcome message."""
        welcome_text = """
[bold bright_blue]🚀 Outline Client[/bold bright_blue]

A beautiful terminal client for managing your Outline documents
        """
        panel = Panel(
            welcome_text.strip(), border_style=self.primary_color, padding=(1, 2)
        )
        self.console.print(panel)

    def show_error(self, message: str):
        """Display an error message."""
        self.console.print(
            f"[{self.error_color}]✗ Error: {message}[/{self.error_color}]"
        )

    def show_success(self, message: str):
        """Display a success message."""
        self.console.print(
            f"[{self.secondary_color}]✓ {message}[/{self.secondary_color}]"
        )

    def show_warning(self, message: str):
        """Display a warning message."""
        self.console.print(f"[{self.warning_color}]⚠ {message}[/{self.warning_color}]")

    def show_documents_table(self, documents: List[Dict]):
        """Display documents in a beautiful table."""
        if not documents:
            self.console.print("[dim]No documents found.[/dim]")
            return

        table = Table(
            title="📄 Documents", show_header=True, header_style="bold bright_blue"
        )
        table.add_column("#", style="dim", width=3)
        table.add_column("Title", style="cyan", no_wrap=True)
        table.add_column("Updated", style="dim", width=12)
        table.add_column("Collection", style="green", width=15)
        table.add_column("ID", style="dim", width=10)

        for i, doc in enumerate(documents, 1):
            title = doc.get("title", "Untitled")
            if not title or title.strip() == "":
                title = "Untitled"

            if len(title) > 45:
                title = title[:45] + "..."

            updated = doc.get("updatedAt", "")
            if updated:
                try:
                    dt = datetime.fromisoformat(updated.replace("Z", "+00:00"))
                    updated = dt.strftime("%Y-%m-%d")
                except Exception:
                    pass
            else:
                updated = "Unknown"

            collection_name = "Personal"
            if doc.get("collection"):
                collection_name = doc["collection"].get("name", "Personal")
            elif doc.get("collectionId"):
                collection_name = f"ID: {doc['collectionId'][:8]}"

            collection_name = collection_name[:15]

            doc_id = doc.get("id", "")
            if not doc_id:
                doc_id = "N/A"
            elif len(doc_id) > 8:
                doc_id = doc_id[:8] + "..."

            table.add_row(str(i), title, updated, collection_name, doc_id)

        self.console.print(table)

    def show_collections_table(self, collections: List[Dict]):
        """Display collections in a beautiful table."""
        if not collections:
            self.console.print("[dim]No collections found.[/dim]")
            return

        table = Table(
            title="📚 Collections", show_header=True, header_style="bold bright_blue"
        )
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("Description", style="dim")
        table.add_column("Documents", style="green", justify="right")
        table.add_column("ID", style="dim", width=8)

        for collection in collections:
            name = collection.get("name", "Unnamed")
            description = collection.get("description", "")[:30]
            doc_count = str(collection.get("documentCount", 0))
            collection_id = (
                collection.get("id", "")[:8] + "..."
                if len(collection.get("id", "")) > 8
                else collection.get("id", "")
            )

            table.add_row(name, description, doc_count, collection_id)

        self.console.print(table)

    def show_document_content(self, document: Dict):
        """Display document content with markdown formatting."""
        title = document.get("title", "Untitled")
        content = document.get("text", "")

        title_text = Text(f"📄 {title}", style="bold bright_blue")

        if content:
            try:
                markdown = Markdown(content)
                panel = Panel(
                    markdown,
                    title=title_text,
                    border_style=self.primary_color,
                    padding=(1, 2),
                )
                self.console.print(panel)
            except Exception:
                content_text = Text(content, style="white")
                panel = Panel(
                    content_text,
                    title=title_text,
                    border_style=self.primary_color,
                    padding=(1, 2),
                )
                self.console.print(panel)
        else:
            self.console.print(
                Panel(
                    Text("No content", style="dim"),
                    title=title_text,
                    border_style=self.primary_color,
                )
            )

    def show_search_results(self, query: str, results: List[Dict]):
        """Display search results."""
        if not results:
            self.console.print(f"[dim]No results found for '{query}'.[/dim]")
            return

        self.console.print(
            f"\n[bold]🔍 Search results for '{query}' ({len(results)} found):[/bold]\n"
        )

        table = Table(
            title="📄 Search Results", show_header=True, header_style="bold bright_blue"
        )
        table.add_column("#", style="dim", width=3)
        table.add_column("Title", style="cyan", no_wrap=True)
        table.add_column("Match", style="green", width=8)
        table.add_column("Context", style="dim", width=30)
        table.add_column("Updated", style="dim", width=12)
        table.add_column("ID", style="dim", width=8)

        for i, doc in enumerate(results, 1):
            title = doc.get("title", "Untitled")
            if not title or title.strip() == "":
                title = "Untitled"

            if len(title) > 35:
                title = title[:35] + "..."

            ranking = doc.get("search_ranking", 0)
            if ranking > 0.8:
                match_score = "●●●●●"
            elif ranking > 0.6:
                match_score = "●●●●○"
            elif ranking > 0.4:
                match_score = "●●●○○"
            elif ranking > 0.2:
                match_score = "●●○○○"
            else:
                match_score = "●○○○○"

            context = doc.get("search_context", "")
            if context:
                import re

                context = re.sub(r"<[^>]+>", "", context)
                if len(context) > 28:
                    context = context[:28] + "..."
            else:
                context = "No preview"

            updated = doc.get("updatedAt", "")
            if updated:
                try:
                    dt = datetime.fromisoformat(updated.replace("Z", "+00:00"))
                    updated = dt.strftime("%Y-%m-%d")
                except Exception:
                    pass
            else:
                updated = "Unknown"

            doc_id = doc.get("id", "")
            if not doc_id:
                doc_id = "N/A"
            elif len(doc_id) > 8:
                doc_id = doc_id[:8] + "..."

            table.add_row(str(i), title, match_score, context, updated, doc_id)

        self.console.print(table)

        self.console.print(
            "\n[dim]💡 Tip: Use 'python main.py quick \"<title>\"' for quick title search and view[/dim]"
        )
        self.console.print(
            "[dim]💡 Match quality: ●●●●● (Excellent) ●●●●○ (Good) ●●●○○ (Fair) ●●○○○ (Poor) ●○○○○ (Very Poor)[/dim]"
        )

    def prompt_for_text(self, prompt: str, default: str = "") -> str:
        """Prompt user for text input."""
        return Prompt.ask(prompt, default=default)

    def prompt_for_multiline_text(self, prompt: str) -> str:
        """Prompt user for multiline text input."""
        self.console.print(f"[bold]{prompt}[/bold]")
        self.console.print("[dim](Enter an empty line to finish)[/dim]")

        lines = []
        while True:
            line = input()
            if line == "":
                break
            lines.append(line)

        return "\n".join(lines)

    def confirm_action(self, prompt: str) -> bool:
        """Ask for user confirmation."""
        return Confirm.ask(prompt)

    def show_loading(self, message: str = "Loading..."):
        """Show a loading spinner."""
        return Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=self.console,
        )

    def show_tree_structure(self, items: List[Dict], item_type: str = "documents"):
        """Display items in a tree structure."""
        tree = Tree(f"📁 {item_type.title()}")

        for item in items:
            name = item.get("title") or item.get("name", "Unnamed")
            item_id = (
                item.get("id", "")[:8] + "..."
                if len(item.get("id", "")) > 8
                else item.get("id", "")
            )
            tree.add(f"📄 {name} [dim]({item_id})[/dim]")

        self.console.print(tree)

    def select_document_from_list(
        self, documents: List[Dict], prompt: str = "Select a document"
    ) -> Optional[Dict]:
        """Allow user to select a document from a numbered list."""
        if not documents:
            self.console.print("[dim]No documents available to select.[/dim]")
            return None

        if len(documents) == 1:
            return documents[0]

        self.console.print(f"\n[bold]{prompt}:[/bold]")
        for i, doc in enumerate(documents, 1):
            title = doc.get("title", "Untitled") or "Untitled"
            if len(title) > 60:
                title = title[:60] + "..."
            self.console.print(f"  {i}. [cyan]{title}[/cyan]")

        while True:
            try:
                choice = self.prompt_for_text(f"Enter choice (1-{len(documents)})")
                if choice.lower() in ["q", "quit", "exit"]:
                    return None

                choice_num = int(choice)
                if 1 <= choice_num <= len(documents):
                    return documents[choice_num - 1]
                else:
                    self.show_warning(
                        f"Please enter a number between 1 and {len(documents)}"
                    )
            except ValueError:
                self.show_warning("Please enter a valid number")
            except KeyboardInterrupt:
                return None

    def search_by_title(self, documents: List[Dict], title_query: str) -> List[Dict]:
        """Search documents by title with fuzzy matching."""
        results = []
        query_lower = title_query.lower()

        for doc in documents:
            title = doc.get("title", "").lower()
            if query_lower in title:
                results.append(doc)

        return results

    def show_config_status(
        self, configured: bool, base_url: str, server_name: Optional[str] = None
    ):
        """Show configuration status.

        Args:
            configured: Whether the client is configured.
            base_url: The base URL of the Outline server.
            server_name: Optional name of the active server.
        """
        if configured:
            status = "[green]✓ Configured[/green]"
            url_text = f"URL: [cyan]{base_url}[/cyan]"
            if server_name:
                server_text = f"Server: [cyan]{server_name}[/cyan]"
            else:
                server_text = ""
        else:
            status = "[red]✗ Not configured[/red]"
            url_text = "[dim]No URL configured[/dim]"
            server_text = ""

        content = f"{status}\n{url_text}"
        if server_text:
            content += f"\n{server_text}"

        config_panel = Panel(
            content,
            title="⚙️ Configuration",
            border_style=self.primary_color if configured else self.error_color,
        )
        self.console.print(config_panel)

    def show_servers_table(self, servers: List[Dict], active_name: str) -> None:
        """Display configured servers in a table with active indicator.

        Args:
            servers: List of server dicts with 'name', 'url', and 'is_active' keys.
            active_name: Name of the active server.
        """
        if not servers:
            self.console.print("[dim]No servers configured.[/dim]")
            return

        table = Table(
            title="🖥️ Configured Servers",
            show_header=True,
            header_style="bold bright_blue",
        )
        table.add_column("Name", style="cyan", no_wrap=True)
        table.add_column("URL", style="dim")
        table.add_column("Status", style="green", justify="center")

        for server in servers:
            name = server.get("name", "Unknown")
            url = server.get("url", "")
            is_active = server.get("is_active", False)

            if len(url) > 40:
                url = url[:40] + "..."

            if is_active:
                status = "[green]● Active[/green]"
            else:
                status = "[dim]○ Inactive[/dim]"

            table.add_row(name, url, status)

        self.console.print(table)

    def prompt_for_server_name(self, default: str = "default") -> str:
        """Prompt user for server name.

        Args:
            default: Default server name.

        Returns:
            The server name entered by the user.
        """
        return Prompt.ask(
            "Server name",
            default=default,
        )

    def confirm_replace_server(self, name: str) -> bool:
        """Ask user confirmation to replace existing server.

        Args:
            name: Name of the server to replace.

        Returns:
            True if user confirms replacement, False otherwise.
        """
        return Confirm.ask(
            f"Server '[cyan]{name}[/cyan]' already exists. Replace it?",
            default=False,
        )

    def confirm_set_active(self, name: str) -> bool:
        """Ask if server should be set as active.

        Args:
            name: Name of the server.

        Returns:
            True if user wants to set as active, False otherwise.
        """
        return Confirm.ask(
            f"Set '[cyan]{name}[/cyan]' as active server?",
            default=True,
        )

    def select_server_from_list(
        self, servers: List[Dict], prompt: str = "Select a server"
    ) -> Optional[Dict]:
        """Allow user to select a server from a numbered list.

        Args:
            servers: List of server dicts with 'name' and 'url' keys.
            prompt: Prompt text to display.

        Returns:
            Selected server dict or None.
        """
        if not servers:
            self.console.print("[dim]No servers available to select.[/dim]")
            return None

        if len(servers) == 1:
            return servers[0]

        self.console.print(f"\n[bold]{prompt}:[/bold]")
        for i, server in enumerate(servers, 1):
            name = server.get("name", "Unknown")
            url = server.get("url", "")
            if len(url) > 50:
                url = url[:50] + "..."
            self.console.print(f"  {i}. [cyan]{name}[/cyan] [dim]({url})[/dim]")

        while True:
            try:
                choice = self.prompt_for_text(f"Enter choice (1-{len(servers)})")
                if choice.lower() in ["q", "quit", "exit"]:
                    return None

                choice_num = int(choice)
                if 1 <= choice_num <= len(servers):
                    return servers[choice_num - 1]
                else:
                    self.show_warning(
                        f"Please enter a number between 1 and {len(servers)}"
                    )
            except ValueError:
                self.show_warning("Please enter a valid number")
            except KeyboardInterrupt:
                return None
