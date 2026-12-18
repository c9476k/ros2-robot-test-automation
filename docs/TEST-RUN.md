# 实测记录（2026-12-18）

这份记录对应仓库里 `docs/evidence/` 的原始输出和 `docs/screenshots/` 的截图。
所有命令都在 **Ubuntu 22.04 (u22) / ROS 2 Humble** 的虚拟机上通过 SSH 实际执行。

## 环境

| 项 | 值 |
|---|---|
| OS | Ubuntu 22.04 |
| ROS | ROS 2 Humble（`/opt/ros/humble`） |
| Python | 3.10.12 |
| pytest | 6.2.5 |
| launch_testing | 1.0.15（launch-testing-ros 0.19.14） |
| colcon | colcon-core 0.21.3 |
| 工作空间 | `~/ros2_ws/src/robot_test_demo` |
| 时间 | 2026-12-18 15:39–15:51 (CST) |

## 构建

```bash
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select robot_test_demo
# Summary: 1 package finished [1.03s]
```

## 结果

| # | 测试 | 命令 | 结果 |
|---|---|---|---|
| 1–5 | pytest 单元测试（5 个） | `python3 -m pytest test/test_state_machine.py -v` | **5 passed in 0.01s** |
| 6 | launch_testing 集成测试 | `launch_test test/test_status_publisher_launch.py` | **Ran 1 test in 0.792s · OK** |
| — | 手动节点 + 话题 | `ros2 run robot_test_demo status_publisher` + `ros2 topic echo /mission/status` | 2 Hz，`seq` 8→15 连续递增 |
| — | 非法参数 | `... --ros-args -p mission_state:=BOGUS` | `error: invalid mission_state: BOGUS`，退出码 **1** |

原始日志：[docs/evidence/](evidence/)

| 文件 | 内容 |
|---|---|
| `01-unit-tests.txt` | pytest 完整输出（5 passed） |
| `02-launch-test.txt` | launch_test 完整输出（节点启动 → 测试 ok → 干净退出） |
| `03-node-list.txt` | `ros2 node list` 里的 `/status_publisher` |
| `03-topic-echo.txt` | `/mission/status` 的 8 条输出（`seq` 8→15） |
| `04-invalid-param.txt` | 非法 mission_state 的报错 + 退出码 |
| `pub_node.log` | 节点启动日志（`state=IDLE rate=2.0Hz`） |

## 截图是怎么来的

截图不是屏幕截图，而是 **`docs/tools/render_terminal.py`** 用 Pillow 把
`docs/evidence/*.txt` 的真实输出逐行渲染成终端窗口样式（深色底 + 语法配色）。
文字内容与原始日志一致；`02-launch-test.png` 为便于阅读调整了行的先后顺序
（launch_test 的 stdout/stderr 混排导致），并省略了 `All log files ...` 的路径行。

```bash
python docs/tools/render_terminal.py     # 生成 docs/screenshots/*.png
```

## 过程中发现并修掉的问题

1. **退出时的 traceback（已修）**
   原来的 `main()` 是 `finally: rclpy.shutdown()`；收到 SIGINT 时 `rclpy.spin`
   已经关过 context，于是抛 `RCLError: rcl_shutdown already called`。
   修复：`except (KeyboardInterrupt, ExternalShutdownException): pass` +
   `if rclpy.ok(): rclpy.shutdown()`。修复后 launch_test 显示
   `process has finished cleanly`，手动 SIGINT 也无 traceback、退出码正常。

2. **残余发布者会搅乱 seq 断言（实测踩到）**
   一次手动测试后旧节点没杀干净（`kill -9` 只杀了 `ros2 run` 外壳），仍在 2 Hz
   发 `/mission/status`。重新跑 launch_test 时收到 `[662, 1, 2]` 而不是
   `[1, 2, 3]`，`assertEqual(seqs, sorted(seqs))` 失败。
   `pkill -f status_publisher` 清理后复测通过。
   这个失败恰好说明集成测试真的连到真实话题上，能发现“多余发布者”。

3. **这台测试机的两个构建环境坑（不改源码，手动补齐）**
   - `source install/setup.bash` 后 `AMENT_PREFIX_PATH` 没有 workspace 前缀
     → 手动 `export AMENT_PREFIX_PATH="$HOME/ros2_ws/install/robot_test_demo:$AMENT_PREFIX_PATH"`；
   - `status_publisher` 入口脚本被装到了 `install/robot_test_demo/bin/`
     而不是 `lib/robot_test_demo/`
     → 复制一份到 `lib/robot_test_demo/` 并 `chmod +x`。

   为方便复现，测试机上写了 `~/ros2_ws/env.sh`：

   ```bash
   source /opt/ros/humble/setup.bash
   source ~/ros2_ws/install/setup.bash
   export AMENT_PREFIX_PATH="$HOME/ros2_ws/install/robot_test_demo:$AMENT_PREFIX_PATH"
   ```
