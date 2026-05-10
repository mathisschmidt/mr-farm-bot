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
        self.ws_input: Input | None = None
        self.settings_dialog: Dialog | None = None
        self.state.topics_listener.append(self._on_topics_updated)

    def open(self):
        if self.settings_dialog:
            self._render_subscribed_topics.refresh()
            self.settings_dialog.open()

    def close(self):
        if self.settings_dialog:
            self.settings_dialog.close()

    def render(self):
        with ui.dialog() as self.settings_dialog:
            with ui.card().classes(
                "bg-slate-800 border border-slate-700 rounded-xl w-[560px] max-w-[95vw] p-6 gap-4"
            ):
                ui.label("Settings").classes("text-slate-100 font-bold text-lg font-mono")

                with ui.column().classes("w-full gap-1"):
                    ui.label("WebSocket URL").classes("text-slate-400 text-xs")
                    self.ws_input = ui.input(value=self.state.url).props(
                        "outlined dense dark"
                    ).classes("w-full font-mono text-sm")

                ui.separator().classes("bg-slate-700")

                with ui.row().classes("items-center justify-between w-full"):
                    ui.label("Subscribed Topics").classes("text-slate-400 text-xs")
                    if self.state.topics:
                        ui.label(f"{len(self.state.topics)} topics available").classes(
                            "font-mono text-[0.62rem] text-slate-600"
                        )

                self._render_subscribed_topics()

                ui.separator().classes("bg-slate-700")

                with ui.row().classes("justify-end gap-2 w-full"):
                    ui.button("Cancel", on_click=self.close).props("flat").classes(
                        "text-slate-400"
                    )
                    ui.button("Save", on_click=self._on_save_and_close).props(
                        "unelevated"
                    ).classes("bg-blue-600 text-white rounded-lg")

    def _on_save_and_close(self):
        self.state.url = self.ws_input.value
        self.close()
        ui.notify("Settings saved", type="positive")

    @property
    def _available_topic_names(self) -> list[str]:
        subscribed = {st.topic.name for st in self.state.subscribed_topics}
        return sorted(t.name for t in self.state.topics if t.name and t.name not in subscribed)

    def _on_topics_updated(self, _: list[Topic]):
        self._render_subscribed_topics.refresh()

    def _on_remove(self, name: str):
        self.state.unsubscribe_topic(name)
        self._render_subscribed_topics.refresh()

    def _on_add(self):
        if not self.state.client:
            ui.notify("Not connected", type="negative")
            return
        name = self.name_select.value if self.name_select else None
        if not name:
            ui.notify("Select a topic first", type="warning")
            return
        self.state.subscribe_topic(name)
        self._render_subscribed_topics.refresh()

    @ui.refreshable
    def _render_subscribed_topics(self):
        with ui.column().classes("gap-2 w-full"):
            for st in self.state.subscribed_topics:
                self._render_row(st)

            with ui.row().classes("items-center gap-2 w-full"):
                self.name_select = ui.select(
                    options=self._available_topic_names,
                ).props('outlined dense dark label="topic"').classes("flex-1 font-mono text-sm")

            ui.button("+ Add Topic", on_click=self._on_add).props("flat dense").classes(
                "text-blue-400 text-xs mt-1"
            ).set_enabled(bool(self._available_topic_names))

    def _render_row(self, st: SubscribeTopic):
        with ui.row().classes("items-center gap-2 w-full"):
            ui.badge(" ").props(f"color={st.color} rounded").classes("w-3 h-3 flex-shrink-0")
            ui.input(value=st.topic.name).props(
                'outlined dense dark label="topic"'
            ).classes("flex-1 font-mono text-xs").disable()
            ui.input(value=st.topic.message_type).props(
                'outlined dense dark label="type"'
            ).classes("flex-1 font-mono text-xs").disable()
            ui.button(
                icon="close",
                on_click=lambda n=st.topic.name: self._on_remove(n),
            ).props("flat dense round").classes("text-slate-500")
