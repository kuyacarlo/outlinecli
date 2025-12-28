# Outline CLI

A powerful terminal client for [Outline](https://www.getoutline.com/) that brings your knowledge base to your command line.

![Python Version](https://img.shields.io/badge/python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

> **Disclaimer**: This project is not affiliated with, endorsed by, or connected to Outline in any way. This is an independent open-source project.

## Features

- **Beautiful UI**: Rich terminal interface with colors, tables, and progress indicators
- **Document Management**: Create, read, update, and delete documents
- **Powerful Search**: Full-text search with ranking and context preview
- **Collection Support**: Browse and organize documents by collections
- **Quick Actions**: Fast document access by title or ID
- **Markdown Support**: Full markdown rendering and editing
- **Vim Integration**: Edit documents with your favorite editor
- **Configuration Management**: Secure credential storage
- **Interactive Mode**: User-friendly menu-driven interface
- **MCP Support**: Model Context Protocol server for AI integration

## Installation

from source:

```bash
git clone https://github.com/nils010485/outlinecli.git
cd outlinecli
pip install .
```

### Dependencies

The tool requires Python 3.8+ and automatically installs these dependencies:
- `requests` - HTTP client for API calls
- `rich` - Beautiful terminal output
- `click` - Command line interface framework
- `python-dotenv` - Environment variable management
- `markdown` - Markdown processing
- `mcp` - Model Context Protocol server

## Usage

### First Time Setup

```bash
outlinecli setup
```

This will prompt you for:
- Your Outline server URL
- Your API key (found in Outline settings)

### Interactive Mode

```bash
outlinecli interactive
```

Launch a user-friendly menu interface for all operations.

### Command Line Usage

#### Documents

```bash
# List recent documents
outlinecli list --limit 50

# Search documents
outlinecli search "query"

# Quick search and view by title
outlinecli quick "my document title"

# View a document (by ID or search)
outlinecli show "document-id-or-query"

# Edit a document
outlinecli edit "document-id-or-query"

# Delete a document (with confirmation)
outlinecli delete "document-id-or-query"
```

#### Collections

```bash
# List all collections
outlinecli collections
```

#### Notes

```bash
# Create a quick note
outlinecli note --title "My Note" --content "Note content"

# Create a note with vim editor
outlinecli vimnote
```

### MCP Server (AI Integration)

Outline CLI includes an MCP (Model Context Protocol) server that allows AI assistants like Claude to interact with your Outline knowledge base.

#### Start MCP Server

```bash
outlinecli mcp
```

#### Add to Claude Desktop/Claude Code

To use this MCP server with Claude Desktop or Claude Code:

```bash
claude mcp add --transport stdio outline -- /path/to/source/outlinecli/.venv/bin/outlinecli mcp
```

#### Available MCP Tools

**Token-Efficient Tools** (Recommended for minimal token usage):

| Tool | Description |
|------|-------------|
| `get_domain` | Get the configured Outline domain URL |
| `list_titles_only` | List documents with id, title, and updatedAt only |
| `list_collections_light` | List collections with id, name, and documentCount only |
| `search_titles` | Search in document titles only |
| `get_document_meta` | Get document metadata without content text |
| `get_document_preview` | Get first N characters of document content |
| `get_document_content` | Get document content text only (no metadata) |
| `flex_search` | Search by keywords in titles (mode: "or" or "and") |

**Standard Tools** (Higher Token Usage):

| Tool | Description |
|------|-------------|
| `list_documents` | List recent documents with full data |
| `list_collections` | List all collections with full data |
| `search_documents` | Full-text search in documents |
| `get_document` | Get complete document with text |
| `create_document` | Create a new document |
| `create_subdocument` | Create a subdocument under a parent document |
| `update_document` | Update existing document |
| `delete_document` | Delete a document (accepts ID or search query) |
| `get_collection` | Get collection details |

## Configuration

The client stores configuration in `~/.outline/config` with secure file permissions (0o600).

You can also use environment variables:

```bash
export OUTLINE_BASE_URL="https://your-outline-instance.com"
export OUTLINE_API_KEY="your-api-key"
```

Or create a `.env` file:

```env
OUTLINE_BASE_URL=https://your-outline-instance.com
OUTLINE_API_KEY=your-api-key
```

## Examples

### Search and Edit Workflow

```bash
# Search for documents
outlinecli search "project planning"

# View specific document
outlinecli show "doc-id-here"

# Edit document
outlinecli edit "doc-id-here"

# Or use quick title search
outlinecli quick "meeting notes"
```

### Create New Documents

```bash
# Quick note creation
outlinecli note --title "Meeting Notes" --content "## Team Meeting

- Discussed project timeline
- Decided on next steps
- Action items assigned"

# Or use vim for complex documents
outlinecli vimnote
```

## Tips

- Use `outlinecli quick` for fast document access by title
- The interactive mode is great for exploring your knowledge base
- Document IDs work with all commands for direct access
- Search results show ranking quality (●●●●● = Excellent match)
- Use vim integration for complex document editing

## Troubleshooting

### API Connection Issues

1. Verify your Outline server URL is accessible
2. Check your API key has proper permissions
3. Ensure your Outline instance allows API access

### Common Issues

- **"Not configured"**: Run `outlinecli setup` first
- **"API request failed"**: Check your network connection and credentials
- **Editor not found**: Set the `EDITOR` environment variable

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

Created and maintained by **Nils Begou**

- Website: [nils.begou.dev](https://nils.begou.dev)
- GitHub: [nils010485](https://github.com/nils010485)
