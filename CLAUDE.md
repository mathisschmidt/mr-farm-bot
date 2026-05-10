# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project layout

Two independent subprojects, each with its own `pyproject.toml` and virtual environment:

- `core/` — ROS2 Humble nodes (motor, camera, ultrasonic, navigation) that run inside Docker
- `tool/` — NiceGUI web dashboard (`ros2_dashboard`) that connects to rosbridge via WebSocket

The active working directory for the dashboard is `tool/`.

## Running the dashboard

```bash
cd tool
uv run python -m ros2_dashboard.main   # serves on http://localhost:8080
```

The dashboard connects to rosbridge at `localhost:9090` (configurable in the Settings dialog).

## Running the ROS2 core (Docker)

```bash
cd core
docker compose up --build
```

Starts `motor_node`, `ultrasonic_node`, and the `rosbridge` server (port 9090). Nodes default to `MOCK_HARDWARE=true` so no physical hardware is required.

There is also a helper script: `tool/src/scripts/restart-core.sh` — starts any stopped containers without rebuilding.

## Running tests

```bash
cd tool
uv run pytest              # all tests
uv run pytest tests/test_app_state.py   # unit tests only (fast, no UI)
uv run pytest tests/test_dashboard.py  # NiceGUI UI tests
```

`test_app_state.py` — pure Python, no ROS or NiceGUI server needed.
`test_dashboard.py` — uses the NiceGUI `User` fixture (in-process ASGI, no browser).

## Dashboard architecture

`AppState` (`app_state.py`) is the single source of truth. It owns:
- `client` — the `roslibpy.Ros` WebSocket connection
- `topics` — all topics discovered from the live ROS graph
- `_subscribed_topics` — topics the user chose to monitor; each wraps a `roslibpy.Topic` and a ring buffer of 200 `(datetime, msg)` tuples
- `_active_topic` — the subscribed topic whose messages are displayed in the right panel

State changes propagate via plain callback lists (`topics_listener`, `subscribed_topics_listener`, `active_topic_listener`). UI components register their `@ui.refreshable` methods on these lists in `__init__`, so NiceGUI re-renders only the affected subtree when state changes.

`roslibpy` callbacks arrive on a background thread; `AppState.connect()` and `update_topics()` bridge them to the asyncio event loop with `loop.create_future()` / `loop.call_soon_threadsafe()`. The blocking `Ros.run()` call is offloaded with `run_in_executor`.

UI components:
- `LeftSidebar` — two tabs: *TOPICS* (subscribed list, click to activate) and *ROSAPI* (all live topics with a `+` subscribe button each)
- `MessagePanel` — streams messages from the active topic via a 0.5 s `ui.timer`; supports pause/clear
- `SettingsDialog` — edits the WebSocket URL and manages topic subscriptions
- `main.py` — assembles the layout, wires Connect/Disconnect buttons to `AppState`

## Coding conventions for this project

- **Use NiceGUI elements and Tailwind CSS classes.** Avoid `ui.element("div")`, `.style()` method calls, and raw HTML. Use `ui.column()`, `ui.row()`, `ui.card()`, `ui.badge()`, etc. with `.classes("tailwind-class")`.
- **No inline styles** — use Tailwind arbitrary-value syntax (`text-[#00d4ff]`) for dynamic colors when needed.
- **Observer pattern** — UI components register callbacks on `AppState` listener lists. Never reach into another component's internals; update state through `AppState` methods and let listeners propagate.
- **Lambda closures in loops** — always capture the loop variable with a default argument: `lambda t=topic: ...` to avoid the classic closure bug.
