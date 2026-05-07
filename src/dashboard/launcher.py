"""Entry point for the `ad-dashboard` CLI command."""

import subprocess
import sys
import os


def main() -> None:
    app = os.path.join(os.path.dirname(__file__), "app.py")
    sys.exit(subprocess.call(["streamlit", "run", app]))
