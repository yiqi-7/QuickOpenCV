#!/usr/bin/env python3
"""D15 完整离线课程运行入口。"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]

def main() -> int:
    args = [sys.executable, str(ROOT / "tools" / "full_course.py"), "--day", "15"] + sys.argv[1:]
    return subprocess.run(args, cwd=ROOT, check=False).returncode

if __name__ == "__main__":
    raise SystemExit(main())
