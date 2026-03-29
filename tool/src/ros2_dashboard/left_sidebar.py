from nicegui import ui
from roslibpy import Topic

from ros2_dashboard.app_state import AppState, SubscribeTopic


class LeftSidebar:

    def __init__(self, state: AppState):
        self.state = state
        self.state.active_topic_listener.append(self._on_active_topic_changed)
        self.state.subscribed_topics_listener.append(self._on_subscribed_topics_changed)
        self.state.topics_listener.append(self._on_topics_changed)

    def _on_topics_changed(self, topics: list[Topic]):
        self._render_topics()

    def _on_subscribed_topics_changed(self, subs_topics: list[SubscribeTopic]):
        self._render_subscribed_topics()

    def _on_active_topic_changed(self, active_topic: SubscribeTopic):
        self._render_subscribed_topics()

    def _handle_click_topic(self, subs_topic: SubscribeTopic):
        self.state.active_topic = subs_topic

    def render(self):
        with ui.element("div").style(
                "width:260px; flex-shrink:0; background:#0d1b2e; "
                "border-right:1px solid #1e293b; display:flex; flex-direction:column; overflow:hidden;"
        ):
            # Tab bar
            with ui.tabs().style(
                    "display:flex; border-bottom:1px solid #1e293b; flex-shrink:0;"
            ) as tab_bar:
                topics_tab_el = ui.tab('TOPICS')
                rosapi_tab_el = ui.tab('ROSAPI')

            # Panel wrapper
            with ui.tab_panels(tab_bar, value=topics_tab_el).style(
                    "flex:1; overflow:hidden; display:flex; flex-direction:column; position:relative;"
            ):
                # Subscribed topics panel
                with ui.tab_panel(topics_tab_el).style(
                        "position:absolute; inset:0; display:flex; flex-direction:column; overflow:hidden;"
                ):
                    with ui.scroll_area().style("flex:1;"):
                        self._render_subscribed_topics()

                # Rosapi info panel
                with ui.tab_panel(rosapi_tab_el).style(
                        "position:absolute; inset:0; display:flex; flex-direction:column; overflow:hidden;"
                ):
                    with ui.scroll_area().style("flex:1;"):
                        self._render_topics()

    @ui.refreshable
    def _render_subscribed_topics(self):
        with ui.column().classes("gap-0 p-2 w-full"):
            if self.state.subscribed_topics:
                for subs_topic in self.state.subscribed_topics:
                    is_active = self.state.is_active(subs_topic)
                    bg = "bg-gray-700" if is_active else "bg-transparent hover:bg-gray-800"

                    with ui.element("div").classes(
                            f"w-full flex flex-col px-3 py-2 rounded-lg cursor-pointer transition-all {bg}"
                    ).on("click", lambda :self._handle_click_topic(subs_topic)):
                        with ui.row().classes("items-center gap-2"):
                            ui.element("div").style(
                                f"width:7px;height:7px;border-radius:50%;background:{subs_topic.color};flex-shrink:0;"
                            )
                            ui.label(subs_topic.topic.name).style(
                                f"font-family:'JetBrains Mono',monospace; font-size:0.72rem; "
                                f"color:{'#f1f5f9' if is_active else '#94a3b8'}; word-break:break-all;"
                            )
                        ui.label(subs_topic.topic.message_type).style(
                            "font-family:'JetBrains Mono',monospace; font-size:0.62rem; "
                            "color:#475569; padding-left:15px; margin-top:-2px;"
                        )
            else:
                ui.label("No topics.\nAdd via ⚙ Settings\nor ＋ in Rosapi tab.").classes(
                    "text-gray-500 italic text-xs text-center mt-4 px-2"
                )
        pass

    @ui.refreshable
    def _render_topics(self):
        with ui.column().classes("gap-0 px-2 pb-3 w-full"):
            if self.state.topics:
                for topic in self.state.topics:
                    with ui.element("div").classes(
                            "w-full flex items-center gap-1 px-2 py-1 rounded hover:bg-gray-800 group"
                    ):
                        with ui.element("div").classes("flex flex-col flex-1 min-w-0"):
                            ui.label(topic.name).style(
                                "font-family:'JetBrains Mono',monospace; font-size:0.68rem; "
                                "color:#cbd5e1; word-break:break-all;"
                            )
                            ui.label(topic.message_type).style(
                                "font-family:'JetBrains Mono',monospace; font-size:0.6rem; color:#475569;"
                            )
            else:
                ui.label("Connect to populate…").classes(
                    "text-gray-600 text-xs italic text-center mt-4"
                )

