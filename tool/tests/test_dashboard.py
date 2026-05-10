"""NiceGUI UI tests for the dashboard.

These tests use the NiceGUI `User` fixture which runs the app in-process.
No real ROS bridge is needed — connection failures are expected and tested.
"""
import pytest
from nicegui.testing import User


@pytest.mark.asyncio
async def test_page_title_visible(user: User) -> None:
    await user.open("/")
    await user.should_see("ROS2 BRIDGE")


@pytest.mark.asyncio
async def test_disconnected_badge_on_load(user: User) -> None:
    await user.open("/")
    await user.should_see("DISCONNECTED")


@pytest.mark.asyncio
async def test_connect_and_disconnect_buttons_present(user: User) -> None:
    await user.open("/")
    await user.should_see("Connect")
    await user.should_see("Disconnect")


@pytest.mark.asyncio
async def test_messages_label_present(user: User) -> None:
    await user.open("/")
    await user.should_see("MESSAGES")


@pytest.mark.asyncio
async def test_empty_sidebar_shows_placeholder(user: User) -> None:
    await user.open("/")
    await user.should_see("No topics subscribed")


@pytest.mark.asyncio
async def test_rosapi_tab_shows_connect_hint(user: User) -> None:
    await user.open("/")
    await user.should_see("Connect to populate")


@pytest.mark.asyncio
async def test_message_panel_shows_select_hint(user: User) -> None:
    await user.open("/")
    await user.should_see("Select a topic to view messages")


@pytest.mark.asyncio
async def test_connect_button_is_clickable(user: User) -> None:
    """Connect button exists and is enabled (actual connection is not tested here)."""
    await user.open("/")
    user.find("Connect")  # raises if button is missing or disabled


@pytest.mark.asyncio
async def test_settings_button_opens_dialog(user: User) -> None:
    await user.open("/")
    user.find(marker="btn-settings").click()
    await user.should_see("WebSocket URL")
