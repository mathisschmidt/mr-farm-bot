# The user_plugin registers the `user` fixture and configures the NiceGUI
# test server. It reads `main_file` from pytest ini options to load the app.
pytest_plugins = ["nicegui.testing.user_plugin"]
