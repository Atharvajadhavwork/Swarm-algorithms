cmake_minimum_required(VERSION 3.0.2)
project(drone4_safe_drone)

find_package(catkin REQUIRED COMPONENTS
  rospy
  std_msgs
  geometry_msgs
)

catkin_package(
  CATKIN_DEPENDS rospy std_msgs geometry_msgs
)

include_directories(
  ${catkin_INCLUDE_DIRS}
)

catkin_install_python(PROGRAMS
  scripts/drone4_node.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)

