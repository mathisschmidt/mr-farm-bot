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
        timestamp = datetime.now()
        self.messages.append((timestamp, msg))

    def start(self):
        self.topic.subscribe(self.on_message)

    def stop(self):
        self.topic.unsubscribe()

    def get_msg_after(self, ts: datetime) -> list[tuple[datetime, str]]:
        return [(t, m) for t, m in self.messages if t > ts]

@dataclass
class AppState:
    url: str = "localhost:9090"
    last_message_time: Optional[datetime] = None
    # Ros client
    client: Ros | None = None

    # ─────────────────────────────────────────────────────────────────────────────
    # Subscribed topics management
    # ─────────────────────────────────────────────────────────────────────────────
    # Can't be modified like this. Need to use correct function depends on your need
    _subscribed_topics: list[SubscribeTopic] = field(default_factory=list)
    subscribed_topics_listener: list[Callable[[list[SubscribeTopic| None]], None]] = field(default_factory=list)

    @property
    def subscribed_topics(self) -> list[SubscribeTopic]:
        return self._subscribed_topics

    def subscribe_topic(self, topic_name: str):
        color = TOPIC_COLORS[randrange(0, len(TOPIC_COLORS) - 1)]
        topic = self.get_topic_by_name(topic_name)
        new_topic = SubscribeTopic(topic=topic, color=color)
        self._subscribed_topics.append(new_topic)
        new_topic.start()
        self._update_subscribed_topics_listener()

    def unsubscribe_topic(self, topic_name: str):
        subs_topic = self.get_subscribed_topics_by_name(topic_name)
        subs_topic.stop()
        self._subscribed_topics.remove(subs_topic)
        self._update_subscribed_topics_listener()

    def _update_subscribed_topics_listener(self):
        for callback in self.subscribed_topics_listener:
            callback(self.subscribed_topics)

    def get_subscribed_topics_by_name(self, topic_name: str):
        for subs_topic in self.subscribed_topics:
            if subs_topic.topic.name == topic_name:
                return subs_topic
        raise ValueError(f"Topic {topic_name} not found in subscribed topics")

    # ─────────────────────────────────────────────────────────────────────────────
    # Active topic management: The current topic show in message part
    # ─────────────────────────────────────────────────────────────────────────────
    _active_topic: Optional[SubscribeTopic] = None
    active_topic_listener: list[Callable[[SubscribeTopic], None]] = field(default_factory=list)
    @property
    def active_topic(self) -> Optional[SubscribeTopic]:
        return self._active_topic

    @active_topic.setter
    def active_topic(self, subs_topic: SubscribeTopic):
        self._active_topic = subs_topic
        self._update_active_topics_listener()

    def _update_active_topics_listener(self):
        for callback in self.active_topic_listener:
            callback(self.active_topic)

    def is_active(self, subs_topic: SubscribeTopic) -> bool:
        return self.active_topic and subs_topic == self.active_topic

    # ─────────────────────────────────────────────────────────────────────────────
    # Topics management
    # ─────────────────────────────────────────────────────────────────────────────
    # TODO: add a update mechanism, when connect run a timer for update the value every x time. Scan the ROS system.
    _topics: list[Topic] = field(default_factory=list)
    topics_listener: list[Callable[[list[Topic] | None], None]] = field(default_factory=list)

    @property
    def topics(self) -> list[Topic]:
        return self._topics

    @topics.setter
    def topics(self, topics: list[Topic]):
        self._topics = topics
        self._update_topics_listener()

    def _update_topics_listener(self):
        for callback in self.topics_listener:
            callback(self.topics)

    def get_topic_by_name(self, topic_name: str):
        for topic in self.topics:
            if topic.name == topic_name:
                return topic
        raise ValueError(f"Topic {topic_name} not found")

    async def update_topics(self):
        if not self.client or not self.client.is_connected:
            self.topics = []
            return

        loop = asyncio.get_running_loop()

        # Step 1: get topic names
        names_future = loop.create_future()

        def names_callback(data):
            loop.call_soon_threadsafe(names_future.set_result, data['topics'])

        def names_errback(error):
            loop.call_soon_threadsafe(names_future.set_exception, Exception(error))

        self.client.get_topics(names_callback, names_errback)

        try:
            names = await asyncio.wait_for(names_future, timeout=5.0)
        except Exception as e:
            self.topics = []
            ui.notify(f"Failed to fetch topics: {e}", type="negative")
            return

        # Step 2: get type for each topic concurrently
        async def get_type(name: str) -> roslibpy.Topic:
            type_future = loop.create_future()

            def type_callback(data):
                loop.call_soon_threadsafe(type_future.set_result, data['type'])

            def type_errback(error):
                loop.call_soon_threadsafe(type_future.set_exception, Exception(error))

            self.client.get_topic_type(name, type_callback, type_errback)
            msg_type = await asyncio.wait_for(type_future, timeout=5.0)
            return roslibpy.Topic(self.client, name, msg_type)

        try:
            self.topics = await asyncio.gather(*[get_type(name) for name in names])
            ui.notify("Topics updated.", type="positive")
        except Exception as e:
            self.topics = []
            ui.notify(f"Failed to fetch topic types: {e}", type="negative")
    # ─────────────────────────────────────────────────────────────────────────────
    async def connect(self) -> None:
        host, port = self.url.split(":")
        # TODO: this can tak etime, should be in a GPU bound things and add a loading overlay.
        client = roslibpy.Ros(host=host, port=int(port))
        try:
            client.run()
            ui.notify("Connected successfully.", type="positive")
            self.client = client
            await self.update_topics()
        except roslibpy.core.RosTimeoutError as e:
            ui.notify(f"Connection failed: {e}", type="negative")
            self.client = None

    async def disconnect(self):
        if self.client and self.client.is_connected:
            self.client.terminate()
            ui.notify("Disconnected.", type="info")
        self.client = None