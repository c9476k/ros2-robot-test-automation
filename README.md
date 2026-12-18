# robot_test_demo — ROS 2 pytest + launch_testing 最小演示

![6/6 passed](docs/screenshots/00-summary.png)

一个最小、自包含的 **ROS 2 Humble** 测试自动化示例：**5 个 pytest 单元用例 + 1 个 launch_testing 集成用例，6/6 全部通过**。
它演示的是机器人软件里最常用的两层测试写法：

| 层 | 工具 | 测什么 | 依赖 ROS 运行时 |
|---|---|---|---|
| 纯逻辑（单元测试） | `pytest` | 任务状态机跳转规则、参数边界、脏输入 | 否（毫秒级） |
| 节点行为（集成测试） | `launch_testing` | 节点能否启动、话题有没有输出、`seq` 是否递增 | 是（真实拉起节点） |

## 目录结构

```
.
├── package.xml / setup.py / resource/   ROS 2 ament_python 包定义
├── robot_test_demo/
│   ├── state_machine.py                 纯 Python 任务状态机（不依赖 ROS）
│   └── status_publisher.py              ROS 2 节点：/mission/status 发 JSON（state + seq）
├── test/
│   ├── test_state_machine.py            5 个 pytest 单元用例
│   └── test_status_publisher_launch.py  1 个 launch_testing 集成用例
├── run_regression.sh                    一键回归：先单元后集成
├── docs/
│   ├── screenshots/                     终端截图式证据（00~04）
│   ├── evidence/                        虚拟机里跑出来的原始文本输出
│   ├── tools/render_terminal.py         把 evidence 渲染成截图的脚本
│   └── TEST-RUN.md                      本次实测记录（环境 / 命令 / 结果 / 踩坑）
└── LICENSE
```

## 它测什么：6 个用例

| # | 用例 | 断言内容 | 结果 |
|---|---|---|---|
| 1 | `test_normal_transition` | `IDLE→RUNNING`、`RUNNING→SUCCEEDED` 合法 | ✅ |
| 2 | `test_illegal_transition_rejected` | `IDLE→SUCCEEDED`、`SUCCEEDED→RUNNING` 被拒 | ✅ |
| 3 | `test_unknown_state_rejected` | 未知状态 `BOGUS` 不合法 | ✅ |
| 4 | `test_safe_stop_always_reachable_from_running` | `RUNNING→SAFE_STOP→IDLE` 可达 | ✅ |
| 5 | `test_rate_validation` | 速率 `0 / -1 / 1000` 抛 `ValueError`，`2.0` 通过 | ✅ |
| 6 | `test_publishes_status_with_increasing_seq` | launch_testing 真起节点：10 s 内收到 ≥3 条 `/mission/status`，`state == "IDLE"`，`seq` 递增 | ✅ |

节点还覆盖一个异常路径：非法 `mission_state` → 一行报错 + **退出码 1**（见下方截图 04）。

## 实测结果

> 完整记录见 [docs/TEST-RUN.md](docs/TEST-RUN.md)；原始文本日志在 [docs/evidence/](docs/evidence/)。
> 截图由 `docs/tools/render_terminal.py` 从原始日志文本渲染成终端样式（非手画，文字逐行对应日志）。

### ① pytest 单元测试：5 passed

![pytest 5 passed](docs/screenshots/01-unit-tests.png)

### ② launch_testing 集成测试：1 test OK

![launch_test OK](docs/screenshots/02-launch-test.png)

### ③ 真实节点 + 话题输出：`/mission/status` 的 `seq` 持续递增

![topic echo](docs/screenshots/03-topic-echo.png)

### ④ 异常参数：`mission_state:=BOGUS` → 一行错误 + 退出码 1

![invalid mission_state](docs/screenshots/04-invalid-param.png)

## 快速开始（Ubuntu 22.04 + ROS 2 Humble）

```bash
# 0) 0. 依赖（缺什么装什么）
sudo apt install -y python3-pytest ros-humble-launch-testing

# 1) 放进工作空间（整个文件夹拷进去，改名无所谓，按 package.xml 识别包名）
mkdir -p ~/ros2_ws/src
cp -r ros2-robot-test-automation ~/ros2_ws/src/robot_test_demo

# 2) 编译
cd ~/ros2_ws
source /opt/ros/humble/setup.bash
colcon build --packages-select robot_test_demo
source install/setup.bash

# 3) 单元测试（最快）
cd ~/ros2_ws/src/robot_test_demo
python3 -m pytest test/test_state_machine.py -v

# 4) 集成测试（自己拉起节点、测完自动关）
launch_test test/test_status_publisher_launch.py

# 5) 手动看话题（另开终端）
ros2 run robot_test_demo status_publisher
ros2 topic echo /mission/status

# 6) 异常参数
ros2 run robot_test_demo status_publisher --ros-args -p mission_state:=BOGUS

# 7) 一键回归（单元 + 集成）
bash run_regression.sh
```

预期输出：单元 `5 passed`；集成 `Ran 1 test ... OK`；话题 2 Hz 输出
`data: '{"state": "IDLE", "seq": 1}'` 且 `seq` 递增；异常参数打印
`error: invalid mission_state: BOGUS`、退出码 1（不启动节点）。

## 故障排查（都是实测踩过的）

| 现象 | 原因 / 解决 |
|---|---|
| `No module named pytest` | `sudo apt install -y python3-pytest` |
| `launch_test: command not found` | `sudo apt install -y ros-humble-launch-testing` |
| `colcon build` 找不到包 | 要把**整个仓库文件夹**放进 `~/ros2_ws/src/`，不能只拷里面的 `robot_test_demo/` 子目录 |
| `source install/setup.bash` 后 `ros2 pkg list` 看不到包 | 这台测试机 colcon 没生成 `ament_prefix_path` hook，手动补：`export AMENT_PREFIX_PATH="$HOME/ros2_ws/install/robot_test_demo:$AMENT_PREFIX_PATH"` |
| `libexec directory .../lib/robot_test_demo does not exist` | 该机把入口脚本装到了 `bin/`：`cp ~/ros2_ws/install/robot_test_demo/bin/status_publisher ~/ros2_ws/install/robot_test_demo/lib/robot_test_demo/status_publisher && chmod +x ...` |
| launch_test 的 `seq` 断言失败（如 `[662, 1, 2]`） | 话题上还有**上一个没杀干净**的发布者。`pkill -f status_publisher` 后再跑（这是测试真抓到的一次真实问题） |

上面两条环境补齐在测试机上写成了 `~/ros2_ws/env.sh`，之后新终端 `source ~/ros2_ws/env.sh` 即可。

## 已知边界（它不是用来测机器人的）

- 状态机是**演示用纯逻辑**，没有接进真实机器人控制器（`deepseek_all_controller.py`）；
- `/mission/status` 是演示节点自己发的数据，**不是**主项目看板上的真实状态；
- 与真实项目主看板话题重名，**不要同时运行**；
- 它不测导航、避障、IK、抓取等真实能力。

它证明的是**测试方法**：逻辑与运行时分离，单元用 pytest 秒级跑，节点行为用
launch_testing 真起进程验证——而这套方法可以照搬到真实项目上。

## License

[MIT](LICENSE)
