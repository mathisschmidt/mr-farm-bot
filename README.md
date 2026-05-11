# mr-farm-bot

An autonomous robot designed to assist in micro-farm environments — handling repetitive tasks like navigation between rows, obstacle avoidance, and sensor data collection so farmers can focus on higher-value work.

## Architecture

```mermaid
graph TD
    subgraph Docker ["core/ — ROS2 (Docker)"]
        motor["motor_node\ncmd_vel"]
        ultrasonic["ultrasonic_node\nultrasonic_distance"]
        nav["navigation_node"]
        bridge["rosbridge_server\n:9090"]

        ultrasonic -->|distance| nav
        nav -->|cmd_vel| motor
        motor --- bridge
        ultrasonic --- bridge
        nav --- bridge
    end

    subgraph Dashboard ["tool/ — Web Dashboard"]
        ui["NiceGUI\nlocalhost:8080"]
    end

    bridge <-->|WebSocket| ui
```

## Project layout

- **`core/`** — ROS2 Humble nodes running in Docker. Handles all robot logic: motor control, ultrasonic sensing, and navigation. No physical hardware required thanks to mock mode.

- **`tool/`** — Browser-based dashboard built with NiceGUI. Connects to the ROS2 core via WebSocket (rosbridge) to monitor live topics, stream messages, and publish commands — no ROS installation needed on the host.

## Quick start

**Start the robot core:**
```bash
cd core
docker compose up --build
```

**Start the dashboard:**
```bash
cd tool
uv run python -m ros2_dashboard.main
```

Open [http://localhost:8080](http://localhost:8080), click **Connect**.