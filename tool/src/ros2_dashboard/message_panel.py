from datetime import datetime

from nicegui import ui
from nicegui.timer import Timer

from ros2_dashboard.app_state import AppState


class MessagePanel:
    def __init__(self, state: AppState):
        self.state = state
        self.last_timestamp_message: datetime | None = None
        self.timer: Timer | None = None
        self.message_container: ui.element | None = None
        self.state.active_topic_listener.append(self._on_active_topic_changed)

    def _on_active_topic_changed(self, subs_topic):
        self.last_timestamp_message = None
        self._render_messages.refresh()

    def _timer_loop(self):
        if self.message_container:
            with self.message_container:
                messages = self.state.active_topic.get_msg_after(self.last_timestamp_message)
                for message in messages:
                    self._render_message(message)

    def start(self):
        if self.timer:
            self.stop()
        self.timer = Timer(1, self._timer_loop)

    def stop(self):
        if self.timer:
            self.timer.cancel()

    def render(self):
        with ui.column().classes("gap-0 w-full items-center"):
            if not self.state.active_topic:
                ui.label("← Select a topic to view messages").classes(
                    "text-gray-500 italic mt-8 mx-auto"
                )
                return

            with ui.row().classes("items-center gap-2 mb-3 pb-2 border-b border-gray-700 w-full") as self.message_container:
                ui.label(self.state.active_topic.topic.name).style(
                    f"color:{self.state.active_topic.color}; font-family:'JetBrains Mono',monospace; font-size:0.85rem;"
                )
                ui.label(self.state.active_topic.topic.message_type).style(
                    "font-family:'JetBrains Mono',monospace; font-size:0.7rem; color:#475569;"
                )
                self._render_messages()

    @ui.refreshable
    def _render_messages(self):
        if not self.state.active_topic:
            ui.label("No messages yet…").classes("text-gray-500 italic mt-4")
            return

        if self.last_timestamp_message:
            messages = self.state.active_topic.get_msg_after(self.last_timestamp_message)
        else:
            messages = self.state.active_topic.messages
        self.last_timestamp_message = messages[-1][0]

        for message in messages:
            self._render_message(message)
        self.start()

    @staticmethod
    def _render_message(message: tuple[datetime, str]):
        with ui.card().classes(
                "w-full bg-gray-800 border border-gray-700 rounded-lg mb-2 p-0"
        ):
            with ui.row().classes("items-center px-3 py-1 border-b border-gray-700"):
                ui.label(str(message[0])).style(
                    "font-family:'JetBrains Mono',monospace; font-size:0.7rem; color:#6b7280;"
                )
            with ui.element("pre").classes(
                    "px-3 py-2 text-xs overflow-x-auto w-full"
            ).style(
                "color:#e2e8f0; font-family:'JetBrains Mono',monospace; "
                "white-space:pre-wrap; word-break:break-all; margin:0;"
            ):
                ui.label(message[1])


