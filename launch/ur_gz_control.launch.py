# UR5 机械臂 Gazebo (Ignition Fortress) + ros2_control 关节轨迹控制演示
# 流程：xacro 生成 URDF（内部含 gz_ros2_control 插件） -> robot_state_publisher -> Gazebo 生成模型
#       -> 依次加载 joint_state_broadcaster 与 joint_trajectory_controller

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, RegisterEventHandler
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, FindExecutable, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    # ---------------- 可配置的 launch 参数 ----------------
    ur_type = LaunchConfiguration('ur_type')            # 机械臂型号，如 ur5、ur5e
    gazebo_gui = LaunchConfiguration('gazebo_gui')      # true 启动 Gazebo 界面；false 只启动服务端（无界面）
    world_file = LaunchConfiguration('world_file')      # Gazebo 世界文件，默认空世界 empty.sdf

    # 控制器 YAML：既给 gz_ros2_control 插件读 controller_manager 参数，也给控制器 spawner 传参
    controllers_file = PathJoinSubstitution(
        [FindPackageShare('ur_gz_demo'), 'config', 'ur_jtc.yaml']
    )

    # ---------------- 生成机器人描述 ----------------
    # sim_ignition:=true 让 ur.urdf.xacro 加入 gz_ros2_control 的硬件插件段，并写入控制器 YAML 路径
    robot_description_content = Command(
        [
            PathJoinSubstitution([FindExecutable(name='xacro')]),
            ' ',
            PathJoinSubstitution(
                [FindPackageShare('ur_description'), 'urdf', 'ur.urdf.xacro']
            ),
            ' name:=ur',
            ' ur_type:=', ur_type,
            ' sim_ignition:=true',
            ' simulation_controllers:=', controllers_file,
        ]
    )
    robot_description = {
        'robot_description': ParameterValue(robot_description_content, value_type=str)
    }

    # ---------------- 各节点 ----------------
    # 读取 robot_description，发布整机 TF 与关节状态
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='both',
        parameters=[{'use_sim_time': True}, robot_description],
    )

    # 启动 Gazebo：带界面 / 无界面（-s 表示只跑服务端）
    gz_launch_gui = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [FindPackageShare('ros_gz_sim'), '/launch/gz_sim.launch.py']
        ),
        launch_arguments={'gz_args': ['-r -v 2 ', world_file]}.items(),
        condition=IfCondition(gazebo_gui),
    )
    gz_launch_headless = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            [FindPackageShare('ros_gz_sim'), '/launch/gz_sim.launch.py']
        ),
        launch_arguments={'gz_args': ['-s -r -v 2 ', world_file]}.items(),
        condition=UnlessCondition(gazebo_gui),
    )

    # 把 robot_description 中的模型生成（spawn）到 Gazebo 世界里
    gz_spawn_entity = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=['-topic', 'robot_description', '-name', 'ur', '-allow_renaming', 'true'],
    )

    # 把 Gazebo 的 /clock 时钟桥接到 ROS 2，供 use_sim_time 使用
    clock_bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        output='screen',
    )

    # 依次加载并激活两个控制器
    joint_state_broadcaster_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster', '-c', '/controller_manager'],
    )
    joint_trajectory_controller_spawner = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'joint_trajectory_controller',
            '-c',
            '/controller_manager',
            '--param-file',
            controllers_file,
        ],
    )

    return LaunchDescription(
        [
            DeclareLaunchArgument('ur_type', default_value='ur5', description='UR 机械臂型号'),
            DeclareLaunchArgument(
                'gazebo_gui', default_value='true', description='是否启动 Gazebo 图形界面'
            ),
            DeclareLaunchArgument(
                'world_file', default_value='empty.sdf', description='Gazebo 世界文件'
            ),
            robot_state_publisher_node,
            gz_launch_gui,
            gz_launch_headless,
            clock_bridge,
            gz_spawn_entity,
            # 模型生成完成后加载 joint_state_broadcaster
            RegisterEventHandler(
                OnProcessExit(
                    target_action=gz_spawn_entity,
                    on_exit=[joint_state_broadcaster_spawner],
                )
            ),
            # 关节状态广播器启动后再加载 joint_trajectory_controller
            RegisterEventHandler(
                OnProcessExit(
                    target_action=joint_state_broadcaster_spawner,
                    on_exit=[joint_trajectory_controller_spawner],
                )
            ),
        ]
    )
