#!/bin/bash
# Setup script for Mars Rover Ros2 Workspace
# This script configures the environment for simulation and navigation

# ROS 2 Humble
source /opt/ros/humble/setup.bash
echo "✓ Sourced ROS 2 Humble"

# This workspace (auto-detect path — setup.sh lives in src/, workspace is one level up)
WORKSPACE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Check if workspace is built
if [ ! -d "${WORKSPACE_DIR}/install" ]; then
    echo "⚠ Workspace not built yet. Run: cd ${WORKSPACE_DIR} && colcon build"
    return 1
fi

# Source this workspace
source "${WORKSPACE_DIR}/install/setup.bash"
echo "✓ Sourced workspace: ${WORKSPACE_DIR}"

# Gazebo configuration
export GZ_VERSION=harmonic

# Gazebo resource paths — needed for Gazebo to resolve:
#   package://rover_description/...  URIs in world/URDF files
#   Model meshes and textures (including relative paths in DAE files)
export GZ_SIM_RESOURCE_PATH="\
${WORKSPACE_DIR}/install/rover_description/share:\
${WORKSPACE_DIR}/src/rover_description:\
${WORKSPACE_DIR}/install/rover_description/share/rover_description:\
${WORKSPACE_DIR}/install/rover_description/share/rover_description/models:\
${GZ_SIM_RESOURCE_PATH}"

# Helpful aliases
alias build='cd ${WORKSPACE_DIR} && colcon build && source install/setup.bash'
alias build_rover='cd ${WORKSPACE_DIR} && colcon build --packages-select rover_description && source install/setup.bash'

echo "═══════════════════════════════════════════════════════"
echo "✓ Mars Rover ROS2 Environment Configured"
echo "═══════════════════════════════════════════════════════"
echo "  Workspace:      ${WORKSPACE_DIR}"
echo "  ROS_DISTRO:     humble"
echo "  GZ_VERSION:     harmonic"
echo ""
echo "Quick Commands:"
echo "  build         - Build all packages"
echo "  build_rover   - Build only rover_description"
echo "═══════════════════════════════════════════════════════"