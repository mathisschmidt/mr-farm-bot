#!/usr/bin/env python3
"""
ROS2 Rosbridge WebSocket Dashboard
NiceGUI-based dashboard for monitoring and publishing ROS2 topics via rosbridge.
"""

import json
import asyncio
import logging
from datetime import datetime
from collections import deque
from typing import Optional

import websockets
from nicegui import ui, app

from utils.setup_logger import setup_logger

setup_logger()
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# State
# ─────────────────────────────────────────────────────────────────────────────

class AppState:
    def __init__(self):
        self.ws_url: str = "ws://localhost:9090"
        self.subscribed_topics: list[dict] = []  # [{name, type, color}]
        self.active_topic: Optional[str] = None
        self.messages: dict[str, deque] = {}     # topic -> deque of (ts, msg)
        self.ws: Optional[websockets.WebSocketClientProtocol] = None
        self.ws_connected: bool = False
        self.ws_task: Optional[asyncio.Task] = None

state = AppState()

TOPIC_COLORS = [
    "#00d4ff", "#ff6b35", "#a8ff78", "#f7971e",
    "#c471ed", "#12c2e9", "#f64f59", "#43e97b",
]

# ─────────────────────────────────────────────────────────────────────────────
# WebSocket / rosbridge logic
# ─────────────────────────────────────────────────────────────────────────────

async def ws_connect():
    """Connect to rosbridge and subscribe to all configured topics."""
    if state.ws_task and not state.ws_task.done():
        state.ws_task.cancel()

    state.ws_task = asyncio.create_task(_ws_loop())


async def _ws_loop():
    try:
        async with websockets.connect(state.ws_url) as ws:
            state.ws = ws
            state.ws_connected = True
            logger.info(f"Connected to {state.ws_url}")
            _refresh_status()

            # Subscribe to all topics
            for t in state.subscribed_topics:
                await _subscribe(ws, t["name"])

            # Listen
            async for raw in ws:
                try:
                    msg = json.loads(raw)
                    if msg.get("op") == "publish":
                        topic = msg.get("topic", "")
                        if topic in state.messages:
                            ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
                            state.messages[topic].appendleft((ts, msg.get("msg", {})))
                            if state.active_topic == topic:
                                _refresh_message_panel()
                except Exception:
                    pass
    except Exception as e:
        state.ws_connected = False
        state.ws = None
        logger.error(f"WebSocket error: {e}")
        _refresh_status()


async def _subscribe(ws, topic_name: str):
    payload = json.dumps({"op": "subscribe", "topic": topic_name})
    await ws.send(payload)


async def ws_publish(topic: str, msg_type: str, message: dict):
    if not state.ws or not state.ws_connected:
        ui.notify("Not connected to rosbridge", type="warning")
        return
    payload = json.dumps({
        "op": "publish",
        "topic": topic,
        "type": msg_type,
        "msg": message,
    })
    await state.ws.send(payload)
    ui.notify(f"Published to {topic}", type="positive")


async def ws_disconnect():
    if state.ws:
        await state.ws.close()
    state.ws_connected = False
    state.ws = None
    _refresh_status()
    ui.notify("Disconnected", type="info")


# ─────────────────────────────────────────────────────────────────────────────
# UI refresh helpers (called from async callbacks)
# ─────────────────────────────────────────────────────────────────────────────

_status_badge: Optional[ui.badge] = None
_message_container: Optional[ui.element] = None
_topic_list_container: Optional[ui.element] = None

def _refresh_status():
    if _status_badge:
        if state.ws_connected:
            _status_badge.props("color=positive")
            _status_badge.set_text("● CONNECTED")
        else:
            _status_badge.props("color=negative")
            _status_badge.set_text("● DISCONNECTED")

def _refresh_message_panel():
    if _message_container is None:
        return
    _message_container.clear()
    if not state.active_topic:
        with _message_container:
            ui.label("← Select a topic to view messages").classes("text-gray-500 italic mt-8 mx-auto")
        return

    msgs = state.messages.get(state.active_topic, deque())
    topic_info = next((t for t in state.subscribed_topics if t["name"] == state.active_topic), None)
    color = topic_info["color"] if topic_info else "#00d4ff"

    with _message_container:
        with ui.row().classes("items-center gap-2 mb-2 pb-2 border-b border-gray-700 w-full"):
            ui.label(state.active_topic).style(f"color:{color}; font-family:'JetBrains Mono',monospace; font-size:0.85rem;")
            ui.label(f"({len(msgs)} messages)").classes("text-gray-500 text-xs")

        if not msgs:
            ui.label("No messages yet…").classes("text-gray-500 italic mt-4")
        else:
            for ts, msg in msgs:
                with ui.card().classes("w-full bg-gray-800 border border-gray-700 rounded-lg mb-2 p-0"):
                    with ui.row().classes("items-center px-3 py-1 border-b border-gray-700"):
                        ui.label(ts).style("font-family:'JetBrains Mono',monospace; font-size:0.7rem; color:#6b7280;")
                    with ui.element("pre").classes("px-3 py-2 text-xs overflow-x-auto w-full").style(
                        "color:#e2e8f0; font-family:'JetBrains Mono',monospace; white-space:pre-wrap; word-break:break-all; margin:0;"
                    ):
                        ui.label(json.dumps(msg, indent=2))


def _refresh_topic_list():
    if _topic_list_container is None:
        return
    _topic_list_container.clear()
    with _topic_list_container:
        if not state.subscribed_topics:
            ui.label("No topics yet.\nUse ⚙ Settings to add topics.").classes(
                "text-gray-500 italic text-xs text-center mt-4 px-2"
            )
            return
        for t in state.subscribed_topics:
            _topic_row(t)


def _topic_row(t: dict):
    is_active = state.active_topic == t["name"]
    bg = "bg-gray-700" if is_active else "bg-transparent hover:bg-gray-800"

    with ui.element("div").classes(
        f"w-full flex items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-all {bg}"
    ).on("click", lambda _, topic=t: _select_topic(topic["name"])):
        ui.element("div").style(
            f"width:8px; height:8px; border-radius:50%; background:{t['color']}; flex-shrink:0;"
        )
        ui.label(t["name"]).style(
            f"font-family:'JetBrains Mono',monospace; font-size:0.72rem; "
            f"color:{'#f1f5f9' if is_active else '#94a3b8'}; word-break:break-all;"
        )


def _select_topic(name: str):
    state.active_topic = name
    _refresh_topic_list()
    _refresh_message_panel()


# ─────────────────────────────────────────────────────────────────────────────
# Settings dialog
# ─────────────────────────────────────────────────────────────────────────────

def open_settings():
    with ui.dialog() as dlg, ui.card().style(
        "background:#1e293b; border:1px solid #334155; border-radius:12px; width:520px; max-width:95vw; padding:24px;"
    ):
        ui.label("⚙  Settings").style(
            "font-size:1.1rem; font-weight:700; color:#f1f5f9; font-family:'JetBrains Mono',monospace; margin-bottom:16px;"
        )

        # ── WebSocket URL ──
        ui.label("WebSocket URL").classes("text-gray-400 text-xs mb-1")
        ws_input = ui.input(value=state.ws_url, placeholder="ws://localhost:9090").classes("w-full").style(
            "font-family:'JetBrains Mono',monospace; font-size:0.85rem;"
        )
        ws_input.props('outlined dense dark')

        ui.separator().style("margin:16px 0; background:#334155;")

        # ── Topic list ──
        ui.label("Subscribed Topics").classes("text-gray-400 text-xs mb-2")

        topics_container = ui.column().classes("gap-2 w-full")

        def render_topics():
            topics_container.clear()
            with topics_container:
                for i, t in enumerate(state.subscribed_topics):
                    color_idx = i % len(TOPIC_COLORS)
                    t["color"] = TOPIC_COLORS[color_idx]
                    with ui.row().classes("items-center gap-2 w-full"):
                        ui.element("div").style(
                            f"width:10px;height:10px;border-radius:50%;background:{t['color']};flex-shrink:0;"
                        )
                        ui.input(value=t["name"]).props("outlined dense dark").classes("flex-1").style(
                            "font-family:'JetBrains Mono',monospace; font-size:0.8rem;"
                        ).bind_value(t, "name")
                        ui.input(value=t.get("type", "")).props("outlined dense dark").classes("flex-1").style(
                            "font-family:'JetBrains Mono',monospace; font-size:0.8rem;"
                        ).props('placeholder="msg type (optional)"').bind_value(t, "type")

                        def remove(idx=i):
                            state.subscribed_topics.pop(idx)
                            render_topics()

                        ui.button(icon="close", on_click=remove).props("flat dense round").classes("text-gray-500")

        render_topics()

        def add_topic():
            color_idx = len(state.subscribed_topics) % len(TOPIC_COLORS)
            state.subscribed_topics.append({
                "name": "",
                "type": "",
                "color": TOPIC_COLORS[color_idx],
            })
            render_topics()

        ui.button("+ Add Topic", on_click=add_topic).props("flat dense").classes("text-blue-400 text-xs mt-1")

        ui.separator().style("margin:16px 0; background:#334155;")

        # ── Actions ──
        with ui.row().classes("justify-end gap-2 w-full"):
            ui.button("Cancel", on_click=dlg.close).props("flat").classes("text-gray-400")

            async def save_and_close():
                state.ws_url = ws_input.value
                # Init message queues for new topics
                for t in state.subscribed_topics:
                    if t["name"] and t["name"] not in state.messages:
                        state.messages[t["name"]] = deque(maxlen=200)
                # Remove queues for deleted topics
                current_names = {t["name"] for t in state.subscribed_topics}
                for k in list(state.messages.keys()):
                    if k not in current_names:
                        del state.messages[k]
                if state.active_topic not in current_names:
                    state.active_topic = None
                dlg.close()
                _refresh_topic_list()
                _refresh_message_panel()
                ui.notify("Settings saved", type="positive")

            ui.button("Save", on_click=save_and_close).props("unelevated").style(
                "background:#3b82f6; color:white; border-radius:8px;"
            )

    dlg.open()


# ─────────────────────────────────────────────────────────────────────────────
# Publish dialog
# ─────────────────────────────────────────────────────────────────────────────

def open_publish():
    with ui.dialog() as dlg, ui.card().style(
        "background:#1e293b; border:1px solid #334155; border-radius:12px; width:520px; max-width:95vw; padding:24px;"
    ):
        ui.label("📤  Publish Message").style(
            "font-size:1.1rem; font-weight:700; color:#f1f5f9; font-family:'JetBrains Mono',monospace; margin-bottom:16px;"
        )

        ui.label("Topic").classes("text-gray-400 text-xs mb-1")
        # Populate with known topics or allow free input
        topic_options = [t["name"] for t in state.subscribed_topics if t["name"]]
        if topic_options:
            pub_topic = ui.select(
                options=topic_options,
                value=topic_options[0],
                with_input=True,
                new_value_mode="add-unique",
            ).props("outlined dense dark").classes("w-full mb-3").style(
                "font-family:'JetBrains Mono',monospace;"
            )
        else:
            pub_topic = ui.input(placeholder="/cmd_vel").props("outlined dense dark").classes("w-full mb-3").style(
                "font-family:'JetBrains Mono',monospace; font-size:0.85rem;"
            )

        ui.label("Message Type").classes("text-gray-400 text-xs mb-1")
        pub_type = ui.input(
            placeholder="geometry_msgs/Twist",
            value=""
        ).props("outlined dense dark").classes("w-full mb-3").style(
            "font-family:'JetBrains Mono',monospace; font-size:0.85rem;"
        )

        ui.label("Message (JSON)").classes("text-gray-400 text-xs mb-1")
        default_json = json.dumps({
            "linear": {"x": 0.0, "y": 0.0, "z": 0.0},
            "angular": {"x": 0.0, "y": 0.0, "z": 0.0}
        }, indent=2)
        pub_body = ui.textarea(value=default_json).props("outlined dark").classes("w-full").style(
            "font-family:'JetBrains Mono',monospace; font-size:0.8rem;"
        )

        error_label = ui.label("").classes("text-red-400 text-xs mt-1")

        with ui.row().classes("justify-end gap-2 w-full mt-3"):
            ui.button("Cancel", on_click=dlg.close).props("flat").classes("text-gray-400")

            async def do_publish():
                error_label.set_text("")
                try:
                    msg_dict = json.loads(pub_body.value)
                except json.JSONDecodeError as e:
                    error_label.set_text(f"Invalid JSON: {e}")
                    return
                topic_val = pub_topic.value if hasattr(pub_topic, "value") else pub_topic.value
                await ws_publish(topic_val, pub_type.value, msg_dict)
                dlg.close()

            ui.button("Publish", on_click=do_publish).props("unelevated").style(
                "background:#10b981; color:white; border-radius:8px;"
            )

    dlg.open()


# ─────────────────────────────────────────────────────────────────────────────
# Main UI
# ─────────────────────────────────────────────────────────────────────────────

@ui.page("/")
def main_page():
    global _status_badge, _message_container, _topic_list_container

    # ── Google Fonts + global styles ──
    ui.add_head_html("""
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
      body { background:#0f172a !important; }
      .q-page { background:#0f172a !important; }
      ::-webkit-scrollbar { width:6px; height:6px; }
      ::-webkit-scrollbar-track { background:#1e293b; }
      ::-webkit-scrollbar-thumb { background:#475569; border-radius:3px; }
      .nicegui-content { padding:0 !important; }
    </style>
    """)

    with ui.element("div").style(
        "display:flex; flex-direction:column; height:100vh; background:#0f172a; color:#e2e8f0;"
        "font-family:'Space Grotesk',sans-serif; overflow:hidden;"
    ):
        # ── Top bar ──
        with ui.element("div").style(
            "display:flex; align-items:center; justify-content:space-between; "
            "padding:10px 20px; background:#0f172a; border-bottom:1px solid #1e293b; flex-shrink:0;"
        ):
            with ui.row().classes("items-center gap-3"):
                ui.element("div").style(
                    "width:28px;height:28px;background:linear-gradient(135deg,#3b82f6,#06b6d4);"
                    "border-radius:6px;display:flex;align-items:center;justify-content:center;"
                ).tooltip("ROS2 Rosbridge Dashboard")
                ui.label("ROS2 BRIDGE").style(
                    "font-family:'JetBrains Mono',monospace; font-weight:700; font-size:0.9rem; "
                    "color:#f1f5f9; letter-spacing:2px;"
                )
                _status_badge = ui.badge("● DISCONNECTED").props("color=negative outline").style(
                    "font-family:'JetBrains Mono',monospace; font-size:0.65rem; letter-spacing:1px;"
                )

            with ui.row().classes("items-center gap-2"):
                async def on_connect():
                    await ws_connect()

                async def on_disconnect():
                    await ws_disconnect()

                ui.button("Connect", on_click=on_connect).props("unelevated dense").style(
                    "background:#1d4ed8; color:white; font-size:0.78rem; border-radius:6px; padding:4px 12px;"
                )
                ui.button("Disconnect", on_click=on_disconnect).props("flat dense").style(
                    "color:#64748b; font-size:0.78rem;"
                )
                ui.separator().props("vertical").style("height:20px; background:#334155;")
                ui.button(icon="publish", on_click=open_publish).props("flat dense round").style(
                    "color:#10b981;"
                ).tooltip("Publish message")
                ui.button(icon="settings", on_click=open_settings).props("flat dense round").style(
                    "color:#64748b;"
                ).tooltip("Settings")

        # ── Body: sidebar + main ──
        with ui.element("div").style("display:flex; flex:1; overflow:hidden;"):

            # ── Left sidebar ──
            with ui.element("div").style(
                "width:240px; flex-shrink:0; background:#0d1b2e; border-right:1px solid #1e293b; "
                "display:flex; flex-direction:column; overflow:hidden;"
            ):
                with ui.element("div").style(
                    "padding:12px 14px 8px; border-bottom:1px solid #1e293b;"
                ):
                    ui.label("TOPICS").style(
                        "font-family:'JetBrains Mono',monospace; font-size:0.65rem; "
                        "color:#475569; letter-spacing:2px; font-weight:600;"
                    )

                with ui.scroll_area().style("flex:1;"):
                    _topic_list_container = ui.column().classes("gap-1 p-2 w-full")
                    with _topic_list_container:
                        ui.label("No topics yet.\nUse ⚙ Settings to add topics.").classes(
                            "text-gray-500 italic text-xs text-center mt-4 px-2"
                        )

            # ── Right message panel ──
            with ui.element("div").style(
                "flex:1; display:flex; flex-direction:column; overflow:hidden; background:#0f172a;"
            ):
                with ui.element("div").style(
                    "padding:10px 16px 8px; border-bottom:1px solid #1e293b; flex-shrink:0;"
                ):
                    ui.label("MESSAGES").style(
                        "font-family:'JetBrains Mono',monospace; font-size:0.65rem; "
                        "color:#475569; letter-spacing:2px; font-weight:600;"
                    )

                with ui.scroll_area().style("flex:1; padding:12px 16px;"):
                    _message_container = ui.column().classes("gap-0 w-full items-center")
                    with _message_container:
                        ui.label("← Select a topic to view messages").classes(
                            "text-gray-500 italic mt-8 mx-auto"
                        )

        # ── Footer ──
        with ui.element("div").style(
            "padding:5px 20px; border-top:1px solid #1e293b; flex-shrink:0; "
            "display:flex; align-items:center; justify-content:space-between;"
        ):
            ui.label(f"rosbridge endpoint: {state.ws_url}").style(
                "font-family:'JetBrains Mono',monospace; font-size:0.65rem; color:#334155;"
            )
            ui.label("ROS2 Rosbridge Dashboard").style(
                "font-family:'JetBrains Mono',monospace; font-size:0.65rem; color:#334155;"
            )


ui.run(
    title="ROS2 Bridge Dashboard",
    dark=True,
    port=8080,
    favicon="🤖",
    show=False
)