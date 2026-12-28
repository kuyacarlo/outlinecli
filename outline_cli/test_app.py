"""Smoke tests for the Outline CLI components."""

import json
import unittest
from importlib.metadata import version
from unittest.mock import patch

from click.testing import CliRunner

from outline_cli import __version__
from outline_cli.config import Config
from outline_cli.main import OutlineApp, cli
from outline_cli.markdown_renderer import MarkdownRenderer
from outline_cli.outline_client import OutlineClient
from outline_cli.ui import OutlineUI


class OutlineCliSmokeTests(unittest.TestCase):
    def setUp(self):
        self.runner = CliRunner()
        self.init_app = patch.object(
            OutlineApp, "__init__", lambda app: setattr(app, "config", object())
        )
        self.init_app.start()
        self.addCleanup(self.init_app.stop)

    def test_config_initializes(self):
        config = Config()

        self.assertIsNotNone(config.config_dir)
        self.assertIsNotNone(config.config_file)

    def test_runtime_version_matches_installed_distribution(self):
        self.assertEqual(__version__, version("outlinecli"))

    def test_ui_initializes(self):
        self.assertIsInstance(OutlineUI(), OutlineUI)

    def test_markdown_renderer_renders_content(self):
        from rich.markdown import Markdown

        rendered = MarkdownRenderer().render_outline_content("**Outline**")

        self.assertIsInstance(rendered, Markdown)

    def test_client_initializes(self):
        client = OutlineClient(Config())

        self.assertIsNotNone(client.session)

    @patch.object(OutlineApp, "check_configuration", return_value=True)
    @patch("outline_cli.main.OutlineClient")
    def test_list_json_outputs_data_without_terminal_formatting(
        self, client_class, _check_configuration
    ):
        documents = [{"id": "doc-1", "title": "First"}]
        client_class.return_value.get_documents_list.return_value = documents

        result = self.runner.invoke(cli, ["list", "--json"])

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(json.loads(result.output), documents)

    @patch.object(OutlineApp, "check_configuration", return_value=True)
    @patch("outline_cli.main.OutlineClient")
    def test_json_api_errors_return_nonzero(
        self, client_class, _check_configuration
    ):
        client_class.return_value.get_documents_list.side_effect = RuntimeError(
            "request failed"
        )

        result = self.runner.invoke(cli, ["list", "--json"])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("Failed to load documents", result.output)

    def test_json_note_requires_arguments_and_json_delete_requires_force(self):
        note_result = self.runner.invoke(cli, ["note", "--json"])
        delete_result = self.runner.invoke(cli, ["delete", "doc-1", "--json"])

        self.assertEqual(note_result.exit_code, 1)
        self.assertIn("--title and --content", note_result.output)
        self.assertEqual(delete_result.exit_code, 1)
        self.assertIn("--force", delete_result.output)

    @patch.object(OutlineApp, "check_configuration", return_value=True)
    @patch("outline_cli.main.OutlineClient")
    def test_json_note_outputs_created_document(
        self, client_class, _check_configuration
    ):
        created_document = {"id": "doc-1", "title": "Automated note"}
        client_class.return_value.create_quick_note.return_value = created_document

        result = self.runner.invoke(
            cli,
            [
                "note",
                "--title",
                "Automated note",
                "--content",
                "Created by a script",
                "--json",
            ],
        )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(json.loads(result.output), created_document)

    @patch.object(OutlineApp, "check_configuration", return_value=True)
    @patch("outline_cli.main.OutlineClient")
    def test_json_show_rejects_ambiguous_search_without_prompt(
        self, client_class, _check_configuration
    ):
        client = client_class.return_value
        client.get_document.side_effect = RuntimeError("not a document ID")
        client.search_documents.return_value = [{"id": "one"}, {"id": "two"}]

        result = self.runner.invoke(cli, ["show", "duplicate title", "--json"])

        self.assertEqual(result.exit_code, 1)
        self.assertIn("use a document ID", result.output)

    @patch.object(OutlineApp, "check_configuration", return_value=True)
    @patch("outline_cli.main.OutlineClient")
    def test_json_delete_reports_deleted_document(
        self, client_class, _check_configuration
    ):
        client = client_class.return_value
        client.get_document.return_value = {"id": "doc-1", "title": "Old note"}

        result = self.runner.invoke(
            cli, ["delete", "doc-1", "--force", "--json"]
        )

        self.assertEqual(result.exit_code, 0, result.output)
        self.assertEqual(
            json.loads(result.output),
            {"deleted": True, "id": "doc-1", "title": "Old note"},
        )
        client.delete_document.assert_called_once_with("doc-1")

    @patch.object(OutlineApp, "check_configuration", return_value=True)
    @patch("outline_cli.main.OutlineClient")
    def test_json_delete_never_falls_back_to_search(
        self, client_class, _check_configuration
    ):
        client = client_class.return_value
        client.get_document.side_effect = RuntimeError("document not found")

        result = self.runner.invoke(
            cli, ["delete", "ambiguous title", "--force", "--json"]
        )

        self.assertEqual(result.exit_code, 1)
        client.search_documents.assert_not_called()
        client.delete_document.assert_not_called()
