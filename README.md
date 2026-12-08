# Robot Basics — ROS 2 & C++

A ROS 2 Jazzy project exploring robot communication, event-driven programming, runtime configuration and simulated robot health monitoring using C++ and `rclcpp`.

## Objectives

- Understand ROS 2 inter-node communication.
- Implement timer-driven publishers and subscriber callbacks.
- Modify node behavior through runtime parameters.
- Implement state-dependent robot health monitoring.
- Understand ROS 2 node lifecycle and resource management.

## License

This project is licensed under the MIT License.
See the [LICENSE](LICENSE) file for details.

## System Architecture

```mermaid
flowchart LR
    A[Robot Publisher] -->|robot_status| B[Robot Subscriber]
    C[Health Publisher] -->|robot_health/battery_percentage| D[Health Monitor]
    E[status_message parameter] -.-> A
    F[low_battery_threshold parameter] -.-> D
```

## Node Specifications

| Node | Function |
|---|---|
| `robot_publisher` | Publishes configurable robot status messages every second. |
| `robot_subscriber` | Receives and logs robot status messages. |
| `health_publisher` | Simulates battery discharge from 100% to 0%. |
| `health_monitor` | Detects low-battery conditions and recovery using a configurable threshold. |

## Communication Interfaces

| Topic | Message Type | Frequency |
|---|---|---|
| `/robot_status` | `std_msgs/msg/String` | 1 Hz nominal |
| `/robot_health/battery_percentage` | `std_msgs/msg/Float32` | 1 Hz nominal |

Both communication interfaces use a configured queue depth of 10.

## Runtime Parameters

| Node | Parameter | Type | Default |
|---|---|---|---|
| Robot Publisher | `status_message` | String | Robot is operational |
| Health Monitor | `low_battery_threshold` | Double | 20.0 |

## Battery Monitoring Logic

```mermaid
stateDiagram-v2
    [*] --> Normal
    Normal --> LowBattery: Battery <= threshold
    LowBattery --> Normal: Battery > threshold
```

The monitor maintains an internal Boolean state to prevent repeated low-battery warnings. Recovery is reported when a subsequent battery reading exceeds the configured threshold.

The battery readings are simulated rather than obtained from physical hardware.

## Requirements

- Ubuntu 24.04 LTS
- ROS 2 Jazzy
- C++ compiler
- CMake
- ament_cmake
- colcon
- rclcpp
- std_msgs

## Installation and Build

```bash
source /opt/ros/jazzy/setup.bash

mkdir -p ~/robot_ws/src
cd ~/robot_ws/src

git clone https://github.com/mr-zameerroshan/robot_basics.git

cd ~/robot_ws

rosdep install --from-paths src --ignore-src -r -y

colcon build --packages-select robot_basics

source install/setup.bash
```

## Running the Nodes

Source the workspace in each terminal before running a node.

### Robot Status Communication

Terminal 1:

```bash
ros2 run robot_basics robot_publisher
```

Terminal 2:

```bash
ros2 run robot_basics robot_subscriber
```

Modify the published message at runtime:

```bash
ros2 param set /robot_publisher status_message "Robot is navigating"
```

### Battery Health Monitoring

Terminal 1:

```bash
ros2 run robot_basics health_publisher
```

Terminal 2:

```bash
ros2 run robot_basics health_monitor
```

Trigger a low-battery warning:

```bash
ros2 param set /health_monitor low_battery_threshold 100.0
```

Test recovery while the battery level remains above 10%:

```bash
ros2 param set /health_monitor low_battery_threshold 10.0
```

## ROS 2 Graph Inspection

```bash
ros2 node list
ros2 topic list
ros2 topic info /robot_status -v
ros2 topic hz /robot_status
ros2 run rqt_graph rqt_graph
```

## Runtime Verification

## Automated Integration Testing

The repository includes an automated verification tool that launches the ROS 2 nodes, tests inter-node communication, modifies runtime parameters, evaluates battery-monitoring behavior and records execution evidence.

### Running the Tests

Build the package and source the workspace before executing the verification tool from the repository root.

```bash
python3 tools/verify_nodes.py --output assets/evidence
```

Use an empty output directory for subsequent test runs.

### Verification Results

Environment: ROS 2 Jazzy, Ubuntu 24.04 LTS, WSL2.

| Test | Result |
|---|---|
| Repeated default status messages received | PASS |
| Runtime status parameter propagation | PASS |
| Normal battery monitoring | PASS |
| Repeated battery publication | PASS |
| Correct initial battery level and discharge sequence | PASS |
| Low-battery warning detection | PASS |
| Continued publication during low-battery state | PASS |
| Duplicate warning suppression | PASS |
| Battery recovery detection | PASS |
| Repeated low-battery transition | PASS |

**Overall result: 10/10 tests passed.**

### Verification Resources

- [Automated verification script](tools/verify_nodes.py)
- [Test results](assets/evidence/summary.txt)
- [Runtime execution evidence](assets/evidence/)

## ROS 2 Communication Graph

The following graph was exported from `rqt_graph` while all four nodes were running.

![ROS 2 Communication Graph](assets/screenshots/ros_graph.png)

## Scope and Limitations

Battery readings are simulated rather than obtained from physical hardware. The automated integration tests verify communication and state-transition behavior but do not constitute exhaustive testing or safety-critical validation.

## Project Structure

```text
robot_basics/
├── CMakeLists.txt
├── package.xml
├── README.md
├── .gitignore
└── src/
    ├── publisher.cpp
    ├── subscriber.cpp
    ├── health_publisher.cpp
    └── health_monitor.cpp
```

## Scope and Limitations

This project is an educational implementation of ROS 2 middleware fundamentals. Battery behavior is simulated, and the monitoring logic is not intended for safety-critical hardware deployment.

Runtime verification was performed manually; automated integration tests have not yet been implemented.
