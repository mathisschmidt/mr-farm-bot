from random import randrange

from nicegui import ui
from nicegui.elements.dialog import Dialog
from nicegui.elements.input import Input
from nicegui.elements.select import Select
from roslibpy import Topic

from ros2_dashboard.app_state import AppState, SubscribeTopic


class SettingsDialog:

    def __init__(self, state: AppState):
        self.state = state
        self.name_select: Select | None = None
        # UI elements
        self.ws_input: Input | None = None
        self.settings_dialog: Dialog | None = None
        # Activate listener
        self.state.topics_listener.append(self._handle_topics_updated)

    def open(self):
        if self.settings_dialog:
            self._render_subscribed_topics.refresh()
            self.settings_dialog.open()

    def close(self):
        if self.settings_dialog:
            self.settings_dialog.close()

    def render(self):
        with ui.dialog() as self.settings_dialog, ui.card().style(
                "background:#1e293b; border:1px solid #334155; border-radius:12px; "
                "width:560px; max-width:95vw; padding:24px;"
        ):
            ui.label("⚙  Settings").style(
                "font-size:1.1rem; font-weight:700; color:#f1f5f9; "
                "font-family:'JetBrains Mono',monospace; margin-bottom:16px;"
            )

            ui.label("WebSocket URL").classes("text-gray-400 text-xs mb-1")
            self.ws_input = ui.input(value=self.state.url).props(
                "outlined dense dark"
            ).classes("w-full").style("font-family:'JetBrains Mono',monospace; font-size:0.85rem;")

            ui.separator().style("margin:16px 0; background:#334155;")

            with ui.row().classes("items-center justify-between mb-2"):
                ui.label("Subscribed Topics").classes("text-gray-400 text-xs")
                if self.state.topics:
                    ui.label(f"{len(self.state.topics)} live topics available").style(
                        "font-family:'JetBrains Mono',monospace; font-size:0.62rem; color:#475569;"
                    )

            self._render_subscribed_topics()
            ui.separator().style("margin:16px 0; background:#334155;")

            with ui.row().classes("justify-end gap-2 w-full"):
                ui.button("Cancel", on_click=self.close).props("flat").classes("text-gray-400")
                ui.button("Save", on_click=self._on_save_and_close).props("unelevated").style(
                    "background:#3b82f6; color:white; border-radius:8px;"
                )

    def _on_save_and_close(self):
        self.state.url = self.ws_input.value
        self.close()
        ui.notify("Settings saved", type="positive")

    @property
    def topics_names(self):
        return [t.name for t in self.state.topics if t.name]

    def _handle_topics_updated(self, topics: list[Topic]):
        self._render_subscribed_topics.refresh()

    def _on_remove_topic(self, name: str):
        self.state.unsubscribe_topic(name)
        self._render_subscribed_topics.refresh()

    def _on_add_topic(self):
        if not self.state.client:
            ui.notify("Your are not connected", type="negative")
            return
        name = self.name_select.value
        if not name:
            ui.notify("Select a Topic", type="negative")
            return
        self.state.subscribe_topic(name)
        self._render_subscribed_topics.refresh()

    def _render_subscribed_topic(self, subscribed_topic: SubscribeTopic):
        with ui.row().classes("items-center gap-2 w-full"):
            ui.element("div").style(
                f"width:10px;height:10px;border-radius:50%;"
                f"background:{subscribed_topic.color};flex-shrink:0;"
            )

            ui.input(value=subscribed_topic.topic.name).props(
                'outlined dense dark label="topic"'
            ).classes("flex-1").style(
                "font-family:'JetBrains Mono',monospace; font-size:0.75rem;"
            ).disable()

            ui.input(value=subscribed_topic.topic.message_type).props(
                'outlined dense dark label="type"'
            ).classes("flex-1").style(
                "font-family:'JetBrains Mono',monospace; font-size:0.75rem;"
            ).disable()

            ui.button(icon="close", on_click=lambda :self._on_remove_topic(subscribed_topic.topic.name)).props(
                "flat dense round"
            ).classes("text-gray-500")

    @ui.refreshable
    def _render_subscribed_topics(self):
        with ui.column().classes("gap-2 w-full"):
            for topic in self.state.subscribed_topics:
                self._render_subscribed_topic(topic)

            with ui.row().classes("items-center gap-2 w-full"):
                self.name_select = ui.select(
                    options=sorted(self.topics_names)
                ).props('outlined dense dark label="topic"').classes(
                    "flex-1"
                ).style("font-family:'JetBrains Mono',monospace; font-size:0.75rem;")
        add_btn = ui.button(
            "+ Add Topic",
            on_click=self._on_add_topic
        ).props("flat dense").classes(
            "text-blue-400text-xs mt-1"
        )
        if not self.topics_names:
            add_btn.disable()

