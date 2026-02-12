"""Entry point for running the threat intelligence tool as a module.

Usage: python -m threatintel [OPTIONS]
"""

from .cli import main

if __name__ == '__main__':
    main()
