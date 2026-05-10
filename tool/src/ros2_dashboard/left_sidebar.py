from nicegui import ui
from roslibpy import Topic

from ros2_dashboard.app_state import AppState, SubscribeTopic


class LeftSidebar:

    def __init__(self, state: AppState):
        self.state = state
        self.state.active_topic_listener.append(lambda _: self._render_subscribed_topics.refresh())
        self.state.subscribed_topics_listener.append(lambda _: self._render_subscribed_topics.refresh())
        self.state.subscribed_topics_listener.append(lambda _: self._render_topics.refresh())
        self.state.topics_listener.append(lambda _: self._render_topics.refresh())

    def _subscribe(self, topic_name: str):
        self.state.subscribe_topic(topic_name)

    def _unsubscribe(self, topic_name: str):
        self.state.unsubscribe_topic(topic_name)

    def _select(self, st: SubscribeTopic):
        self.state.active_topic = st

    def render(self):
        with ui.column().classes(
            "w-64 flex-shrink-0 border-r border-slate-800 overflow-hidden gap-0 h-full"
        ):
            with ui.tabs().classes("w-full border-b border-slate-800 flex-shrink-0") as tabs:
                topics_tab = ui.tab("TOPICS").classes("font-mono text-xs")
                rosapi_tab = ui.tab("ROSAPI").classes("font-mono text-xs")

            with ui.tab_panels(tabs, value=topics_tab).classes("flex-1 overflow-hidden w-full"):
                with ui.tab_panel(topics_tab).classes("p-0 h-full"):
                    with ui.scroll_area().classes("h-full w-full"):
                        self._render_subscribed_topics()

                with ui.tab_panel(rosapi_tab).classes("p-0 h-full"):
                    with ui.scroll_area().classes("h-full w-full"):
                        self._render_topics()

    @ui.refreshable
    def _render_subscribed_topics(self):
        with ui.column().classes("gap-0 p-2 w-full"):
            if not self.state.subscribed_topics:
                ui.label("No topics subscribed.\nUse the ROSAPI tab to add.").classes(
                    "text-slate-500 italic text-xs text-center mt-4 px-2 whitespace-pre-line"
                )
                return

            for st in self.state.subscribed_topics:
                is_active = self.state.is_active(st)
                bg = "bg-slate-700" if is_active else "bg-transparent hover:bg-slate-800"

                with ui.row().classes(
                    f"w-full items-center gap-2 px-3 py-2 rounded-lg cursor-pointer transition-all {bg}"
                ).on("click", lambda t=st: self._select(t)):
                    ui.icon("circle").classes(
                        f"text-[8px] text-[{st.color}] flex-shrink-0"
                    )
                    with ui.column().classes("gap-0 flex-1 min-w-0"):
                        ui.label(st.topic.name).classes(
                            f"font-mono text-[0.72rem] break-all "
                            f"{'text-slate-100' if is_active else 'text-slate-400'}"
                        )
                        ui.label(st.topic.message_type).classes(
                            "font-mono text-[0.62rem] text-slate-600"
                        )

    @ui.refreshable
    def _render_topics(self):
        with ui.column().classes("gap-0 px-2 pb-3 w-full"):
            if not self.state.topics:
                ui.label("Connect to populate…").classes(
                    "text-slate-600 text-xs italic text-center mt-4"
                )
                return

            subscribed_names = {st.topic.name for st in self.state.subscribed_topics}

            for topic in self.state.topics:
                already = topic.name in subscribed_names
                with ui.row().classes(
                    "w-full items-center gap-1 px-2 py-1 rounded hover:bg-slate-800 group"
                ):
                    with ui.column().classes("gap-0 flex-1 min-w-0"):
                        ui.label(topic.name).classes(
                            "font-mono text-[0.68rem] text-slate-300 break-all"
                        )
                        ui.label(topic.message_type).classes(
                            "font-mono text-[0.6rem] text-slate-600"
                        )
                    if already:
                        ui.button(
                            icon="remove",
                            on_click=lambda n=topic.name: self._unsubscribe(n),
                        ).props("flat dense round size=xs").classes(
                            "text-red-500 transition-colors"
                        ).tooltip("Unsubscribe")
                    else:
                        ui.button(
                            icon="add",
                            on_click=lambda n=topic.name: self._subscribe(n),
                        ).props("flat dense round size=xs").classes(
                            "text-slate-500 group-hover:text-blue-400 transition-colors"
                        ).tooltip("Subscribe")
