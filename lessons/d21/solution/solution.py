#!/usr/bin/env python3
"""D21 可独立运行教学源码：触发、曝光、传输与收帧时间线。

运行：
    python lessons/d21/solution/solution.py
    python lessons/d21/solution/solution.py --output .\runs\solutions\d21

程序只使用 Python 标准库，生成：
- events.csv：两台相机的逐帧事件；
- timeline.png：第一个触发周期的阶段示意图；
- sync_design.md：时间基准、误差预算和实测计划；
- summary.json：可机器读取的教学结论。

这里的数值是 DEMO/FIXTURE/TEACHING 仿真，不代表产线实测。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
import struct
import zlib
from dataclasses import dataclass, asdict
from pathlib import Path
from statistics import mean, median
from typing import Iterable, Sequence


@dataclass(frozen=True)
class CameraSpec:
    camera_id: str
    exposure_offset_ms: float
    exposure_duration_ms: float
    readout_ms: float
    network_delay_ms: float
    clock_id: str


@dataclass(frozen=True)
class Event:
    camera_id: str
    local_frame: int
    trigger_id: int
    clock_id: str
    trigger_ms: float
    exposure_start_ms: float
    exposure_end_ms: float
    readout_end_ms: float
    transmit_start_ms: float
    host_arrival_ms: float
    timestamp_unit: str = "ms"
    label: str = "DEMO/FIXTURE/TEACHING"


def _repository_root() -> Path:
    """从 solution.py 位置推导仓库根，避免依赖当前工作目录。"""
    here = Path(__file__).resolve()
    # .../lessons/d21/solution/solution.py -> parents[3] 是仓库根
    if len(here.parents) > 3:
        return here.parents[3]
    return Path.cwd()


def make_events(
    specs: Sequence[CameraSpec],
    count: int = 100,
    period_ms: float = 40.0,
    seed: int = 314,
    exposure_jitter: dict[str, Sequence[float]] | None = None,
    network_jitter: dict[str, Sequence[float]] | None = None,
) -> list[Event]:
    """按共享触发号生成事件。

    为了让对照实验只改变一个变量，抖动序列可以由调用者传入并复用。
    触发沿是共享的；两相机各有本地曝光偏移和网络传输延迟。
    """
    rng = random.Random(seed)
    exposure_jitter = exposure_jitter or {
        s.camera_id: [rng.uniform(-0.004, 0.004) for _ in range(count)] for s in specs
    }
    network_jitter = network_jitter or {
        s.camera_id: [rng.uniform(-0.04, 0.04) for _ in range(count)] for s in specs
    }
    events: list[Event] = []
    for frame_index in range(count):
        trigger_ms = frame_index * period_ms
        trigger_id = frame_index + 1
        # 同一触发沿向两台相机广播，触发抖动是共享时基的一部分。
        trigger_jitter = rng.uniform(-0.002, 0.002)
        for spec in specs:
            exp_start = (
                trigger_ms
                + spec.exposure_offset_ms
                + trigger_jitter
                + exposure_jitter[spec.camera_id][frame_index]
            )
            exp_end = exp_start + spec.exposure_duration_ms
            readout_end = exp_end + spec.readout_ms
            tx_start = readout_end
            arrival = (
                tx_start
                + spec.network_delay_ms
                + network_jitter[spec.camera_id][frame_index]
            )
            events.append(
                Event(
                    camera_id=spec.camera_id,
                    local_frame=frame_index,
                    trigger_id=trigger_id,
                    clock_id=spec.clock_id,
                    trigger_ms=trigger_ms,
                    exposure_start_ms=exp_start,
                    exposure_end_ms=exp_end,
                    readout_end_ms=readout_end,
                    transmit_start_ms=tx_start,
                    host_arrival_ms=arrival,
                )
            )
    return events


def compare_clocks(a: Event, b: Event, field: str = "exposure_start_ms") -> float:
    """只允许在同一 clock_id 下相减，返回 b-a（单位 ms）。"""
    if a.clock_id != b.clock_id:
        raise ValueError(
            f"禁止直接相减：clock_id={a.clock_id!r} 与 {b.clock_id!r} 不同；先对时或换共同时基。"
        )
    if field not in {"trigger_ms", "exposure_start_ms", "exposure_end_ms", "host_arrival_ms"}:
        raise ValueError(f"不支持的时间字段: {field}")
    return float(getattr(b, field) - getattr(a, field))


def _paired_values(events: Iterable[Event], field: str) -> list[float]:
    grouped: dict[int, dict[str, Event]] = {}
    for event in events:
        grouped.setdefault(event.trigger_id, {})[event.camera_id] = event
    result: list[float] = []
    for pair in grouped.values():
        if "A" in pair and "B" in pair:
            result.append(compare_clocks(pair["A"], pair["B"], field))
    return result


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", zlib.crc32(kind + payload) & 0xFFFFFFFF)


def write_rgb_png(path: Path, width: int, height: int, pixels: bytearray) -> None:
    """用标准库写最小 RGB PNG，避免教学程序依赖 Pillow/matplotlib。"""
    if len(pixels) != width * height * 3:
        raise ValueError("像素缓冲区大小不正确")
    raw = b"".join(b"\x00" + bytes(pixels[y * width * 3 : (y + 1) * width * 3]) for y in range(height))
    data = b"\x89PNG\r\n\x1a\n"
    data += _png_chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    data += _png_chunk(b"IDAT", zlib.compress(raw, level=9))
    data += _png_chunk(b"IEND", b"")
    path.write_bytes(data)


def _draw_rect(pixels: bytearray, width: int, height: int, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
    x0, x1 = sorted((max(0, x0), min(width - 1, x1)))
    y0, y1 = sorted((max(0, y0), min(height - 1, y1)))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            index = (y * width + x) * 3
            pixels[index : index + 3] = bytes(color)


def _draw_line(pixels: bytearray, width: int, height: int, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int], thickness: int = 2) -> None:
    steps = max(abs(x1 - x0), abs(y1 - y0), 1)
    for i in range(steps + 1):
        t = i / steps
        x = round(x0 + (x1 - x0) * t)
        y = round(y0 + (y1 - y0) * t)
        _draw_rect(pixels, width, height, x - thickness, y - thickness, x + thickness, y + thickness, color)


def _draw_text(pixels: bytearray, width: int, height: int, x: int, y: int, text: str, color: tuple[int, int, int]) -> None:
    """极小 5x7 字体：标签使用 ASCII，中文说明写入 Markdown。"""
    glyphs = {
        "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
        "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
        "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
        "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
        "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
        "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
        "H": ["10001", "10001", "10001", "11111", "10001", "10001", "10001"],
        "G": ["01110", "10001", "10000", "10111", "10001", "10001", "01110"],
        "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
        "1": ["00100", "01100", "00100", "00100", "00100", "00100", "01110"],
        "2": ["01110", "10001", "00001", "00010", "00100", "01000", "11111"],
        "3": ["11110", "00001", "00001", "01110", "00001", "00001", "11110"],
        "4": ["00010", "00110", "01010", "10010", "11111", "00010", "00010"],
        "5": ["11111", "10000", "10000", "11110", "00001", "00001", "11110"],
        "6": ["01110", "10000", "10000", "11110", "10001", "10001", "01110"],
        "7": ["11111", "00001", "00010", "00100", "01000", "01000", "01000"],
        "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
        "9": ["01110", "10001", "10001", "01111", "00001", "00001", "01110"],
        "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
        ":": ["00000", "00100", "00100", "00000", "00100", "00100", "00000"],
        " ": ["00000"] * 7,
    }
    cursor = x
    for char in text.upper():
        glyph = glyphs.get(char, glyphs[" "])
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == "1":
                    _draw_rect(pixels, width, height, cursor + gx * 2, y + gy * 2, cursor + gx * 2 + 1, y + gy * 2 + 1, color)
        cursor += 12


def write_timeline(path: Path, events: Sequence[Event]) -> None:
    width, height = 1200, 620
    pixels = bytearray([248, 249, 251] * (width * height))
    # 标题区、两条相机泳道。
    _draw_rect(pixels, width, height, 0, 0, width - 1, 75, (31, 41, 55))
    _draw_text(pixels, width, height, 35, 20, "D21 TIMELINE", (255, 255, 255))
    colors = {
        "trigger": (37, 99, 235),
        "exposure": (16, 185, 129),
        "readout": (245, 158, 11),
        "network": (139, 92, 246),
        "arrival": (220, 38, 127),
    }
    rows = {"A": 185, "B": 410}
    first = {e.camera_id: e for e in events if e.trigger_id == 1}
    scale = 5.5  # ms -> px；第一个周期足够完整显示
    origin = 160
    _draw_line(pixels, width, height, origin, 100, origin + int(40 * scale), 100, (107, 114, 128), 1)
    for tick in range(0, 41, 5):
        x = origin + int(tick * scale)
        _draw_line(pixels, width, height, x, 95, x, 535, (229, 231, 235), 1)
        _draw_text(pixels, width, height, x - 4, 82, str(tick), (75, 85, 99))
    for camera, y in rows.items():
        _draw_text(pixels, width, height, 35, y - 16, camera, (17, 24, 39))
        event = first[camera]
        x_trigger = origin + int(event.trigger_ms * scale)
        x_exp0 = origin + int(event.exposure_start_ms * scale)
        x_exp1 = origin + int(event.exposure_end_ms * scale)
        x_read = origin + int(event.readout_end_ms * scale)
        x_arr = origin + int(event.host_arrival_ms * scale)
        _draw_line(pixels, width, height, x_trigger, y - 30, x_trigger, y + 55, colors["trigger"], 2)
        _draw_rect(pixels, width, height, x_exp0, y - 12, x_exp1, y + 12, colors["exposure"])
        _draw_rect(pixels, width, height, x_exp1, y - 12, x_read, y + 12, colors["readout"])
        _draw_line(pixels, width, height, x_read, y, x_arr, y, colors["network"], 3)
        _draw_line(pixels, width, height, x_arr, y - 25, x_arr, y + 25, colors["arrival"], 2)
        _draw_text(pixels, width, height, origin, y + 42, "TRIGGER", colors["trigger"])
        _draw_text(pixels, width, height, origin + 105, y + 42, "EXPOSURE", colors["exposure"])
        _draw_text(pixels, width, height, origin + 220, y + 42, "READOUT", colors["readout"])
        _draw_text(pixels, width, height, origin + 320, y + 42, "RX", colors["arrival"])
    _draw_text(pixels, width, height, 35, 570, "x axis: milliseconds from shared trigger; host RX is not exposure time", (55, 65, 81))
    write_rgb_png(path, width, height, pixels)


def _write_events_csv(path: Path, events: Sequence[Event]) -> None:
    fields = list(asdict(events[0]).keys()) if events else list(Event.__dataclass_fields__.keys())
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for event in events:
            writer.writerow(asdict(event))


def _write_design(path: Path, summaries: dict[str, object]) -> None:
    text = (
        "# D21 同步设计说明（DEMO/FIXTURE/TEACHING）\n\n"
        "## 时间基准与单位\n\n"
        "本演示让 A、B 共享 `clock_id=ptp-demo-0`，所有时间以毫秒（ms）记录。"
        "`exposure_start_ms` 是相机侧曝光开始时刻，`host_arrival_ms` 是主机收到完整帧的时刻；"
        "两者用途不同，不能互换。实际接入时必须查设备手册确认时间戳是曝光开始、中点还是读出完成。\n\n"
        "## 误差预算\n\n"
        "物体速度取 1000 mm/s，可接受空间误差 0.5 mm，则仅给时间误差的理论上限为 "
        "`0.5 / 1000 = 0.0005 s = 0.5 ms`。标定、触发延迟和运动模型也占预算，"
        "因此工程窗口应小于 0.5 ms。\n\n"
        "## 对照实验\n\n"
        "- `network_only`：保持曝光偏移不变，仅增加 B 的网络延迟。预期曝光差不变、到达差增大。\n"
        "- `exposure_only`：保持网络延迟不变，仅改变 B 的曝光偏移。预期曝光差和到达差同时改变。\n\n"
        f"摘要（单位 ms）：\n\n```json\n{json.dumps(summaries, ensure_ascii=False, indent=2)}\n```\n\n"
        "## 窗口、超时与实测\n\n"
        "配对窗口建议先按 0.5 ms 预算设置，并单独设置网络乱序等待和主机超时；网络等待不能冒充曝光窗口。"
        "收到同一共享触发号后才允许直接追踪两路事件。不同 `clock_id` 的时间戳必须拒绝相减，"
        "先用硬触发或 PTP 建立共同时基。\n\n"
        "需要示波器或设备输出脚验证：触发沿到曝光开始延迟、曝光结束到读出完成、网口发送到主机收帧、"
        "PTP 锁定状态和丢帧/重传行为。\n\n"
        "本文件的数字来自固定随机种子 314 的仿真，真实模型、真实相机和真实工位均为 `NOT_RUN`。\n"
    )
    path.write_text(text, encoding="utf-8")


def run(output: Path) -> dict[str, object]:
    output.mkdir(parents=True, exist_ok=True)
    count = 100
    rng = random.Random(314)
    exposure_jitter = {camera: [rng.uniform(-0.004, 0.004) for _ in range(count)] for camera in ("A", "B")}
    network_jitter = {camera: [rng.uniform(-0.04, 0.04) for _ in range(count)] for camera in ("A", "B")}
    base_specs = [
        CameraSpec("A", 2.0, 4.0, 1.0, 3.0, "ptp-demo-0"),
        CameraSpec("B", 2.4, 4.0, 1.0, 3.5, "ptp-demo-0"),
    ]
    base_events = make_events(base_specs, seed=314, exposure_jitter=exposure_jitter, network_jitter=network_jitter)
    network_events = make_events(
        [base_specs[0], CameraSpec("B", 2.4, 4.0, 1.0, 18.5, "ptp-demo-0")],
        seed=314,
        exposure_jitter=exposure_jitter,
        network_jitter=network_jitter,
    )
    exposure_events = make_events(
        [base_specs[0], CameraSpec("B", 5.4, 4.0, 1.0, 3.5, "ptp-demo-0")],
        seed=314,
        exposure_jitter=exposure_jitter,
        network_jitter=network_jitter,
    )
    base_exp = _paired_values(base_events, "exposure_start_ms")
    base_arr = _paired_values(base_events, "host_arrival_ms")
    net_exp = _paired_values(network_events, "exposure_start_ms")
    net_arr = _paired_values(network_events, "host_arrival_ms")
    shifted_exp = _paired_values(exposure_events, "exposure_start_ms")
    shifted_arr = _paired_values(exposure_events, "host_arrival_ms")
    summaries: dict[str, object] = {
        "network_only": {
            "exposure_delta_mean_ms": round(mean(base_exp), 6),
            "network_case_exposure_delta_mean_ms": round(mean(net_exp), 6),
            "arrival_delta_mean_ms_before": round(mean(base_arr), 6),
            "arrival_delta_mean_ms_after": round(mean(net_arr), 6),
            "observation": "曝光差保持不变，到达差因网络延迟增大",
        },
        "exposure_only": {
            "exposure_delta_mean_ms_before": round(mean(base_exp), 6),
            "exposure_delta_mean_ms_after": round(mean(shifted_exp), 6),
            "arrival_delta_mean_ms_before": round(mean(base_arr), 6),
            "arrival_delta_mean_ms_after": round(mean(shifted_arr), 6),
            "observation": "改变曝光偏移会同时改变曝光差和到达差",
        },
        "p95_abs_exposure_delta_ms": round(sorted(abs(v) for v in base_exp)[math.ceil(0.95 * len(base_exp)) - 1], 6),
        "seed": 314,
        "frames_per_camera": count,
        "time_budget_ms": 0.5,
    }
    _write_events_csv(output / "events.csv", base_events)
    write_timeline(output / "timeline.png", base_events)
    _write_design(output / "sync_design.md", summaries)
    (output / "summary.json").write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")
    return summaries


def main() -> int:
    parser = argparse.ArgumentParser(description="D21 触发/曝光/传输/收帧时间线教学演示")
    parser.add_argument("--output", type=Path, help="输出目录；默认仓库根/runs/solutions/d21")
    args = parser.parse_args()
    output = args.output or (_repository_root() / "runs" / "solutions" / "d21")
    summaries = run(output)
    different_clock = Event("A", 0, 1, "camera-local-A", 0, 0, 1, 2, 2, 5)
    same_clock = Event("B", 0, 1, "camera-local-B", 0, 0, 1, 2, 2, 5)
    try:
        compare_clocks(different_clock, same_clock)
    except ValueError as exc:
        clock_message = str(exc)
    else:  # pragma: no cover - 教学保护分支
        clock_message = "未触发时基保护（异常）"
    print("D21 完成：已生成 events.csv、timeline.png、sync_design.md、summary.json")
    print(f"输出目录：{output}")
    print(f"中文摘要：网络延迟实验保持曝光差，曝光偏移实验改变曝光差；{clock_message}")
    print(f"固定种子：{summaries['seed']}；每台相机帧数：{summaries['frames_per_camera']}；理论时间预算：{summaries['time_budget_ms']} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
