# ros2_ur5_gz_control

ROS 2 Humble 下用 `gz_ros2_control` + `joint_trajectory_controller` 在 Gazebo（Ignition Fortress）中驱动 UR5 机械臂的示例包 `ur_gz_demo`。

## 目录结构

```
ur_gz_demo/
├── CMakeLists.txt
├── package.xml
├── config/
│   └── ur_jtc.yaml              # controller_manager 与 joint_trajectory_controller 配置
└── launch/
    └── ur_gz_control.launch.py  # xacro 生成 URDF -> robot_state_publisher -> Gazebo -> 加载控制器
```

## 依赖（Ubuntu 22.04 / ROS 2 Humble）

```bash
sudo apt install ros-humble-ros2-control ros-humble-ros2-controllers \
  ros-humble-ros-gz ros-humble-gz-ros2-control ignition-fortress \
  ros-humble-ur-description
```

## 编译与运行

把 `ur_gz_demo` 放入工作空间 `src/`：

```bash
cd ~/ws02_tools
colcon build --packages-select ur_gz_demo
source install/setup.bash
```

启动仿真（WSL2 下 Gazebo GUI 需软件渲染，否则 Ogre 报 `GL3PlusTextureGpu::copyTo` 崩溃）：

```bash
export LIBGL_ALWAYS_SOFTWARE=1
ros2 launch ur_gz_demo ur_gz_control.launch.py
# 可选参数：ur_type:=ur5 | gazebo_gui:=false（无界面）| world_file:=empty.sdf
```

启动后应看到 `joint_state_broadcaster` 与 `joint_trajectory_controller` 均为 active：

```bash
ros2 control list_controllers
```

## 命令行发送关节轨迹

话题方式（fire-and-forget，不检查是否满足约束）：

```bash
ros2 topic pub --once /joint_trajectory_controller/joint_trajectory \
  trajectory_msgs/msg/JointTrajectory \
  "{joint_names: ['shoulder_pan_joint','shoulder_lift_joint','elbow_joint','wrist_1_joint','wrist_2_joint','wrist_3_joint'],
    points: [{positions: [0.6, -1.2, 0.4, -1.3, 0.3, 0.0],
              time_from_start: {sec: 4, nanosec: 0}}]}"
```

随后读取反馈：

```bash
ros2 topic echo /joint_states --once
```

## YAML 说明（config/ur_jtc.yaml）

- `controller_manager.ros__parameters.update_rate`：控制循环频率（Hz）。
- `controller_manager.ros__parameters.<控制器名>.type`：控制器名到插件类的映射。
- `<控制器名>.ros__parameters.joints`：受控关节，顺序与 `JointTrajectory.positions` 一致，名称必须与 URDF 中 `ros2_control` 段一致。
- `command_interfaces` / `state_interfaces`：命令与反馈接口，必须与 URDF 中声明的接口对应。
- `state_publish_rate`：`/joint_trajectory_controller/state` 发布频率。
- `action_monitor_rate`：`follow_joint_trajectory` 动作进度监控频率。
- `allow_partial_joints_goal`：是否允许只给部分关节的目标。
- `constraints`：轨迹中止条件（`stopped_velocity_tolerance`、`goal_time`、各关节 `trajectory` / `goal` 位置容差）。
