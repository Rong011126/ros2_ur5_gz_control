cmake_minimum_required(VERSION 3.8)
project(ur_gz_demo)

find_package(ament_cmake REQUIRED)

# 本包只包含配置与 launch 文件，安装到 share/ur_gz_demo 下供 FindPackageShare 查找
install(DIRECTORY config launch
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
