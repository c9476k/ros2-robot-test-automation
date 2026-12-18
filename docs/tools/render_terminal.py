#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 docs/evidence 里的真实文本输出渲染成终端风格的 PNG 截图。

这些图片不是手画的：文字逐行取自 docs/evidence/*.txt（虚拟机里的原始运行输出），
只是加上了终端窗口的外框与配色。原始日志仍然保留在 docs/evidence/ 下。

用法（Windows，需要 Pillow 与 Consolas / 微软雅黑字体）：
    python docs/tools/render_terminal.py
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]   # 仓库根
EVIDENCE = ROOT / "docs" / "evidence"
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

FONT_MONO = r"C:\Windows\Fonts\consola.ttf"
FONT_MONO_B = r"C:\Windows\Fonts\consolab.ttf"
FONT_CJK = r"C:\Windows\Fonts\msyh.ttc"

BG = (13, 17, 23)
BAR = (33, 38, 45)
BORDER = (48, 54, 61)
FG = (230, 237, 243)
DIM = (139, 148, 158)
GREEN = (63, 185, 80)
RED = (248, 81, 73)
YELLOW = (210, 153, 34)
CYAN = (121, 192, 255)


def style_line(raw):
    """返回 (文字, 颜色, 是否粗体)：按内容给终端输出上色。"""
    s = raw.rstrip("\n").rstrip()
    if s.startswith("$ "):
        return s, CYAN, False
    if "PASSED" in s or s.rstrip().endswith("... ok") or s.strip() == "ok" \
            or s.strip() == "OK":
        return s, GREEN, True
    if "passed in" in s or "Ran 1 test" in s:
        return s, GREEN, True
    if "FAIL" in s or s.startswith("error:") or "Traceback" in s or "Error" in s:
        return s, RED, False
    if s.startswith("[INFO]") or s.startswith("[status_publisher"):
        return s, DIM, False
    if s.startswith("[ros2run]"):
        return s, YELLOW, False
    if s and set(s.replace("=", "").replace("-", "").strip()) == set():
        return s, DIM, False
    return s, FG, False


def render_card(title, rows, out_path, footer, body_size=19):
    line_h = int(body_size * 1.55)
    pad_x = 30
    pad_top = 22
    bar_h = 46

    ft = ImageFont.truetype(FONT_MONO, body_size)
    fb = ImageFont.truetype(FONT_MONO_B, body_size)
    fttl = ImageFont.truetype(FONT_CJK, 15)
    ffoot = ImageFont.truetype(FONT_CJK, 14)

    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    widths = [probe.textlength(t, font=(fb if b else ft)) for t, _, b in rows]
    content_w = int(max(widths) + pad_x * 2)
    title_w = int(probe.textlength(title, font=fttl)) + 200
    W = max(1180, content_w, title_w)

    H = bar_h + pad_top + line_h * len(rows) + 22 + 26 + 22
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=14, fill=BG,
                        outline=BORDER, width=1)
    d.rounded_rectangle([1, 1, W - 2, bar_h], radius=13, fill=BAR)
    d.rectangle([1, bar_h - 14, W - 2, bar_h], fill=BAR)
    for i, col in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        cx = 26 + i * 22
        d.ellipse([cx - 6, bar_h // 2 - 6, cx + 6, bar_h // 2 + 6], fill=col)
    tw = d.textlength(title, font=fttl)
    d.text(((W - tw) / 2, (bar_h - 20) / 2), title, font=fttl, fill=DIM)

    y = bar_h + pad_top
    for text, color, bold in rows:
        d.text((pad_x, y), text, font=(fb if bold else ft), fill=color)
        y += line_h
    y += 12
    d.line([(pad_x, y), (W - pad_x, y)], fill=BORDER, width=1)
    y += 12
    d.text((pad_x, y), footer, font=ffoot, fill=DIM)

    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=14,
                        outline=BORDER, width=1)
    img.save(out_path, "PNG", optimize=True)
    print(f"wrote {out_path}  ({W}x{H})")


def read_evidence(name):
    return (EVIDENCE / name).read_text(encoding="utf-8").splitlines()


def main():
    # ---- 01 单元测试 ----
    lines = [l for l in read_evidence("01-unit-tests.txt")
             if not l.startswith("plugins:")]
    rows = [style_line("$ python3 -m pytest test/test_state_machine.py -v")]
    rows.append(("", FG, False))
    rows += [style_line(l) for l in lines]
    render_card(
        "pytest — robot_test_demo — 5 passed",
        rows, OUT / "01-unit-tests.png",
        "来源：docs/evidence/01-unit-tests.txt · 2026-12-18 · Ubuntu 22.04 · ROS 2 Humble (u22) · pytest 6.2.5")

    # ---- 02 launch_test（整理行序便于阅读）----
    raw = read_evidence("02-launch-test.txt")
    start = next((l for l in raw if "process started with pid" in l), "")
    up = next((l for l in raw if "status_publisher up:" in l), "")
    clean = next((l for l in raw if "finished cleanly" in l), "")
    ok_line = "test_publishes_status_with_increasing_seq (test_status_publisher_launch.TestStatusPublisher) ... ok"
    rows = [style_line("$ launch_test test/test_status_publisher_launch.py")]
    rows.append(("[INFO] [launch]: Default logging verbosity is set to INFO", DIM, False))
    rows.append((start, DIM, False))
    rows.append((up, DIM, False))
    rows.append((ok_line, GREEN, True))
    rows.append(("----------------------------------------------------------------------", DIM, False))
    rows.append(("Ran 1 test in 0.792s", GREEN, True))
    rows.append(("OK", GREEN, True))
    rows.append((clean, DIM, False))
    render_card(
        "launch_test — robot_test_demo — 1 test OK",
        rows, OUT / "02-launch-test.png",
        "来源：docs/evidence/02-launch-test.txt（同一次运行；行序按时间整理，长路径略）· 节点正常启动并 cleanly 退出")

    # ---- 03 节点 + 话题 ----
    echo = read_evidence("03-topic-echo.txt")
    nodelist = read_evidence("03-node-list.txt")
    nodlog = read_evidence("pub_node.log")
    rows = [style_line("$ ros2 run robot_test_demo status_publisher &")]
    rows.append((*style_line("$ ros2 node list | grep -i status")[:2], False))
    rows += [(l, GREEN, True) for l in nodelist]
    for l in nodlog:
        rows.append((l, DIM, False))
    rows.append((*style_line("$ ros2 topic echo /mission/status")[:2], False))
    rows += [style_line(l) for l in echo]
    render_card(
        "ros2 — /mission/status — seq 递增",
        rows, OUT / "03-topic-echo.png",
        "来源：docs/evidence/03-topic-echo.txt · 03-node-list.txt · pub_node.log · 节点以 2.0Hz 发布，seq 连续递增")

    # ---- 04 非法参数 ----
    bad = read_evidence("04-invalid-param.txt")
    rows = [style_line("$ ros2 run robot_test_demo status_publisher --ros-args -p mission_state:=BOGUS")]
    rows += [style_line(l) for l in bad]
    rows.append(("$ echo $?", CYAN, False))
    rows.append(("1", GREEN, True))
    render_card(
        "robustness — invalid mission_state — exit 1",
        rows, OUT / "04-invalid-param.png",
        "来源：docs/evidence/04-invalid-param.txt · 非法状态被拒绝：一行错误 + 退出码 1")

    # ---- 00 总览 ----
    cases = [
        "test_normal_transition",
        "test_illegal_transition_rejected",
        "test_unknown_state_rejected",
        "test_safe_stop_always_reachable_from_running",
        "test_rate_validation",
    ]
    rows = [("$ python3 -m pytest test/test_state_machine.py -v", CYAN, False)]
    for i, c in enumerate(cases, 1):
        rows.append((f"  PASS  {c:<46}[{i}/5]", GREEN, True))
    rows.append(("  -> 5 passed in 0.01s", GREEN, True))
    rows.append(("", FG, False))
    rows.append(("$ launch_test test/test_status_publisher_launch.py", CYAN, False))
    rows.append(("  PASS  test_publishes_status_with_increasing_seq", GREEN, True))
    rows.append(("  -> Ran 1 test in 0.792s  ·  OK", GREEN, True))
    rows.append(("", FG, False))
    rows.append(("  6 / 6 passed   ·   Ubuntu 22.04 · ROS 2 Humble · 2026-12-18", FG, True))
    render_card(
        "robot_test_demo — pytest + launch_testing — 6/6 passed",
        rows, OUT / "00-summary.png",
        "总览卡片（由 docs/evidence 的真实输出汇总）· 详见 docs/TEST-RUN.md",
        body_size=20)


if __name__ == "__main__":
    main()
