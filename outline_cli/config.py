"""Configuration management for Outline client."""

import os
from pathlib import Path
from typing import Optional
from dotenv import load_dotenv


class Config:
    """Configuration class for Outline API client."""

    def __init__(self):
        """Initialize configuration with default values."""
        self.base_url = os.getenv("OUTLINE_BASE_URL", "https://app.getoutline.com")
        self.api_key = os.getenv("OUTLINE_API_KEY", "")
        self.config_dir = Path.home() / ".outline"
        self.config_file = self.config_dir / "config"

    def load_config(self) -> None:
        """Load configuration from file and environment."""

        load_dotenv()

        self.config_dir.mkdir(exist_ok=True)

        if self.config_file.exists():
            with open(self.config_file, "r") as f:
                for line in f:
                    line = line.strip()
                    if line and "=" in line:
                        key, value = line.split("=", 1)
                        if key.strip() == "OUTLINE_BASE_URL":
                            self.base_url = value.strip()
                        elif key.strip() == "OUTLINE_API_KEY":
                            self.api_key = value.strip()

        self.base_url = os.getenv("OUTLINE_BASE_URL", self.base_url)
        self.api_key = os.getenv("OUTLINE_API_KEY", self.api_key)

    def save_config(
        self, base_url: Optional[str] = None, api_key: Optional[str] = None
    ) -> None:
        """Save configuration to file."""
        if base_url:
            self.base_url = base_url
        if api_key:
            self.api_key = api_key

        with open(self.config_file, "w") as f:
            f.write(f"OUTLINE_BASE_URL={self.base_url}\n")
            f.write(f"OUTLINE_API_KEY={self.api_key}\n")

        self.config_file.chmod(0o600)

    def is_configured(self) -> bool:
        """Check if the client is properly configured."""
        return bool(self.api_key and self.base_url)
