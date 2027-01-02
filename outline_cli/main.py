"""Main Outline client application."""

import json
import os
import subprocess
import tempfile
from datetime import datetime
from typing import Any, Dict, Optional

import click

from .config import Config
from .outline_client import OutlineClient
from .ui import OutlineUI
from .markdown_renderer import MarkdownRenderer


def _print_json(value: Any) -> None:
    click.echo(json.dumps(value, ensure_ascii=False))


class OutlineApp:
    """Main Outline application."""

    def __init__(self):
        """Initialize the Outline application with configuration and UI components."""
        self.config = Config()
        self.config.load_config()
        self.ui = OutlineUI()
        self.renderer = MarkdownRenderer(self.ui.console)

    def check_configuration(self, json_output: bool = False) -> bool:
        """Verify the application has valid API credentials and configuration.

        Returns:
            bool: True if configuration is valid, False otherwise.
        """
        if not self.config.is_configured():
            if json_output:
                raise click.ClickException(
                    "Outline client is not configured. Set OUTLINE_API_KEY and "
                    "optionally OUTLINE_BASE_URL."
                )
            self.ui.show_error("Outline client is not configured!")
            self.ui.console.print(
                "\n[dim]Please run 'outline setup' to configure your client.[/dim]"
            )
            return False
        return True

    def _handle_command_error(
        self, message: str, error: Exception, json_output: bool
    ) -> None:
        if json_output:
            if isinstance(error, click.ClickException):
                raise error
            raise click.ClickException(message) from error
        self.ui.show_error(message)

    def setup_configuration(self) -> bool:
        """Configure Outline API credentials interactively via TUI.

        Returns:
            bool: True if configuration was successful, False otherwise.
        """
        self.config.load_servers()

        if not self.config.servers:
            return self._setup_first_server()

        return self._setup_tui()

    def _setup_first_server(self) -> bool:
        """Set up the first server configuration.

        Returns:
            bool: True if configuration was successful, False otherwise.
        """
        self.ui.show_welcome()
        self.ui.console.print("\n[bold]Let's configure your Outline client.[/bold]\n")

        default_url = self.config.base_url
        base_url = self.ui.prompt_for_text(
            f"Outline server URL [{default_url}]", default=default_url
        )

        api_key = self.ui.prompt_for_text("API key (from Outline settings)")

        if not api_key:
            self.ui.show_error("API key is required!")
            return False

        self.config.add_server("default", base_url, api_key, set_active=True)
        self.config.load_config()

        if self.config.is_configured():
            self.ui.show_success("Configuration saved successfully!")
            self.ui.show_config_status(True, base_url, "default")
            return True
        else:
            self.ui.show_error("Failed to save configuration!")
            return False

    def _setup_tui(self) -> bool:
        """Run the TUI for server management.

        Returns:
            bool: True if configuration was modified, False otherwise.
        """
        while True:
            self.ui.console.print(
                "\n[bold bright_blue]Server Management[/bold bright_blue]"
            )
            self.ui.console.print("1. ➕ Add a new server")
            self.ui.console.print("2. ✏️  Edit existing server")
            self.ui.console.print("3. 🗑️  Delete a server")
            self.ui.console.print("4. ⭐ Set active server")
            self.ui.console.print("5. 📋 List all servers")
            self.ui.console.print("6. ❌ Exit")

            choice = self.ui.prompt_for_text("Enter your choice (1-6)")

            if choice == "1":
                self._tui_add_server()
            elif choice == "2":
                self._tui_edit_server()
            elif choice == "3":
                self._tui_delete_server()
            elif choice == "4":
                self._tui_set_active()
            elif choice == "5":
                self._tui_list_servers()
            elif choice == "6":
                return True
            else:
                self.ui.show_warning(
                    "Invalid choice. Please enter a number between 1-6."
                )

    def _tui_add_server(self) -> None:
        """Add a new server via TUI."""
        self.ui.console.print("\n[bold]➕ Add a new server[/bold]")

        name = self.ui.prompt_for_server_name()
        if not name:
            self.ui.show_error("Server name is required!")
            return

        if name in self.config.servers:
            if not self.ui.confirm_replace_server(name):
                return

        url = self.ui.prompt_for_text("Outline server URL")
        api_key = self.ui.prompt_for_text("API key (from Outline settings)")

        if not api_key:
            self.ui.show_error("API key is required!")
            return

        set_active = self.ui.confirm_set_active(name)
        self.config.add_server(name, url, api_key, set_active)
        self.ui.show_success(f"Server '{name}' added successfully!")

    def _tui_edit_server(self) -> None:
        """Edit an existing server via TUI."""
        servers = self.config.list_servers()
        if not servers:
            self.ui.show_warning("No servers configured.")
            return

        self.ui.console.print("\n[bold]✏️ Edit server[/bold]")
        selected = self.ui.select_server_from_list(servers, "Select server to edit")
        if not selected:
            return

        name = selected.get("name")
        server = self.config.get_server(name)
        if not server:
            return

        self.ui.console.print(f"\nEditing server: [cyan]{name}[/cyan]")
        self.ui.console.print(f"Current URL: [dim]{server.get('url', '')}[/dim]")

        url = self.ui.prompt_for_text(
            "New URL (leave empty to keep current)", default=""
        )
        if url:
            server["url"] = url

        api_key = self.ui.prompt_for_text(
            "New API key (leave empty to keep current)", default=""
        )
        if api_key:
            server["api_key"] = api_key

        new_name = self.ui.prompt_for_text(
            f"New name (leave empty to keep '{name}')", default=""
        )
        if new_name and new_name != name:
            if new_name in self.config.servers and new_name != name:
                if not self.ui.confirm_replace_server(new_name):
                    return
            del self.config.servers[name]
            name = new_name

        self.config.servers[name] = server
        self.config.save_servers(self.config.servers, self.config.active_server)
        self.ui.show_success(f"Server '{name}' updated successfully!")

    def _tui_delete_server(self) -> None:
        """Delete a server via TUI."""
        servers = self.config.list_servers()
        if not servers:
            self.ui.show_warning("No servers configured.")
            return

        self.ui.console.print("\n[bold]🗑️ Delete server[/bold]")
        selected = self.ui.select_server_from_list(servers, "Select server to delete")
        if not selected:
            return

        name = selected.get("name")

        if name == self.config.active_server:
            self.ui.show_error("Cannot delete the active server!")
            return

        if self.ui.confirm_action(f"Delete server '{name}'?"):
            if self.config.remove_server(name):
                self.ui.show_success(f"Server '{name}' deleted successfully!")
            else:
                self.ui.show_error(f"Failed to delete server '{name}'")

    def _tui_set_active(self) -> None:
        """Set the active server via TUI."""
        servers = self.config.list_servers()
        if not servers:
            self.ui.show_warning("No servers configured.")
            return

        self.ui.console.print("\n[bold]⭐ Set active server[/bold]")
        selected = self.ui.select_server_from_list(
            servers, "Select server to set as active"
        )
        if not selected:
            return

        name = selected.get("name")
        if name == self.config.active_server:
            self.ui.show_warning(f"Server '{name}' is already active!")
            return

        if self.config.set_active_server(name):
            self.ui.show_success(f"Server '{name}' is now active!")
        else:
            self.ui.show_error(f"Failed to set '{name}' as active!")

    def _tui_list_servers(self) -> None:
        """List all servers via TUI."""
        servers = self.config.list_servers()
        if not servers:
            self.ui.show_warning("No servers configured.")
            return

        self.ui.console.print("\n[bold]📋 Configured servers[/bold]")
        self.ui.show_servers_table(servers, self.config.active_server or "")

    def list_servers(self) -> None:
        """Display all configured servers."""
        self.config.load_servers()
        servers = self.config.list_servers()

        if not servers:
            self.ui.console.print(
                "[dim]No servers configured. Run 'outline setup' to add one.[/dim]"
            )
            return

        self.ui.show_servers_table(servers, self.config.active_server or "")

    def switch_server(self, server_name: str) -> bool:
        """Switch to a different server.

        Args:
            server_name: Name of the server to switch to.

        Returns:
            bool: True if switch was successful, False otherwise.
        """
        self.config.load_servers()

        if server_name not in self.config.servers:
            self.ui.show_error(f"Server '{server_name}' not found!")
            return False

        if self.config.set_active_server(server_name):
            server = self.config.get_server(server_name)
            self.ui.show_success(f"Switched to server '{server_name}'")
            self.ui.show_config_status(True, server.get("url", ""), server_name)
            return True

        self.ui.show_error(f"Failed to switch to server '{server_name}'")
        return False

    def get_active_server_name(self) -> Optional[str]:
        """Get the name of the currently active server.

        Returns:
            Active server name or None.
        """
        self.config.load_servers()
        return self.config.active_server

    def list_documents(self, limit: int = 25, json_output: bool = False):
        """Retrieve and display a list of documents from Outline.

        Args:
            limit: Maximum number of documents to retrieve (default: 25).
        """
        if not self.check_configuration(json_output):
            return

        try:
            client = OutlineClient(self.config)

            if json_output:
                documents = client.get_documents_list(limit=limit)
                _print_json(documents)
            else:
                with self.ui.show_loading("Loading documents...") as progress:
                    task = progress.add_task("Fetching documents...", total=None)
                    documents = client.get_documents_list(limit=limit)
                    progress.update(task, completed=True)
                self.ui.show_documents_table(documents)

        except Exception as e:
            self._handle_command_error(
                f"Failed to load documents: {e}", e, json_output
            )

    def list_collections(self, json_output: bool = False):
        """List collections."""
        if not self.check_configuration(json_output):
            return

        try:
            client = OutlineClient(self.config)

            if json_output:
                collections = client.get_collections_list()
                _print_json(collections)
            else:
                with self.ui.show_loading("Loading collections...") as progress:
                    task = progress.add_task("Fetching collections...", total=None)
                    collections = client.get_collections_list()
                    progress.update(task, completed=True)
                self.ui.show_collections_table(collections)

        except Exception as e:
            self._handle_command_error(
                f"Failed to load collections: {e}", e, json_output
            )

    def show_document(self, document_id: str):
        """Show a specific document."""
        if not self.check_configuration():
            return

        try:
            client = OutlineClient(self.config)

            with self.ui.show_loading("Loading document...") as progress:
                task = progress.add_task("Fetching document...", total=None)
                document = client.get_document(document_id)
                progress.update(task, completed=True)

            self.ui.show_document_content(document)

        except Exception as e:
            self.ui.show_error(f"Failed to load document: {e}")

    def search_documents(
        self, query: str, limit: int = 25, json_output: bool = False
    ):
        """Search for documents."""
        if not self.check_configuration(json_output):
            return

        try:
            client = OutlineClient(self.config)

            if json_output:
                results = client.search_documents(query, limit)
                _print_json(results)
            else:
                with self.ui.show_loading("Searching...") as progress:
                    task = progress.add_task(f"Searching for '{query}'...", total=None)
                    results = client.search_documents(query, limit)
                    progress.update(task, completed=True)
                self.ui.show_search_results(query, results)

        except Exception as e:
            self._handle_command_error(f"Search failed: {e}", e, json_output)

    def quick_search_and_view(self, title_query: str):
        """Quick search by title and view document."""
        if not self.check_configuration():
            return

        try:
            client = OutlineClient(self.config)

            with self.ui.show_loading("Fetching documents...") as progress:
                task = progress.add_task("Loading documents...", total=None)
                all_documents = client.get_documents_list(
                    limit=100
                )  # Get more documents
                progress.update(task, completed=True)

            matching_docs = self.ui.search_by_title(all_documents, title_query)

            if not matching_docs:
                self.ui.show_warning(
                    f"No documents found with title containing '{title_query}'"
                )
                return

            self.ui.console.print(
                f"\n[bold]📝 Found {len(matching_docs)} document(s) matching '{title_query}':[/bold]"
            )
            for i, doc in enumerate(matching_docs, 1):
                title = doc.get("title", "Untitled") or "Untitled"
                self.ui.console.print(f"  {i}. [cyan]{title}[/cyan]")

            selected_doc = self.ui.select_document_from_list(
                matching_docs, "Select document to view (or 'q' to quit)"
            )

            if selected_doc:
                self.ui.console.print("\n" + "=" * 50)
                self.show_document_content(selected_doc["id"])
                self.ui.console.print("=" * 50)

        except Exception as e:
            self.ui.show_error(f"Quick search failed: {e}")

    def show_document_content(self, document_id: str):
        """Show a specific document."""
        if not self.check_configuration():
            return

        try:
            client = OutlineClient(self.config)

            with self.ui.show_loading("Loading document...") as progress:
                task = progress.add_task("Fetching document...", total=None)
                document = client.get_document(document_id)
                progress.update(task, completed=True)

            self.ui.show_document_content(document)

        except Exception as e:
            self.ui.show_error(f"Failed to load document: {e}")

    def search_and_show(
        self, query: str, limit: int = 10, json_output: bool = False
    ):
        """Search for documents and show with selection if multiple results."""
        if not self.check_configuration(json_output):
            return

        try:
            client = OutlineClient(self.config)

            if json_output:
                try:
                    document = client.get_document(query)
                except Exception:
                    results = client.search_documents(query, limit)
                    if not results:
                        raise click.ClickException(
                            f"No documents found for '{query}'."
                        )
                    if len(results) > 1:
                        raise click.ClickException(
                            "Query matched multiple documents; use a document ID."
                        )
                    document = client.get_document(results[0]["id"])
                _print_json(document)
                return

            try:
                document = client.get_document(query)
                self.ui.console.print(
                    f"\n[bold]📄 Found document by ID: {document.get('title', 'Untitled')}[/bold]"
                )
                self.show_document_content(query)
                return
            except Exception:
                pass

            with self.ui.show_loading("Searching documents...") as progress:
                task = progress.add_task(f"Searching for '{query}'...", total=None)
                search_results = client.search_documents(query, limit)
                progress.update(task, completed=True)

            if not search_results:
                self.ui.show_warning(f"No documents found for '{query}'")
                return

            if len(search_results) > 1:
                self.ui.console.print(
                    f"\n[bold]🔍 Found {len(search_results)} documents matching '{query}':[/bold]"
                )
                selected_doc = self.ui.select_document_from_list(
                    search_results, "Select document to view (or 'q' to quit)"
                )

                if selected_doc:
                    self.ui.console.print("\n" + "=" * 50)
                    self.show_document_content(selected_doc["id"])
                    self.ui.console.print("=" * 50)
            else:
                doc = search_results[0]
                self.ui.console.print(
                    f"\n[bold]📄 Found: {doc.get('title', 'Untitled')}[/bold]"
                )
                self.show_document_content(doc["id"])

        except Exception as e:
            self._handle_command_error(f"Search failed: {e}", e, json_output)

    def edit_document(self, query: str, limit: int = 10):
        """Edit a document by ID or search query with selection."""
        if not self.check_configuration():
            return

        try:
            client = OutlineClient(self.config)
            document_id = None
            document = None

            try:
                document = client.get_document(query)
                document_id = query
                self.ui.console.print(
                    f"[green]✓ Found document by ID: {document.get('title', 'Untitled')}[/green]"
                )
            except Exception:
                pass

            if not document:
                with self.ui.show_loading("Searching documents...") as progress:
                    task = progress.add_task(f"Searching for '{query}'...", total=None)
                    search_results = client.search_documents(query, limit)
                    progress.update(task, completed=True)

                if not search_results:
                    self.ui.show_warning(f"No documents found for '{query}'")
                    return

                if len(search_results) > 1:
                    self.ui.console.print(
                        f"\n[bold]📝 Found {len(search_results)} documents matching '{query}':[/bold]"
                    )
                    selected_doc = self.ui.select_document_from_list(
                        search_results, "Select document to edit (or 'q' to quit)"
                    )

                    if not selected_doc:
                        return

                    document_id = selected_doc["id"]
                    document = selected_doc
                else:
                    doc = search_results[0]
                    document_id = doc["id"]
                    document = doc
                    self.ui.console.print(
                        f"[green]✓ Found: {doc.get('title', 'Untitled')}[/green]"
                    )

            self._edit_document_with_vim(client, document_id, document)

        except Exception as e:
            self.ui.show_error(f"Edit failed: {e}")

    def _edit_document_with_vim(
        self, client: OutlineClient, document_id: str, document: Dict
    ):
        """Edit document content using vim."""
        try:
            with tempfile.NamedTemporaryFile(
                mode="w+", suffix=".md", delete=False
            ) as temp_file:
                temp_filename = temp_file.name

                content = document.get("text", "")
                temp_file.write(content)
                temp_file.flush()

            editor = os.environ.get("EDITOR", "vim")
            self.ui.console.print(
                f"\n[dim]Opening {editor} to edit: {document.get('title', 'Untitled')}[/dim]"
            )
            self.ui.console.print(
                "[dim]Save and exit the editor to sync changes to Outline[/dim]\n"
            )

            try:
                subprocess.run([editor, temp_filename], check=True)
            except subprocess.CalledProcessError as e:
                self.ui.show_error(f"Editor failed: {e}")
                return
            except FileNotFoundError:
                self.ui.show_error(
                    f"Editor '{editor}' not found. Please set EDITOR environment variable or install vim."
                )
                return

            with open(temp_filename, "r") as temp_file:
                updated_content = temp_file.read()

            if updated_content != document.get("text", ""):
                with self.ui.show_loading("Syncing to Outline...") as progress:
                    task = progress.add_task("Updating document...", total=None)
                    client.update_document(document_id, text=updated_content)
                    progress.update(task, completed=True)

                self.ui.show_success(
                    f"Document '{document.get('title', 'Untitled')}' updated successfully!"
                )
            else:
                self.ui.console.print("[dim]No changes made to document.[/dim]")

        except Exception as e:
            self.ui.show_error(f"Failed to edit document: {e}")
        finally:
            if "temp_filename" in locals():
                try:
                    os.unlink(temp_filename)
                except Exception:
                    pass

    def create_note_with_vim(self):
        """Create a new note using vim with category selection."""
        if not self.check_configuration():
            return

        try:
            client = OutlineClient(self.config)

            default_title = f"Note - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            title = self.ui.prompt_for_text(
                f"Note title [{default_title}]", default=default_title
            )

            if not title.strip():
                self.ui.show_warning("Title is required!")
                return

            collections = []
            try:
                with self.ui.show_loading("Loading collections...") as progress:
                    task = progress.add_task("Fetching collections...", total=None)
                    collections = client.get_collections_list()
                    progress.update(task, completed=True)
            except Exception as e:
                self.ui.show_warning(f"Could not load collections: {e}")

            collection_id = None
            if collections:
                self.ui.console.print("\n[bold]📚 Select a collection:[/bold]")

                for i, collection in enumerate(collections, 1):
                    name = collection.get("name", "Unnamed")
                    self.ui.console.print(f"  {i}. [cyan]{name}[/cyan]")

                while True:
                    try:
                        choice = self.ui.prompt_for_text(
                            f"Enter choice (1-{len(collections)})"
                        )
                        if choice.lower() in ["q", "quit", "exit"]:
                            return

                        choice_num = int(choice)
                        if 1 <= choice_num <= len(collections):
                            collection_id = collections[choice_num - 1]["id"]
                            break
                        else:
                            self.ui.show_warning(
                                f"Please enter a number between 1 and {len(collections)}"
                            )
                    except ValueError:
                        self.ui.show_warning("Please enter a valid number")
                    except KeyboardInterrupt:
                        return
            else:
                self.ui.show_warning(
                    "No collections available. Please create a collection in Outline first."
                )
                return

            self._create_note_with_vim(client, title, collection_id)

        except Exception as e:
            self.ui.show_error(f"Failed to create note: {e}")

    def _create_note_with_vim(
        self, client: OutlineClient, title: str, collection_id: Optional[str]
    ):
        """Create a new note using vim."""
        try:
            with tempfile.NamedTemporaryFile(
                mode="w+", suffix=".md", delete=False
            ) as temp_file:
                temp_filename = temp_file.name

                initial_content = f"# {title}\n\n"
                temp_file.write(initial_content)
                temp_file.flush()

            editor = os.environ.get("EDITOR", "vim")
            self.ui.console.print(
                f"\n[dim]Opening {editor} to create note: {title}[/dim]"
            )
            self.ui.console.print(
                "[dim]Write your note content, then save and exit to create the document[/dim]\n"
            )

            try:
                subprocess.run([editor, temp_filename], check=True)
            except subprocess.CalledProcessError as e:
                self.ui.show_error(f"Editor failed: {e}")
                return
            except FileNotFoundError:
                self.ui.show_error(
                    f"Editor '{editor}' not found. Please set EDITOR environment variable or install vim."
                )
                return

            with open(temp_filename, "r") as temp_file:
                content = temp_file.read()

            if content.strip() and content != f"# {title}\n\n":
                with self.ui.show_loading(
                    "Creating and publishing note in Outline..."
                ) as progress:
                    task = progress.add_task("Creating document...", total=None)
                    result = client.create_document(
                        title, content, collection_id, publish=True
                    )
                    progress.update(task, completed=True)

                self.ui.show_success(
                    f"Note '{title}' created and published successfully!"
                )
                if result.get("id"):
                    self.ui.console.print(f"[dim]Document ID: {result['id']}[/dim]")
            else:
                self.ui.show_warning("Empty content - note not created.")

        except Exception as e:
            self.ui.show_error(f"Failed to create note: {e}")
        finally:
            if "temp_filename" in locals():
                try:
                    os.unlink(temp_filename)
                except Exception:
                    pass

    def delete_document(
        self,
        query: str,
        limit: int = 10,
        force: bool = False,
        json_output: bool = False,
    ):
        """Delete a document by ID or search query with selection."""
        if json_output and not force:
            raise click.ClickException(
                "JSON mode requires --force to delete without confirmation."
            )
        if not self.check_configuration(json_output):
            return

        try:
            client = OutlineClient(self.config)
            if json_output:
                document = client.get_document(query)
                document_id = document["id"]
                client.delete_document(document_id)
                _print_json(
                    {
                        "deleted": True,
                        "id": document_id,
                        "title": document.get("title", "Untitled"),
                    }
                )
                return

            document_id = None
            document = None

            try:
                document = client.get_document(query)
                document_id = query
                self.ui.console.print(
                    f"[red]⚠️  Found document by ID: {document.get('title', 'Untitled')}[/red]"
                )
            except Exception:
                pass

            if not document:
                with self.ui.show_loading("Searching documents...") as progress:
                    task = progress.add_task(f"Searching for '{query}'...", total=None)
                    search_results = client.search_documents(query, limit)
                    progress.update(task, completed=True)

                if not search_results:
                    self.ui.show_warning(f"No documents found for '{query}'")
                    return

                if len(search_results) > 1:
                    self.ui.console.print(
                        f"\n[bold red]🗑️ Found {len(search_results)} documents matching '{query}':[/bold]"
                    )
                    selected_doc = self.ui.select_document_from_list(
                        search_results, "Select document to delete (or 'q' to quit)"
                    )

                    if not selected_doc:
                        self.ui.console.print("[dim]Deletion cancelled.[/dim]")
                        return

                    document_id = selected_doc["id"]
                    document = selected_doc
                else:
                    doc = search_results[0]
                    document_id = doc["id"]
                    document = doc
                    self.ui.console.print(
                        f"[red]⚠️  Found: {doc.get('title', 'Untitled')}[/red]"
                    )

            self.ui.console.print("\n[bold red]📄 Document to delete:[/bold]")
            self.ui.console.print(
                f"   Title: [cyan]{document.get('title', 'Untitled')}[/cyan]"
            )
            self.ui.console.print(f"   ID: [dim]{document_id}[/dim]")

            content = document.get("text", "")
            if content:
                preview = content[:100].replace("\n", " ")
                if len(content) > 100:
                    preview += "..."
                self.ui.console.print(f"   Preview: [dim]{preview}[/dim]")
            else:
                self.ui.console.print("   Preview: [dim]No content[/dim]")

            if not force:
                self.ui.console.print(
                    "\n[bold red]⚠️  WARNING: This will permanently delete the document![/bold]"
                )
                self.ui.console.print("[red]This action cannot be undone![/red]")

                confirmed = self.ui.confirm_action(
                    f"Are you sure you want to delete '{document.get('title', 'Untitled')}'?"
                )
                if not confirmed:
                    self.ui.console.print("[dim]Deletion cancelled.[/dim]")
                    return

                title_confirm = self.ui.prompt_for_text(
                    f"Type the document title to confirm deletion: '{document.get('title', 'Untitled')}'"
                )
                if title_confirm != document.get("title", ""):
                    self.ui.show_error(
                        "Title confirmation mismatch. Deletion cancelled."
                    )
                    return

            self.ui.console.print("\n[bold red]🗑️  Deleting document...[/bold]")
            with self.ui.show_loading("Deleting from Outline...") as progress:
                task = progress.add_task("Deleting document...", total=None)
                client.delete_document(document_id)
                progress.update(task, completed=True)

            self.ui.show_success(
                f"Document '{document.get('title', 'Untitled')}' deleted successfully!"
            )

        except Exception as e:
            self._handle_command_error(f"Delete failed: {e}", e, json_output)

    def create_quick_note(
        self,
        title: Optional[str] = None,
        content: Optional[str] = None,
        collection_id: Optional[str] = None,
        json_output: bool = False,
    ):
        """Create a quick note."""
        if json_output and (
            title is None
            or not title.strip()
            or content is None
            or not content.strip()
        ):
            raise click.ClickException(
                "JSON mode requires non-empty --title and --content."
            )
        if not self.check_configuration(json_output):
            return

        if not title:
            default_title = f"Quick Note - {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            title = self.ui.prompt_for_text(
                f"Note title [{default_title}]", default=default_title
            )

        if not content:
            content = self.ui.prompt_for_multiline_text("Enter your note content:")

        if not content.strip():
            self.ui.show_warning("Empty content - note not created.")
            return

        try:
            client = OutlineClient(self.config)

            if json_output:
                result = client.create_quick_note(title, content, collection_id)
                _print_json(result)
            else:
                with self.ui.show_loading(
                    "Creating and publishing note..."
                ) as progress:
                    task = progress.add_task("Creating document...", total=None)
                    result = client.create_quick_note(title, content, collection_id)
                    progress.update(task, completed=True)

                self.ui.show_success(
                    f"Note '{title}' created and published successfully!"
                )
                doc_id = result.get("data", {}).get("id", "")
                if doc_id:
                    self.ui.console.print(f"[dim]Document ID: {doc_id}[/dim]")

        except Exception as e:
            self._handle_command_error(
                f"Failed to create note: {e}", e, json_output
            )

    def interactive_mode(self):
        """Run in interactive mode."""
        self.ui.show_welcome()

        if not self.check_configuration():
            if self.ui.confirm_action("Would you like to configure Outline now?"):
                if not self.setup_configuration():
                    return
            else:
                return

        while True:
            self.ui.console.print(
                "\n[bold bright_blue]What would you like to do?[/bold bright_blue]"
            )
            self.ui.console.print("1. 📄 List documents")
            self.ui.console.print("2. 📚 List collections")
            self.ui.console.print("3. 🔍 Search documents")
            self.ui.console.print("4. ➕ Create quick note")
            self.ui.console.print("5. 📖 View document")
            self.ui.console.print("6. ⚡ Quick search & view")
            self.ui.console.print("7. ⚙️ Show configuration")
            self.ui.console.print("8. ❌ Exit")

            choice = self.ui.prompt_for_text("Enter your choice (1-8)")

            try:
                if choice == "1":
                    limit = self.ui.prompt_for_text(
                        "Number of documents to show [25]", "25"
                    )
                    self.list_documents(int(limit) if limit.isdigit() else 25)
                elif choice == "2":
                    self.list_collections()
                elif choice == "3":
                    query = self.ui.prompt_for_text("Search query")
                    if query:
                        self.search_documents(query)
                elif choice == "4":
                    self.create_quick_note()
                elif choice == "5":
                    query = self.ui.prompt_for_text(
                        "Search by title (or enter document ID)"
                    )
                    if query:
                        if len(query) < 20 and " " not in query and query.isalnum():
                            self.show_document_content(query)
                        else:
                            self.quick_search_and_view(query)
                elif choice == "6":
                    query = self.ui.prompt_for_text("Search by title")
                    if query:
                        self.quick_search_and_view(query)
                elif choice == "7":
                    self.ui.show_config_status(
                        self.config.is_configured(),
                        self.config.base_url,
                        self.config.active_server,
                    )
                elif choice == "8":
                    self.ui.show_success("Goodbye!")
                    break
                else:
                    self.ui.show_warning(
                        "Invalid choice. Please enter a number between 1-8."
                    )
            except KeyboardInterrupt:
                self.ui.show_success("\nGoodbye!")
                break
            except Exception as e:
                self.ui.show_error(f"An error occurred: {e}")


@click.group()
def cli():
    """Outline Client - A beautiful terminal client for Outline."""
    pass


@cli.command()
def setup():
    """Manage Outline server configurations via interactive TUI."""
    app = OutlineApp()
    app.setup_configuration()


@cli.command()
@click.argument("server_name", required=False)
def switch(server_name):
    """Switch between configured Outline servers.

    If SERVER_NAME is provided, switch to that server.
    If not provided, list all servers with current active highlighted.
    """
    app = OutlineApp()
    if server_name:
        app.switch_server(server_name)
    else:
        app.list_servers()


@cli.command()
def interactive():
    """Run in interactive mode."""
    app = OutlineApp()
    app.interactive_mode()


@cli.command()
@click.option("--limit", default=25, help="Number of documents to show")
@click.option("--json", "json_output", is_flag=True, help="Output JSON to stdout")
def list(limit, json_output):
    """List documents."""
    app = OutlineApp()
    app.list_documents(limit, json_output)


@cli.command()
@click.option("--json", "json_output", is_flag=True, help="Output JSON to stdout")
def collections(json_output):
    """List collections."""
    app = OutlineApp()
    app.list_collections(json_output)


@cli.command()
@click.argument("query")
@click.option("--limit", default=25, help="Number of results to show")
@click.option("--json", "json_output", is_flag=True, help="Output JSON to stdout")
def search(query, limit, json_output):
    """Search for documents."""
    app = OutlineApp()
    app.search_documents(query, limit, json_output)


@cli.command()
@click.argument("query")
@click.option("--limit", default=10, help="Number of search results to show")
@click.option("--json", "json_output", is_flag=True, help="Output JSON to stdout")
def show(query, limit, json_output):
    """Show a document by ID or search query with selection."""
    app = OutlineApp()
    app.search_and_show(query, limit, json_output)


@cli.command()
@click.option("--title", help="Note title")
@click.option("--content", help="Note content")
@click.option("--collection", help="Collection ID")
@click.option("--json", "json_output", is_flag=True, help="Output JSON to stdout")
def note(title, content, collection, json_output):
    """Create a quick note."""
    app = OutlineApp()
    app.create_quick_note(title, content, collection, json_output)


@cli.command()
@click.argument("title_query")
def quick(title_query):
    """Quick search by title and view document."""
    app = OutlineApp()
    app.quick_search_and_view(title_query)


@cli.command()
@click.argument("query")
@click.option("--limit", default=10, help="Number of search results to show")
def edit(query, limit):
    """Edit a document by ID or search query with selection."""
    app = OutlineApp()
    app.edit_document(query, limit)


@cli.command()
def vimnote():
    """Create a new note using vim with category selection."""
    app = OutlineApp()
    app.create_note_with_vim()


@cli.command()
@click.argument("query")
@click.option("--limit", default=10, help="Number of search results to show")
@click.option("--force", is_flag=True, help="Skip confirmation prompts")
@click.option("--json", "json_output", is_flag=True, help="Output JSON to stdout")
def delete(query, limit, force, json_output):
    """Delete a document by ID or search query."""
    app = OutlineApp()
    app.delete_document(query, limit, force, json_output)


if __name__ == "__main__":
    cli()
