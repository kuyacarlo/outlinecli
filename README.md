# Outline CLI

A powerful terminal client for [Outline](https://www.getoutline.com/) that brings your knowledge base to your command line.

![Python Version](https://img.shields.io/badge/python-3.10+-blue.svg)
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
- **Automation Output**: JSON output and non-interactive command support

## Installation

After the first GitHub release publishes the package, install it from PyPI:

```bash
python -m pip install outlinecli
```

Or install the latest source:

```bash
git clone https://github.com/kuyacarlo/outlinecli.git
cd outlinecli
pip install .
```

### Dependencies

The tool requires Python 3.10+ and automatically installs these dependencies:
- `requests` - HTTP client for API calls
- `rich` - Beautiful terminal output
- `click` - Command line interface framework
- `python-dotenv` - Environment variable management
- `markdown` - Markdown processing

## Usage

### First Time Setup

```bash
outline setup
```

This will prompt you for:
- Your Outline server URL
- Your API key (found in Outline settings)

### Interactive Mode

```bash
outline interactive
```

Launch a user-friendly menu interface for all operations.

### Command Line Usage

Set `OUTLINE_API_KEY` and optionally `OUTLINE_BASE_URL` to run commands without the
interactive setup. `list`, `collections`, `search`, `show`, `note`, and `delete`
support `--json`, which writes JSON to stdout and exits nonzero on errors:

```bash
export OUTLINE_API_KEY="your-api-key"
export OUTLINE_BASE_URL="https://your-outline-instance.com"
outline list --json
outline collections --json
outline search "project planning" --json
outline show "document-id" --json
outline delete "document-id" --force --json
```

JSON `show` requires a document ID or a query matching exactly one document. JSON
`note` requires `--title` and `--content`; JSON `delete` requires a document ID and
`--force`.

#### Documents

```bash
# List recent documents as JSON
outline list --limit 50 --json

# Search documents as JSON
outline search "query" --json

# Quick search and view by title
outline quick "my document title"

# View a document (by ID or a unique search result) as JSON
outline show "document-id-or-query" --json

# Edit a document
outline edit "document-id-or-query"

# Delete a document (with confirmation)
outline delete "document-id-or-query"
```

#### Collections

```bash
# List all collections
outline collections
```

#### Notes

```bash
# Create a note and print the created document as JSON
outline note --title "My Note" --content "Note content" --json

# Create a note with vim editor
outline vimnote
```

## Multi-Server Support

Outline CLI supports managing multiple Outline servers from a single installation. This is useful when you work with multiple Outline instances (e.g., personal, work, staging).

### Server Management

All server management is done through the interactive `setup` command:

```bash
outline setup
```

The TUI (Terminal User Interface) provides the following options:

1. **Add a new server** - Configure a new Outline server with a name, URL, and API key
2. **Edit existing server** - Update URL, API key, or name of an existing server
3. **Delete a server** - Remove a server configuration (cannot delete active server)
4. **Set active server** - Switch the active server
5. **List all servers** - View all configured servers with active indicator

### Switching Between Servers

```bash
# List all configured servers (shows active server)
outline switch

# Switch to a specific server
outline switch production

# Quick switch and verify
outline switch staging && outline collections
```

### Configuration File

Servers are stored in `~/.outline/servers.json` with secure permissions (0o600):

```json
{
  "active": "production",
  "servers": {
    "production": {
      "url": "https://docs.company.com",
      "api_key": "olix_xxxxx..."
    },
    "staging": {
      "url": "https://staging-docs.company.com",
      "api_key": "olix_yyyyy..."
    },
    "personal": {
      "url": "https://app.getoutline.com",
      "api_key": "olix_zzzzz..."
    }
  }
}
```

### Migration from Old Format

If you have an existing `~/.outline/config` file from a previous version, it will be **automatically migrated** to the new format on first run:

- Old configuration is backed up to `~/.outline/.config.bak`
- A new server named "default" is created with your existing credentials
- No manual intervention required

### Environment Variables

Environment variables still work and override the active server configuration:

```bash
export OUTLINE_BASE_URL="https://your-outline-instance.com"
export OUTLINE_API_KEY="your-api-key"
```

## Configuration

The client stores configuration in `~/.outline/servers.json` with secure file permissions (0o600).

For single-server setups or overrides, you can also use environment variables:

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
outline search "project planning"

# View specific document
outline show "doc-id-here"

# Edit document
outline edit "doc-id-here"

# Or use quick title search
outline quick "meeting notes"
```

### Create New Documents

```bash
# Quick note creation
outline note --title "Meeting Notes" --content "## Team Meeting

- Discussed project timeline
- Decided on next steps
- Action items assigned"

# Or use vim for complex documents
outline vimnote
```

## Tips

- Use `outline quick` for fast document access by title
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

- **"Not configured"**: Run `outline setup` first
- **"API request failed"**: Check your network connection and credentials
- **Editor not found**: Set the `EDITOR` environment variable

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Publishing

PyPI releases are published from GitHub Releases after the release workflow builds
the package, runs tests, and verifies the `outline` command. Configure a PyPI
trusted publisher for this repository using workflow file `publish.yml` and the
GitHub environment `pypi`; create release tags as `v<version>` to match
`pyproject.toml`. No PyPI API token is stored in GitHub Actions.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Author

Created and maintained by **Nils Begou**

- Website: [nils.begou.dev](https://nils.begou.dev)
- GitHub: [nils010485](https://github.com/nils010485)
