PYTHON ?= python3

.PHONY: build clean test

build:
	$(PYTHON) -m build

clean:
	rm -rf build dist .pytest_cache .coverage
	rm -rf *.egg-info outline_cli/*.egg-info
	find . -type d -name __pycache__ -prune -exec rm -rf {} +

test:
	$(PYTHON) -m unittest discover -s . -t . -p 'test_*.py' -v
