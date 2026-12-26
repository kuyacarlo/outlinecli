"""Setup script for the Outline client."""

from setuptools import setup, find_packages

setup(
    name="outline-cli",
    version="1.1.0",
    description="A beautiful terminal client for Outline",
    author="Nils Begou",
    author_email="nils@begou.dev",
    url="https://github.com/nilsbg/outline-cli",
    packages=find_packages(),
    install_requires=[
        "requests>=2.31.0",
        "rich>=13.7.1",
        "python-dotenv>=1.0.0",
        "markdown>=3.5.2",
        "click>=8.1.7",
        "mcp>=0.9.0,<2",
    ],
    entry_points={
        "console_scripts": [
            "outline=outline_cli.main:cli",
        ],
    },
    python_requires=">=3.8",
    classifiers=[
        "Development Status :: 5 - Production/Stable",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.8",
        "Programming Language :: Python :: 3.9",
        "Programming Language :: Python :: 3.10",
        "Programming Language :: Python :: 3.11",
        "Programming Language :: Python :: 3.12",
    ],
)
