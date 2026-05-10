import asyncio
from collections import deque
from dataclasses import field, dataclass
from datetime import datetime
from random import randrange
from typing import Optional, Callable

import roslibpy
from nicegui import ui
from roslibpy import Topic, Ros

TOPIC_COLORS = [
    "#00d4ff", "#ff6b35", "#a8ff78", "#f7971e",
    "#c471ed", "#12c2e9", "#f64f59", "#43e97b",
]


@dataclass
class SubscribeTopic:
    topic: Topic
    color: str
    messages: deque[tuple[datetime, str]] = field(default_factory=lambda: deque(maxlen=200))

    def on_message(self, msg):
        self.messages.append((datetime.now(), msg))

    def start(self):
        self.topic.subscribe(self.on_message)

    def stop(self):
        self.topic.unsubscribe()

    def get_msg_after(self, ts: datetime | None) -> list[tuple[datetime, str]]:
        if ts is None:
            return list(self.messages)
        return [(t, m) for t, m in self.messages if t > ts]


@dataclass
class AppState:
    url: str = "localhost:9090"
    client: Ros | None = None

    _subscribed_topics: list[SubscribeTopic] = field(default_factory=list)
    subscribed_topics_listener: list[Callable[[list[SubscribeTopic | None]], None]] = field(default_factory=list)

    _active_topic: Optional[SubscribeTopic] = field(default=None)
    active_topic_listener: list[Callable[[Optional[SubscribeTopic]], None]] = field(default_factory=list)

    _topics: list[Topic] = field(default_factory=list)
    topics_listener: list[Callable[[list[Topic] | None], None]] = field(default_factory=list)

    # ── Subscribed topics ────────────────────────────────────────────────────

    @property
    def subscribed_topics(self) -> list[SubscribeTopic]:
        return self._subscribed_topics

    def subscribe_topic(self, topic_name: str):
        if any(st.topic.name == topic_name for st in self._subscribed_topics):
            ui.notify(f"Already subscribed to {topic_name}", type="warning")
            return
        color = TOPIC_COLORS[randrange(len(TOPIC_COLORS))]
        topic = self.get_topic_by_name(topic_name)
        new_topic = SubscribeTopic(topic=topic, color=color)
        self._subscribed_topics.append(new_topic)
        new_topic.start()
        self._notify(self.subscribed_topics_listener, self._subscribed_topics)

    def unsubscribe_topic(self, topic_name: str):
        st = self.get_subscribed_topics_by_name(topic_name)
        st.stop()
        self._subscribed_topics.remove(st)
        if self._active_topic is st:
            self._active_topic = None
            self._notify(self.active_topic_listener, None)
        self._notify(self.subscribed_topics_listener, self._subscribed_topics)

    def get_subscribed_topics_by_name(self, topic_name: str) -> SubscribeTopic:
        for st in self._subscribed_topics:
            if st.topic.name == topic_name:
                return st
        raise ValueError(f"Topic {topic_name} not found in subscribed topics")

    # ── Active topic ─────────────────────────────────────────────────────────

    @property
    def active_topic(self) -> Optional[SubscribeTopic]:
        return self._active_topic

    @active_topic.setter
    def active_topic(self, st: SubscribeTopic):
        self._active_topic = st
        self._notify(self.active_topic_listener, self._active_topic)

    def is_active(self, st: SubscribeTopic) -> bool:
        return self._active_topic is not None and st is self._active_topic

    # ── Available topics ─────────────────────────────────────────────────────

    @property
    def topics(self) -> list[Topic]:
        return self._topics

    @topics.setter
    def topics(self, topics: list[Topic]):
        self._topics = topics
        self._notify(self.topics_listener, self._topics)

    def get_topic_by_name(self, topic_name: str) -> Topic:
        for t in self._topics:
            if t.name == topic_name:
                return t
        raise ValueError(f"Topic {topic_name} not found")

    # ── Connection ───────────────────────────────────────────────────────────

    async def connect(self) -> None:
        host, port_str = self.url.split(":", 1)
        client = roslibpy.Ros(host=host, port=int(port_str))
        loop = asyncio.get_running_loop()
        try:
            await loop.run_in_executor(None, client.run)
            self.client = client
            ui.notify("Connected successfully.", type="positive")
            await self.update_topics()
        except Exception as e:
            ui.notify(f"Connection failed: {e}", type="negative")
            self.client = None

    async def disconnect(self):
        for st in self._subscribed_topics:
            st.stop()
        self._subscribed_topics.clear()
        self._active_topic = None
        self._notify(self.subscribed_topics_listener, self._subscribed_topics)
        self._notify(self.active_topic_listener, None)

        if self.client and self.client.is_connected:
            self.client.terminate()
            ui.notify("Disconnected.", type="info")
        self.client = None
        self.topics = []

    async def update_topics(self):
        if not self.client or not self.client.is_connected:
            self.topics = []
            return

        loop = asyncio.get_running_loop()

        names_future: asyncio.Future[list[str]] = loop.create_future()

        def names_cb(data):
            loop.call_soon_threadsafe(names_future.set_result, data["topics"])

        def names_err(error):
            loop.call_soon_threadsafe(names_future.set_exception, Exception(error))

        self.client.get_topics(names_cb, names_err)

        try:
            names = await asyncio.wait_for(names_future, timeout=5.0)
        except Exception as e:
            self.topics = []
            ui.notify(f"Failed to fetch topics: {e}", type="negative")
            return

        async def get_type(name: str) -> roslibpy.Topic:
            f: asyncio.Future[str] = loop.create_future()

            def type_cb(data):
                loop.call_soon_threadsafe(f.set_result, data["type"])

            def type_err(error):
                loop.call_soon_threadsafe(f.set_exception, Exception(error))

            self.client.get_topic_type(name, type_cb, type_err)
            msg_type = await asyncio.wait_for(f, timeout=5.0)
            return roslibpy.Topic(self.client, name, msg_type)

        try:
            self.topics = list(await asyncio.gather(*[get_type(n) for n in names]))
            ui.notify(f"Found {len(self.topics)} topics.", type="positive")
        except Exception as e:
            self.topics = []
            ui.notify(f"Failed to fetch topic types: {e}", type="negative")

    # ── Helpers ──────────────────────────────────────────────────────────────

    @staticmethod
    def _notify(listeners: list[Callable], value) -> None:
        for cb in listeners:
            cb(value)
