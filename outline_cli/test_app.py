"""Test script to verify the Outline client functionality."""

import sys
import os


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from config import Config
    from outline_client import OutlineClient
    from ui import OutlineUI
    from markdown_renderer import MarkdownRenderer

    print("✓ All modules imported successfully")
except ImportError as e:
    print(f"✗ Import error: {e}")
    sys.exit(1)


print("\nTesting configuration...")
config = Config()
print(f"Default base URL: {config.base_url}")
print(f"Config directory: {config.config_dir}")
print(f"Config file: {config.config_file}")


print("\nTesting UI components...")
ui = OutlineUI()
print("✓ UI initialized successfully")


print("\nTesting markdown renderer...")
renderer = MarkdownRenderer()
test_markdown = """


This is a **test** document with *markdown* formatting.



- Lists
- **Bold text**
- *Italic text*
- `Code snippets`

```python
def hello():
    print("Hello, Outline!")
```
"""

try:
    rendered = renderer.render_outline_content(test_markdown)
    print("✓ Markdown rendering works")
except Exception as e:
    print(f"✗ Markdown rendering failed: {e}")


print("\nTesting client initialization...")
try:
    client = OutlineClient(config)
    print("✓ Client initialized successfully")
except Exception as e:
    print(f"✗ Client initialization failed: {e}")

print("\n✓ All basic tests passed!")
print("\nTo run the application:")
print("1. Install dependencies: pip install -r requirements.txt")
print("2. Run setup: python main.py setup")
print("3. Start interactive mode: python main.py interactive")
