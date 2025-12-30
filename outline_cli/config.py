"""Configuration management for Outline client."""

import json
import os
import shutil
from pathlib import Path
from typing import Any, Dict, List, Optional
from dotenv import load_dotenv


class Config:
    """Configuration class for Outline API client with multi-server support."""

    def __init__(self):
        """Initialize configuration with default values."""
        self.base_url = os.getenv("OUTLINE_BASE_URL", "https://app.getoutline.com")
        self.api_key = os.getenv("OUTLINE_API_KEY", "")
        self.config_dir = Path.home() / ".outline"
        self.config_file = self.config_dir / "config"
        self.servers_file = self.config_dir / "servers.json"
        self.servers: Dict[str, Dict[str, str]] = {}
        self.active_server: Optional[str] = None

    def load_config(self, server_name: Optional[str] = None) -> None:
        """Load configuration from file and environment.

        Args:
            server_name: Optional server name to load. If None, loads active server.
        """
        load_dotenv()
        self.config_dir.mkdir(exist_ok=True)

        self._load_servers_file()

        if server_name:
            self._load_specific_server(server_name)
        else:
            self._load_active_server()

        self._apply_env_overrides()

    def _load_servers_file(self) -> None:
        """Load servers from JSON file or migrate old config format."""
        if self.servers_file.exists():
            self._load_json_config()
        elif self.config_file.exists():
            self._migrate_old_config()

    def _load_json_config(self) -> None:
        """Load configuration from JSON file."""
        try:
            with open(self.servers_file, "r") as f:
                data = json.load(f)
                self.servers = data.get("servers", {})
                self.active_server = data.get("active")
        except (json.JSONDecodeError, IOError):
            self.servers = {}
            self.active_server = None

    def _migrate_old_config(self) -> None:
        """Migrate old config format to new JSON format."""
        old_url = None
        old_api_key = None

        if self.config_file.exists():
            with open(self.config_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line:
                        key, value = line.split("=", 1)
                        if key.strip() == "OUTLINE_BASE_URL":
                            old_url = value.strip()
                        elif key.strip() == "OUTLINE_API_KEY":
                            old_api_key = value.strip()

            if old_url or old_api_key:
                self.servers = {
                    "default": {
                        "url": old_url or "https://app.getoutline.com",
                        "api_key": old_api_key or "",
                    }
                }
                self.active_server = "default"
                self.save_servers(self.servers, self.active_server)

                backup_file = self.config_file.with_suffix(".config.bak")
                shutil.copy(self.config_file, backup_file)
                self.config_file.unlink()

    def _load_specific_server(self, server_name: str) -> None:
        """Load a specific server configuration.

        Args:
            server_name: Name of the server to load.
        """
        server = self.servers.get(server_name)
        if server:
            self.base_url = server.get("url", "https://app.getoutline.com")
            self.api_key = server.get("api_key", "")
            self.active_server = server_name

    def _load_active_server(self) -> None:
        """Load the active server configuration."""
        if self.active_server and self.active_server in self.servers:
            server = self.servers[self.active_server]
            self.base_url = server.get("url", "https://app.getoutline.com")
            self.api_key = server.get("api_key", "")
        elif self.servers:
            first_server = next(iter(self.servers))
            self.active_server = first_server
            server = self.servers[first_server]
            self.base_url = server.get("url", "https://app.getoutline.com")
            self.api_key = server.get("api_key", "")

    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides for active server."""
        self.base_url = os.getenv("OUTLINE_BASE_URL", self.base_url)
        self.api_key = os.getenv("OUTLINE_API_KEY", self.api_key)

    def load_servers(self) -> Dict[str, Any]:
        """Load all server configurations from JSON file.

        Returns:
            Dictionary with 'servers' and 'active' keys.
        """
        self._load_servers_file()
        return {"servers": self.servers, "active": self.active_server}

    def save_servers(self, servers: Dict[str, Dict[str, str]], active: str) -> None:
        """Save all server configurations to JSON file.

        Args:
            servers: Dictionary of server configurations.
            active: Name of the active server.
        """
        self.servers = servers
        self.active_server = active

        data = {"servers": servers, "active": active}

        with open(self.servers_file, "w") as f:
            json.dump(data, f, indent=2)

        self.servers_file.chmod(0o600)

    def get_server(self, name: str) -> Optional[Dict[str, str]]:
        """Get a specific server configuration by name.

        Args:
            name: Server name.

        Returns:
            Server configuration dict or None if not found.
        """
        return self.servers.get(name)

    def add_server(
        self, name: str, url: str, api_key: str, set_active: bool = False
    ) -> None:
        """Add or update a server configuration.

        Args:
            name: Server name.
            url: Outline server URL.
            api_key: API key for the server.
            set_active: Whether to set this server as active.
        """
        self.servers[name] = {"url": url, "api_key": api_key}

        if set_active or not self.active_server:
            self.active_server = name

        self.save_servers(self.servers, self.active_server)

    def remove_server(self, name: str) -> bool:
        """Remove a server configuration.

        Args:
            name: Server name to remove.

        Returns:
            True if server was removed, False if it was the active server or not found.
        """
        if name == self.active_server:
            return False

        if name in self.servers:
            del self.servers[name]
            self.save_servers(self.servers, self.active_server)
            return True

        return False

    def list_servers(self) -> List[Dict[str, Any]]:
        """List all configured servers with active indicator.

        Returns:
            List of server dicts with 'name', 'url', and 'is_active' keys.
        """
        result = []
        for name, config in self.servers.items():
            result.append(
                {
                    "name": name,
                    "url": config.get("url", ""),
                    "is_active": name == self.active_server,
                }
            )
        return result

    def set_active_server(self, name: str) -> bool:
        """Set the active server by name.

        Args:
            name: Server name to set as active.

        Returns:
            True if server was set as active, False if not found.
        """
        if name in self.servers:
            self.active_server = name
            self.save_servers(self.servers, self.active_server)
            self.load_config()
            return True
        return False

    def is_configured(self) -> bool:
        """Check if the client is properly configured.

        Returns:
            True if API key and base URL are configured.
        """
        return bool(self.api_key and self.base_url)

    def save_config(
        self, base_url: Optional[str] = None, api_key: Optional[str] = None
    ) -> None:
        """Save configuration for the active server.

        Args:
            base_url: Optional new base URL.
            api_key: Optional new API key.
        """
        if base_url:
            self.base_url = base_url
        if api_key:
            self.api_key = api_key

        if self.active_server and self.active_server in self.servers:
            self.servers[self.active_server]["url"] = self.base_url
            self.servers[self.active_server]["api_key"] = self.api_key
            self.save_servers(self.servers, self.active_server)
