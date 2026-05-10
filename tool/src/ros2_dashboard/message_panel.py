import json
from datetime import datetime

from nicegui import ui
from nicegui.timer import Timer

from ros2_dashboard.app_state import AppState, SubscribeTopic


class MessagePanel:
    def __init__(self, state: AppState):
        self.state = state
        self.state.active_topic_listener.append(self._on_active_topic_changed)
        self._log: ui.log | None = None
        self._pause_btn: ui.button | None = None
        self._timer: Timer | None = None
        self._last_ts: datetime | None = None
        self._paused = False

    # ── Listeners ────────────────────────────────────────────────────────────

    def _on_active_topic_changed(self, _: SubscribeTopic | None):
        self._stop_timer()
        self._paused = False
        self._pause_btn = None
        self._last_ts = None
        self.render.refresh()

    # ── Timer ────────────────────────────────────────────────────────────────

    def _start_timer(self):
        self._stop_timer()
        self._timer = Timer(0.5, self._tick)

    def _stop_timer(self):
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _tick(self):
        if self._paused or not self.state.active_topic or not self._log:
            return
        new_msgs = self.state.active_topic.get_msg_after(self._last_ts)
        for ts, msg in new_msgs:
            self._push(ts, msg)
        if new_msgs:
            self._last_ts = new_msgs[-1][0]

    def _push(self, ts: datetime, msg: object):
        try:
            text = json.dumps(msg, indent=None, separators=(",", ":"))
        except (TypeError, ValueError):
            text = str(msg)
        self._log.push(f"[{ts.strftime('%H:%M:%S.%f')[:-3]}] {text}")

    # ── UI ───────────────────────────────────────────────────────────────────

    def _toggle_pause(self):
        self._paused = not self._paused
        if self._pause_btn:
            self._pause_btn.props(f"icon={'play_arrow' if self._paused else 'pause'}")

    def _clear_log(self):
        if self._log:
            self._log.clear()

    @ui.refreshable
    def render(self):
        if not self.state.active_topic:
            with ui.column().classes("w-full items-center justify-center gap-3 py-16"):
                ui.icon("arrow_back").classes("text-5xl text-slate-600")
                ui.label("Select a topic to view messages").classes(
                    "text-slate-500 italic text-sm"
                )
            return

        topic = self.state.active_topic

        # ── Header ───────────────────────────────────────────────────────────
        with ui.row().classes(
            "w-full items-center gap-2 px-4 py-2 border-b border-slate-700"
        ):
            ui.badge(topic.topic.name).props("outline").classes(
                f"font-mono text-xs text-[{topic.color}] border-[{topic.color}]"
            )
            ui.label(topic.topic.message_type).classes(
                "font-mono text-xs text-slate-500"
            )
            ui.space()
            self._pause_btn = ui.button(
                icon="pause",
                on_click=self._toggle_pause,
            ).props("flat dense round color=grey-4").tooltip("Pause / Resume")
            ui.button(
                icon="delete_sweep",
                on_click=self._clear_log,
            ).props("flat dense round color=grey-4").tooltip("Clear log")

        # ── Log ──────────────────────────────────────────────────────────────
        # h-[70vh]: ui.log uses q-scroll-area which needs an explicit height;
        # flex-1 collapses it when the @ui.refreshable wrapper breaks the flex chain.
        self._log = ui.log(max_lines=500).classes(
            "w-full font-mono text-xs text-green-400 bg-slate-950 h-[70vh]"
        )

        # Load messages already buffered before this render
        existing = self.state.active_topic.get_msg_after(None)
        for ts, msg in existing:
            self._push(ts, msg)
        if existing:
            self._last_ts = existing[-1][0]

        self._start_timer()
