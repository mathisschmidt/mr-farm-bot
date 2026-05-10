# ROS2 Bridge Dashboard

A web-based dashboard for monitoring ROS2 topics in real time, built with [NiceGUI](https://nicegui.io) and [roslibpy](https://github.com/gramaziokohler/roslibpy).

## Features

- **Connect** to any rosbridge WebSocket server
- **Browse** all live topics from the ROS graph (ROSAPI tab)
- **Subscribe** to any topic with one click — messages stream in real time
- **Multi-topic** — subscribe to several topics simultaneously, switch between them
- **Pause / clear** the message log without unsubscribing
- **Settings dialog** — configure the WebSocket URL and manage subscriptions

## Requirements

- Python 3.13+
- [`uv`](https://github.com/astral-sh/uv) package manager
- A running rosbridge server (e.g. from `core/docker-compose.yml`)

## Quick start

```bash
# Install dependencies
uv sync

# Run the dashboard (served at http://localhost:8080)
uv run python -m ros2_dashboard.main
```

Start the ROS2 core separately:

```bash
cd ../core
docker compose up --build   # starts motor_node, ultrasonic_node, rosbridge:9090
```

Then open the dashboard, click **Connect**, and the ROSAPI tab populates with all available topics.

## Usage

1. **Connect** — click the Connect button (uses `localhost:9090` by default).
2. **Browse topics** — open the **ROSAPI** tab in the left sidebar; all live ROS topics are listed.
3. **Subscribe** — click the `+` button next to a topic; it moves to the **TOPICS** tab.
4. **View messages** — click any subscribed topic; messages stream in the right panel.
5. **Pause / clear** — use the toolbar buttons above the message log.
6. **Settings** — click the ⚙ icon to change the WebSocket URL or remove subscriptions.

## Running tests

```bash
uv sync --group dev
uv run pytest
```

Tests are split into two files:

| File | What it tests |
|---|---|
| `tests/test_app_state.py` | Pure-Python unit tests for `AppState` / `SubscribeTopic` logic — no ROS or browser needed |
| `tests/test_dashboard.py` | NiceGUI `User` fixture tests — verifies the page renders correctly and key UI elements are present |

## Project structure

```
src/ros2_dashboard/
  app_state.py       # AppState dataclass — all shared state + ROS connection logic
  main.py            # Page layout and entry point
  left_sidebar.py    # TOPICS / ROSAPI tabs
  message_panel.py   # Streaming message log for the active topic
  settings_dialog.py # URL + subscription management dialog

src/scripts/
  restart-core.sh    # Start any stopped Docker containers from ../core

tests/
  conftest.py
  test_app_state.py
  test_dashboard.py
```

## Architecture notes

`AppState` is the central state store. UI components register `@ui.refreshable` methods on `AppState`'s listener lists (`topics_listener`, `subscribed_topics_listener`, `active_topic_listener`). When state changes, the relevant component is re-rendered automatically.

The rosbridge WebSocket runs on a background thread (roslibpy). Async bridging uses `asyncio.get_running_loop().create_future()` and `loop.call_soon_threadsafe()`. The blocking `Ros.run()` call is offloaded with `loop.run_in_executor()` so it does not block the NiceGUI event loop.
