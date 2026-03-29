cmake_minimum_required(VERSION 3.0.2)
project(sitl_manager)

find_package(catkin REQUIRED COMPONENTS
  rospy
)

catkin_package(
  CATKIN_DEPENDS rospy
)

include_directories(
  ${catkin_INCLUDE_DIRS}
)

catkin_install_python(PROGRAMS
  scripts/sitl_manager.py
  DESTINATION ${CATKIN_PACKAGE_BIN_DESTINATION}
)