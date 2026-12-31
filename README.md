# 髋行智控 · 步态控制系统

基于 **ROS 2 Humble、Python、SocketCAN 和 BLE** 的髋关节助力控制工作区，负责连接双侧 RS02 电机与大腿 IMU，完成步态相位估计、助力力矩生成、手机指令处理和运行数据记录。

本项目面向外骨骼系统的开发与实验联调，可与 `mobile` 手机端、`rokid` 眼镜端配合使用。

## 系统组成

```mermaid
flowchart LR
    IMU[左右大腿 IMU] -->|CAN / 按配置接入| Control[步态控制系统]
    Phone[mobile 手机端] <-->|BLE| Control
    Control <-->|SocketCAN| Motors[左右 RS02 电机]
    Glasses[rokid 眼镜端] <-->|Rokid CXR| Phone
    Control --> Logs[步态 CSV 与终端日志]
```

| 项目 | 职责 |
| --- | --- |
| **gait_control_ws（本项目）** | 传感器接入、步态分析、双侧电机控制、状态回传 |
| mobile | 设备连接、助力参数配置、实时曲线、多传感器数据采集 |
| rokid | 眼镜端启停交互、场景识别结果展示 |

## 主要功能

- **双侧电机控制**：通过 SocketCAN 使用 RS02 私有 CAN 运控协议，处理电机使能、反馈、力矩指令及停止操作。
- **IMU 相位估计**：默认接入 MI1 有线 CAN 大腿 IMU，保留 SEN0694 I²C 等相位源实现，支持按部署环境配置。
- **多种运动模式**：提供平地行走、上下坡、骑行、上下楼梯以及单侧 IMU 测试模式。
- **助力曲线调整**：支持配置屈曲与伸展阶段、峰值力矩、相位偏置、摆动阈值等参数。
- **手机端 BLE 控制**：支持模式切换、参数更新、助力启停、紧急停止、状态查询及实时曲线数据传输。
- **运行数据记录**：输出双侧角度、角速度、相位、助力力矩和使能状态，便于离线分析。
- **部署与诊断脚本**：提供 ROS 环境设置、CAN 初始化、系统启动和健康检查入口。

## 运行环境

| 项目 | 要求或当前默认配置 |
| --- | --- |
| 操作系统 | 支持 SocketCAN、BlueZ 和 D-Bus 的 Linux，建议 Ubuntu 22.04 |
| ROS | ROS 2 Humble，使用 `ament_python` / `colcon` 构建 |
| Python | 建议使用 ROS 2 Humble 对应的 Python 3.10 |
| 主控硬件 | 具备 CAN 与蓝牙能力的 Linux 主控，代码包含面向 RDK X5 的部署逻辑 |
| 电机 | 双侧 RS02，左侧 CAN ID 为 `1`，右侧为 `2` |
| CAN | 默认接口 `can0`，波特率 `1000000` bit/s |
| IMU | 默认 MI1 CAN 大腿 IMU，接入参数需与实际设备配置一致 |
| 手机 | 安装配套 `mobile` 应用，用于 BLE 控制与状态查看 |

电机协议细节见 [RS02 通信协议核对记录](RS02通信协议核对.md)。

## 快速开始

以下命令在已安装 ROS 2 Humble 的 Linux 主控上执行，工作目录为本仓库根目录。

### 1. 安装依赖

```bash
sudo apt update
sudo apt install -y \
  python3-colcon-common-extensions python3-pip python3-venv \
  can-utils bluez bluetooth bluez-tools rfkill \
  dbus python3-dbus python3-gi gir1.2-glib-2.0 \
  libdbus-1-dev libglib2.0-dev libcairo2-dev pkg-config python3-dev

source /opt/ros/humble/setup.bash
python3 -m venv --system-site-packages .venv
touch .venv/COLCON_IGNORE
source .venv/bin/activate
python -m pip install -r requirements.txt
```

`rclpy`、`std_msgs`、`sensor_msgs`、`geometry_msgs` 等 ROS 依赖由 ROS 安装环境提供。蓝牙服务还依赖系统 BlueZ、D-Bus 与 GObject，不能只安装 Python 包。

### 2. 构建工作区

```bash
export GAIT_WORKSPACE="$PWD"
export GAIT_PYTHON_BIN="$PWD/.venv/bin/python"

colcon build --symlink-install --packages-select gait_control_system
source install/setup.bash
chmod +x start_system.sh setup_can.sh health_check.sh
```

### 3. 启动系统

**当前代码默认在启动后尝试自动进入平地行走并开启助力，不等待手机连接。** 首次联调可关闭自动助力启动，确认电机 ID、IMU 数据与机械状态后再由手机端操作：

```bash
export GAIT_BOOT_AUTO_START=0
./start_system.sh
```

启动脚本会配置 CAN、准备蓝牙环境并启动控制进程，相关系统操作可能需要 `sudo` 权限。脚本默认还会清理历史蓝牙配对记录，并可能调整 `bluetoothd` 的服务配置；如需保留配对记录，可在启动前设置 `GAIT_BT_FORGET_BONDED=0`。

在手机端打开外骨骼系统入口，扫描并连接 `GaitControl`，随后查看状态、选择模式和调整助力参数。结束运行时可在手机端停止助力，再在主控终端按 `Ctrl+C` 退出。

仓库也提供 [ROS 2 launch 入口](src/gait_control_system/launch/gait_control_launch.py)，但它与一键启动脚本的蓝牙准备、日志及环境处理流程不同，首次部署建议使用上述脚本。

## 常用配置

通过启动前设置环境变量覆盖默认值：

| 环境变量 | 默认值 | 说明 |
| --- | --- | --- |
| `GAIT_WORKSPACE` | 启动脚本所在目录 | 工作区与日志根目录 |
| `GAIT_PYTHON_BIN` | `/usr/bin/python3` | 控制进程使用的 Python；虚拟环境部署时需显式指定 |
| `GAIT_CAN_INTERFACE` | `can0` | 电机 CAN 接口 |
| `GAIT_CAN_BITRATE` | `1000000` | CAN 波特率 |
| `GAIT_IMU_PHASE_SOURCE` | `mi1_can` | 有线 IMU 相位源；也可配置 `sen0694_i2c` |
| `GAIT_IMU_PHASE_CAN_INTERFACE` | 与电机 CAN 接口一致 | MI1 CAN IMU 使用的接口 |
| `GAIT_BOOT_DEFAULT_MODE` | `imu_phase` | 启动时的默认运动模式 |
| `GAIT_BOOT_AUTO_START` | `1` | 是否在启动后尝试自动开启助力 |
| `GAIT_BT_ENABLE` | `1` | 是否启用手机 BLE 服务 |
| `GAIT_BT_NAME` | `GaitControl` | BLE 服务名称 |
| `GAIT_BT_FORGET_BONDED` | `1` | 启动脚本是否清理历史蓝牙配对记录 |

运动模式默认参数位于 [motion_mode_defaults.py](src/gait_control_system/gait_control_system/motion_mode_defaults.py)，电机协议常量位于 [gait_constants.py](src/gait_control_system/gait_control_system/gait_constants.py)。仓库中的 [gait_parameters.yaml](src/gait_control_system/config/gait_parameters.yaml) 保留了 ROS 参数配置，但当前一键启动流程并未自动加载该文件。

## 数据与诊断

| 输出 | 默认位置 | 内容 |
| --- | --- | --- |
| 步态 CSV | `gait_logs/gait_data_时间戳.csv` | 双侧角度、角速度、相位、助力力矩及运行状态 |
| 终端日志 | `runtime_logs/gait_runtime_时间戳.log` | 启动过程、设备状态与运行信息 |
| 最近一次日志 | `runtime_logs/latest.log` | 指向最近一次运行日志 |

常用检查命令：

```bash
source ./setup_env.sh
./health_check.sh
ip -details link show can0
bluetoothctl show
ros2 node list
```

离线分析脚本包括 [电机角度分析](analyze_motor_angles.py)、[角度差频率分析](analyze_angle_diff_frequency.py) 和 [交互式步态曲线](interactive_gait_zoom.py)。这些分析工具使用 Pandas / Matplotlib，部分分析依赖 SciPy，可按需安装：

```bash
python -m pip install pandas scipy
python interactive_gait_zoom.py gait_logs/gait_data_时间戳.csv
```

## 目录结构

```text
gait_control_ws/
├── src/gait_control_system/
│   ├── gait_control_system/
│   │   ├── last3_optimized.py          # 主控制入口
│   │   ├── real_time_gait_analysis.py  # 步态分析与助力生成
│   │   ├── motor_controller.py         # 电机控制
│   │   ├── bluetooth_server.py         # 手机端 BLE 服务
│   │   ├── mi1_imu_phase_source.py     # MI1 CAN IMU 接入
│   │   ├── motion_mode_defaults.py     # 运动模式默认参数
│   │   └── model/                     # 相位与运动检测模型资源
│   ├── launch/                        # ROS 2 启动文件
│   ├── config/                        # 参数配置
│   └── test/                          # 协议与控制行为测试
├── start_system.sh                    # 一键启动
├── setup_env.sh                       # ROS 环境设置
├── setup_can.sh                       # CAN 配置
├── health_check.sh                    # 健康检查
└── requirements.txt                   # Python 依赖
```
