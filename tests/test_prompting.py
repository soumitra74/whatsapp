from whatsapp_llm.prepare.prompting import format_conditioned_prompt

CHATS = {"chats": {"buddies": {"label": "Buddies"}}}


def test_includes_group_room_and_mood():
    prompt = format_conditioned_prompt(
        chat_id="buddies",
        user_message="hey",
        mood="funny",
        chats_config=CHATS,
        export_id="vs92",
    )
    assert "Group: Buddies" in prompt
    assert "Room: vs92" in prompt
    assert "Mood: funny" in prompt
    assert prompt.strip().endswith("hey")


def test_empty_extra_context_omits_noise():
    prompt = format_conditioned_prompt(
        chat_id="buddies",
        user_message="hey",
        mood="neutral",
        context="   ",
        chats_config=CHATS,
    )
    assert "\n\n\n" not in prompt
    assert "hey" in prompt


def test_mood_none_keeps_sft_style_template():
    prompt = format_conditioned_prompt(
        chat_id="buddies",
        user_message="hey",
        chats_config=CHATS,
        export_id="vs92",
    )
    assert "Mood:" not in prompt
    assert "Group: Buddies" in prompt
    assert "Room: vs92" in prompt
