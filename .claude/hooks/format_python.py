"""PostToolUse hook: format the Python file that was just edited."""

import json
import subprocess
import sys

path = json.load(sys.stdin.buffer).get("tool_input", {}).get("file_path", "")
if path.endswith(".py"):
    cmd = [sys.executable, "-m", "ruff", "format", "-q", path]
    sys.exit(subprocess.run(cmd, check=False).returncode)
