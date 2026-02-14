cmake_minimum_required(VERSION 3.8)
project(rover_description)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

# find dependencies
find_package(ament_cmake REQUIRED)
# uncomment the following section in order to fill in
# further dependencies manually.
# find_package(<dependency> REQUIRED)

install(
  PROGRAMS
    scripts/teleop.py
    scripts/cmd_vel_relay.py
    scripts/aruco_detection.py
    scripts/aruco_detection1.py
    scripts/aruco_detection2.py
    scripts/spiral_search.py
    scripts/mission_initializer.py
    scripts/mallet_detection.py
    scripts/mallet_detection1.py
    scripts/mallet_detection2.py
    scripts/spiral_search_od.py
    scripts/rockpick_detection.py
    scripts/rockpick_detection1.py
    scripts/rockpick_detection2.py
    scripts/bottle_detection.py
    scripts/bottle_detection1.py
    scripts/bottle_detection2.py
    scripts/spiral_search_alone.py
    scripts/gnss_final.py
    scripts/pointcloud_relay.py
  DESTINATION lib/${PROJECT_NAME}
)

install(
  DIRECTORY launch urdf meshes config worlds scripts maps models rviz od_models
  DESTINATION share/${PROJECT_NAME}
)


if(BUILD_TESTING)
  find_package(ament_lint_auto REQUIRED)
  # the following line skips the linter which checks for copyrights
  # comment the line when a copyright and license is added to all source files
  set(ament_cmake_copyright_FOUND TRUE)
  # the following line skips cpplint (only works in a git repo)
  # comment the line when this package is in a git repo and when
  # a copyright and license is added to all source files
  set(ament_cmake_cpplint_FOUND TRUE)
  ament_lint_auto_find_test_dependencies()
endif()

ament_package()
