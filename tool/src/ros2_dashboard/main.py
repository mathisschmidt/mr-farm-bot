#!/usr/bin/env python3
"""
ROS2 Rosbridge WebSocket Dashboard
NiceGUI-based dashboard for monitoring and publishing ROS2 topics via rosbridge.
"""

from typing import Optional
from nicegui import ui
from ros2_dashboard.app_state import AppState
from ros2_dashboard.left_sidebar import LeftSidebar
from ros2_dashboard.message_panel import MessagePanel
from ros2_dashboard.settings_dialog import SettingsDialog

# TODO: add timer for check client is connected

state = AppState()

# ─────────────────────────────────────────────────────────────────────────────
# UI element references
# ─────────────────────────────────────────────────────────────────────────────

_status_badge: Optional[ui.badge] = None
_message_container: Optional[ui.element] = None
_topic_list_container: Optional[ui.element] = None
_rosapi_container: Optional[ui.element] = None


# ─────────────────────────────────────────────────────────────────────────────
# UI refresh helpers
# ─────────────────────────────────────────────────────────────────────────────

def _refresh_status():
    if _status_badge:
        if state.client and state.client.is_connected:
            _status_badge.props("color=positive")
            _status_badge.set_text("● CONNECTED")
        else:
            _status_badge.props("color=negative")
            _status_badge.set_text("● DISCONNECTED")

# ─────────────────────────────────────────────────────────────────────────────
# dialog
# ─────────────────────────────────────────────────────────────────────────────
settings_dialog: SettingsDialog = SettingsDialog(state)

# ─────────────────────────────────────────────────────────────────────────────
# Handlers
# ─────────────────────────────────────────────────────────────────────────────
async def handle_on_connect():
    await state.connect()
    _refresh_status()

async def handle_on_disconnect():
    await state.disconnect()
    _refresh_status()



# ─────────────────────────────────────────────────────────────────────────────
# Main UI
# ─────────────────────────────────────────────────────────────────────────────

@ui.page("/")
def main_page():
    global _status_badge, _message_container, _topic_list_container, _rosapi_container
    left_sidebar = LeftSidebar(state)
    message_panel = MessagePanel(state)
    settings_dialog.render()

    ui.add_head_html("""
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
      body { background:#0f172a !important; }
      .q-page { background:#0f172a !important; }
      ::-webkit-scrollbar { width:5px; height:5px; }
      ::-webkit-scrollbar-track { background:#1e293b; }
      ::-webkit-scrollbar-thumb { background:#475569; border-radius:3px; }
      .nicegui-content { padding:0 !important; }
    </style>
    """)

    with ui.element("div").style(
        "display:flex; flex-direction:column; height:100vh; background:#0f172a; "        "color:#e2e8f0; font-family:'Space Grotesk',sans-serif; overflow:hidden;"
    ):
        # ── Top bar ──────────────────────────────────────────────────────────
        with ui.element("div").style(
            "display:flex; align-items:center; justify-content:space-between; "
            "padding:8px 20px; background:#0f172a; border-bottom:1px solid #1e293b; flex-shrink:0;"
        ):
            with ui.row().classes("items-center gap-3"):
                ui.element("div").style(
                    "width:26px;height:26px;"
                    "background:linear-gradient(135deg,#3b82f6,#06b6d4);"
                    "border-radius:6px;"
                )
                ui.label("ROS2 BRIDGE").style(
                    "font-family:'JetBrains Mono',monospace; font-weight:700; font-size:0.85rem; "
                    "color:#f1f5f9; letter-spacing:2px;"
                )
                _status_badge = ui.badge("● DISCONNECTED").props("color=negative outline").style(
                    "font-family:'JetBrains Mono',monospace; font-size:0.62rem; letter-spacing:1px;"
                )

            with ui.row().classes("items-center gap-2"):
                ui.button("Connect", on_click=handle_on_connect).props("unelevated dense").style(
                    "background:#1d4ed8; color:white; font-size:0.75rem; "
                    "border-radius:6px; padding:4px 12px;"
                )
                ui.button("Disconnect", on_click=handle_on_disconnect).props("flat dense").style(
                    "color:#64748b; font-size:0.75rem;"
                )
                ui.separator().props("vertical").style("height:18px; background:#334155;")
                ui.button(icon="publish", on_click=lambda : ui.notify("Publish not implemented yet", color="warning")).props(
                    "flat dense round"
                ).style("color:#10b981;").tooltip("Publish message")
                ui.button(icon="settings", on_click=settings_dialog.open).props(
                    "flat dense round"
                ).style("color:#64748b;").tooltip("Settings")

        # ── Body ─────────────────────────────────────────────────────────────
        with ui.element("div").style("display:flex; flex:1; overflow:hidden;"):

            # ── Left sidebar with TOPICS / ROSAPI tabs ────────────────────────
            left_sidebar.render()

            # ── Right message panel ───────────────────────────────────────────
            with ui.element("div").style(
                "flex:1; display:flex; flex-direction:column; overflow:hidden; background:#0f172a;"
            ):
                with ui.element("div").style(
                    "padding:9px 16px 7px; border-bottom:1px solid #1e293b; flex-shrink:0;"
                ):
                    ui.label("MESSAGES").style(
                        "font-family:'JetBrains Mono',monospace; font-size:0.62rem; "
                        "color:#475569; letter-spacing:2px; font-weight:600;"
                    )

                with ui.scroll_area().style("flex:1; padding:12px 16px;"):
                    message_panel.render()

        # ── Footer ───────────────────────────────────────────────────────────
        # with ui.element("div").style(
        #     "padding:4px 20px; border-top:1px solid #1e293b; flex-shrink:0; "
        #     "display:flex; align-items:center; justify-content:space-between;"
        # ):
        #     footer_url = ui.label(state.url).style(
        #         "font-family:'JetBrains Mono',monospace; font-size:0.6rem; color:#334155;"
        #     )
        #     footer_counts = ui.label("").style(
        #         "font-family:'JetBrains Mono',monospace; font-size:0.6rem; color:#334155;"
        #     )
        #
        # def update_footer():
        #     footer_url.set_text(state.url)
        #     d = state.rosapi_data
        #     t = len(d.get("topics", []))
        #     n = len(d.get("nodes", []))
        #     s = len(d.get("services", []))
        #     if t or n or s:
        #         footer_counts.set_text(f"{t} topics · {n} nodes · {s} services")


ui.run(
    title="ROS2 Bridge Dashboard",
    dark=True,
    port=8080,
    favicon="🤖",
    show=False
)