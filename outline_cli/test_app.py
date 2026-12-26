"""Smoke tests for the Outline CLI components."""

import unittest

from outline_cli.config import Config
from outline_cli.markdown_renderer import MarkdownRenderer
from outline_cli.outline_client import OutlineClient
from outline_cli.ui import OutlineUI


class OutlineCliSmokeTests(unittest.TestCase):
    def test_mcp_server_imports(self):
        from outline_cli.mcp_server import mcp

        self.assertIsNotNone(mcp)

    def test_config_initializes(self):
        config = Config()

        self.assertIsNotNone(config.config_dir)
        self.assertIsNotNone(config.config_file)

    def test_ui_initializes(self):
        self.assertIsInstance(OutlineUI(), OutlineUI)

    def test_markdown_renderer_renders_content(self):
        from rich.markdown import Markdown

        rendered = MarkdownRenderer().render_outline_content("**Outline**")

        self.assertIsInstance(rendered, Markdown)

    def test_client_initializes(self):
        client = OutlineClient(Config())

        self.assertIsNotNone(client.session)
