#!/usr/bin/env python3
"""ROS2 Rosbridge WebSocket Dashboard — NiceGUI frontend."""

from nicegui import ui

from ros2_dashboard.app_state import AppState
from ros2_dashboard.left_sidebar import LeftSidebar
from ros2_dashboard.message_panel import MessagePanel
from ros2_dashboard.settings_dialog import SettingsDialog

state = AppState()
settings_dialog = SettingsDialog(state)


# ── Page ─────────────────────────────────────────────────────────────────────

@ui.page("/")
def main_page():
    ui.add_head_html("""
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap" rel="stylesheet">
    <style>
      body, .q-page { background:#0f172a !important; }
      .nicegui-content { padding:0 !important; height:100vh !important; }
      ::-webkit-scrollbar { width:5px; height:5px; }
      ::-webkit-scrollbar-track { background:#1e293b; }
      ::-webkit-scrollbar-thumb { background:#475569; border-radius:3px; }
    </style>
    """)

    settings_dialog.render()
    left_sidebar = LeftSidebar(state)
    message_panel = MessagePanel(state)

    # ── Layout ───────────────────────────────────────────────────────────────
    with ui.column().classes("w-full h-screen gap-0 overflow-hidden bg-slate-900 text-slate-100"):

        # ── Top bar ──────────────────────────────────────────────────────────
        with ui.row().classes(
            "w-full items-center justify-between px-5 py-2 "
            "border-b border-slate-800 flex-shrink-0 gap-2"
        ):
            with ui.row().classes("items-center gap-3"):
                ui.icon("smart_toy").classes("text-2xl text-blue-400")
                ui.label("ROS2 BRIDGE").classes(
                    "font-mono font-bold text-sm tracking-widest text-slate-100"
                )
                status_badge = ui.badge("● DISCONNECTED").props(
                    "color=negative outline"
                ).classes("font-mono text-[0.62rem] tracking-wider")

            with ui.row().classes("items-center gap-2"):
                ui.button("Connect", on_click=_make_connect(state, status_badge)).props(
                    "unelevated dense"
                ).classes("bg-blue-700 text-white text-xs rounded-lg px-3 py-1")
                ui.button("Disconnect", on_click=_make_disconnect(state, status_badge)).props(
                    "flat dense"
                ).classes("text-slate-500 text-xs")
                ui.separator().props("vertical").classes("h-4 bg-slate-700")
                ui.button(
                    icon="settings", on_click=settings_dialog.open
                ).props("flat dense round").classes("text-slate-500").tooltip("Settings").mark("btn-settings")

        # ── Body ─────────────────────────────────────────────────────────────
        with ui.row().classes("flex-1 w-full overflow-hidden gap-0"):
            left_sidebar.render()

            with ui.column().classes("flex-1 overflow-hidden gap-0 bg-slate-900"):
                with ui.row().classes(
                    "px-4 py-2 border-b border-slate-800 flex-shrink-0 items-center"
                ):
                    ui.label("MESSAGES").classes(
                        "font-mono text-[0.62rem] text-slate-600 tracking-widest font-semibold"
                    )
                message_panel.render()


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_connect(s: AppState, badge: ui.badge):
    async def handler():
        await s.connect()
        if s.client and s.client.is_connected:
            badge.props("color=positive")
            badge.set_text("● CONNECTED")
        else:
            badge.props("color=negative")
            badge.set_text("● DISCONNECTED")

    return handler


def _make_disconnect(s: AppState, badge: ui.badge):
    async def handler():
        await s.disconnect()
        badge.props("color=negative")
        badge.set_text("● DISCONNECTED")

    return handler


# ── Entry point ───────────────────────────────────────────────────────────────

if __name__ in {"__main__", "__mp_main__"}:
    ui.run(
        title="ROS2 Bridge Dashboard",
        dark=True,
        port=8080,
        favicon="🤖",
        show=False,
    )
