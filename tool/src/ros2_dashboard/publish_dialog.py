def open_publish():
    known: dict[str, str] = {t["name"]: t.get("type", "") for t in state.subscribed_topics}
    for t in state.rosapi_data.get("topics", []):
        known.setdefault(t["name"], t.get("type", ""))
    topic_options = sorted(known.keys())

    with ui.dialog() as dlg, ui.card().style(
        "background:#1e293b; border:1px solid #334155; border-radius:12px; "
        "width:520px; max-width:95vw; padding:24px;"
    ):
        ui.label("📤  Publish Message").style(
            "font-size:1.1rem; font-weight:700; color:#f1f5f9; "
            "font-family:'JetBrains Mono',monospace; margin-bottom:16px;"
        )

        ui.label("Topic").classes("text-gray-400 text-xs mb-1")
        pub_topic = ui.select(
            options=topic_options if topic_options else ["/cmd_vel"],
            value=topic_options[0] if topic_options else "/cmd_vel",
            with_input=True,
            new_value_mode="add-unique",
        ).props("outlined dense dark").classes("w-full mb-3").style(
            "font-family:'JetBrains Mono',monospace;"
        )

        ui.label("Message Type").classes("text-gray-400 text-xs mb-1")
        pub_type = ui.input(placeholder="geometry_msgs/Twist", value="").props(
            "outlined dense dark"
        ).classes("w-full mb-3").style(
            "font-family:'JetBrains Mono',monospace; font-size:0.85rem;"
        )

        def on_topic_change(e):
            val = _args_value(e)
            if val in known and known[val]:
                pub_type.set_value(known[val])

        pub_topic.on("update:model-value", on_topic_change)

        ui.label("Message (JSON)").classes("text-gray-400 text-xs mb-1")
        default_json = json.dumps(
            {"linear": {"x": 0.0, "y": 0.0, "z": 0.0},
             "angular": {"x": 0.0, "y": 0.0, "z": 0.0}},
            indent=2,
        )
        pub_body = ui.textarea(value=default_json).props("outlined dark").classes("w-full").style(
            "font-family:'JetBrains Mono',monospace; font-size:0.8rem;"
        )

        error_label = ui.label("").classes("text-red-400 text-xs mt-1")

        with ui.row().classes("justify-end gap-2 w-full mt-3"):
            ui.button("Cancel", on_click=dlg.close).props("flat").classes("text-gray-400")

            async def do_publish():
                error_label.set_text("")
                try:
                    msg_dict = json.loads(pub_body.value)
                except json.JSONDecodeError as e:
                    error_label.set_text(f"Invalid JSON: {e}")
                    return
                await ws_publish(pub_topic.value, pub_type.value, msg_dict)
                dlg.close()

            ui.button("Publish", on_click=do_publish).props("unelevated").style(
                "background:#10b981; color:white; border-radius:8px;"
            )

    dlg.open()