"""Unit tests for AppState — no NiceGUI UI, no ROS connection required."""
from collections import deque
from datetime import datetime, timedelta
from unittest.mock import MagicMock, patch

import pytest

from ros2_dashboard.app_state import AppState, SubscribeTopic, TOPIC_COLORS


# ── SubscribeTopic ────────────────────────────────────────────────────────────

class TestSubscribeTopic:
    def _make(self) -> SubscribeTopic:
        topic = MagicMock()
        topic.name = "/test"
        topic.message_type = "std_msgs/String"
        return SubscribeTopic(topic=topic, color="#00d4ff")

    def test_on_message_appends_with_timestamp(self):
        st = self._make()
        st.on_message({"data": "hello"})
        assert len(st.messages) == 1
        ts, msg = st.messages[0]
        assert isinstance(ts, datetime)
        assert msg == {"data": "hello"}

    def test_messages_capped_at_200(self):
        st = self._make()
        for i in range(250):
            st.on_message(i)
        assert len(st.messages) == 200

    def test_get_msg_after_none_returns_all(self):
        st = self._make()
        st.on_message("a")
        st.on_message("b")
        result = st.get_msg_after(None)
        assert len(result) == 2

    def test_get_msg_after_timestamp_filters(self):
        st = self._make()
        t0 = datetime(2024, 1, 1, 12, 0, 0)
        t1 = t0 + timedelta(seconds=1)
        t2 = t0 + timedelta(seconds=2)
        st.messages = deque([(t0, "old"), (t1, "middle"), (t2, "new")])
        result = st.get_msg_after(t0)
        assert [m for _, m in result] == ["middle", "new"]

    def test_get_msg_after_future_ts_returns_empty(self):
        st = self._make()
        st.on_message("x")
        future = datetime.now() + timedelta(hours=1)
        assert st.get_msg_after(future) == []

    def test_start_calls_subscribe(self):
        st = self._make()
        st.start()
        st.topic.subscribe.assert_called_once_with(st.on_message)

    def test_stop_calls_unsubscribe(self):
        st = self._make()
        st.stop()
        st.topic.unsubscribe.assert_called_once()


# ── AppState listeners ────────────────────────────────────────────────────────

class TestAppStateListeners:
    def test_topics_listener_called_on_set(self):
        state = AppState()
        received = []
        state.topics_listener.append(lambda t: received.append(t))
        state.topics = [MagicMock()]
        assert len(received) == 1

    def test_active_topic_listener_called_on_setter(self):
        state = AppState()
        received = []
        state.active_topic_listener.append(lambda t: received.append(t))
        mock_st = MagicMock(spec=SubscribeTopic)
        state.active_topic = mock_st
        assert received == [mock_st]

    def test_subscribed_topics_listener_called_on_subscribe(self):
        state = AppState()
        mock_topic = MagicMock()
        mock_topic.name = "/chatter"
        state._topics = [mock_topic]

        received = []
        state.subscribed_topics_listener.append(lambda t: received.append(len(t)))

        state.subscribe_topic("/chatter")
        assert received == [1]

    def test_is_active_false_by_default(self):
        state = AppState()
        mock_st = MagicMock(spec=SubscribeTopic)
        assert state.is_active(mock_st) is False

    def test_is_active_true_after_setter(self):
        state = AppState()
        mock_st = MagicMock(spec=SubscribeTopic)
        state._active_topic = mock_st
        assert state.is_active(mock_st) is True


# ── AppState subscribe / unsubscribe ─────────────────────────────────────────

class TestAppStateSubscribe:
    def _state_with_topic(self, name="/chatter") -> tuple[AppState, MagicMock]:
        state = AppState()
        mock_topic = MagicMock()
        mock_topic.name = name
        mock_topic.message_type = "std_msgs/String"
        state._topics = [mock_topic]
        return state, mock_topic

    def test_subscribe_adds_to_list(self):
        state, _ = self._state_with_topic()
        state.subscribe_topic("/chatter")
        assert len(state.subscribed_topics) == 1

    def test_subscribe_duplicate_does_not_add(self):
        state, _ = self._state_with_topic()
        with patch.object(state, "_notify"):
            state.subscribe_topic("/chatter")
            state.subscribe_topic("/chatter")
        assert len(state.subscribed_topics) == 1

    def test_subscribe_color_in_palette(self):
        state, _ = self._state_with_topic()
        state.subscribe_topic("/chatter")
        assert state.subscribed_topics[0].color in TOPIC_COLORS

    def test_unsubscribe_removes_from_list(self):
        state, _ = self._state_with_topic()
        state.subscribe_topic("/chatter")
        state.unsubscribe_topic("/chatter")
        assert len(state.subscribed_topics) == 0

    def test_unsubscribe_clears_active_if_matching(self):
        state, _ = self._state_with_topic()
        state.subscribe_topic("/chatter")
        st = state.subscribed_topics[0]
        state._active_topic = st
        state.unsubscribe_topic("/chatter")
        assert state.active_topic is None

    def test_get_subscribed_by_name_raises_if_missing(self):
        state = AppState()
        with pytest.raises(ValueError):
            state.get_subscribed_topics_by_name("/missing")

    def test_get_topic_by_name_raises_if_missing(self):
        state = AppState()
        with pytest.raises(ValueError):
            state.get_topic_by_name("/missing")
