#!/usr/bin/env python3
"""Prepare learner work/dNN copies without overwriting existing files."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / "work"

for day in range(1, 26):
    day_id = f"d{day:02d}"
    starter = ROOT / "lessons" / day_id / "starter"
    work = WORK / day_id
    work.mkdir(parents=True, exist_ok=True)
    if starter.is_dir():
        for source in starter.iterdir():
            if source.is_file():
                destination = work / source.name
                if not destination.exists():
                    shutil.copy2(source, destination)
    notes = work / "notes.md"
    if not notes.exists():
        notes.write_text(
            f"# {day_id.upper()} 学习记录\n\n"
            "## 我先预测\n\n"
            "## 我实际看到\n\n"
            "## 我改了什么\n\n"
            "## 运行结果路径\n\n"
            "## 下一步\n",
            encoding="utf-8",
        )
    params = work / "params.json"
    if not params.exists():
        params.write_text(
            json.dumps(
                {"day": day_id.upper(), "seed": 314, "data": "demo", "area_threshold_px": 10},
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
print("prepared work/d01..d25 without overwriting existing learner files")
