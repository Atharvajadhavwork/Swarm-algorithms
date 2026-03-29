cmake_minimum_required(VERSION 3.0.2)
project(shared)

find_package(catkin REQUIRED)

catkin_package()

# Install launch files so they are available after build
install(DIRECTORY launch/
  DESTINATION ${CATKIN_PACKAGE_SHARE_DESTINATION}/launch
)
