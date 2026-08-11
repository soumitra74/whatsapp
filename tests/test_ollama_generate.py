from importlib import import_module
from unittest.mock import MagicMock, patch

from whatsapp_llm.infer.generate import generate
from whatsapp_llm.infer.ollama import chat_completion


def test_chat_completion_posts_to_ollama():
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {"response": "lol ok"}
    mock_resp.raise_for_status = MagicMock()
    with patch("whatsapp_llm.infer.ollama.httpx.Client") as client_cls:
        client = client_cls.return_value.__enter__.return_value
        client.post.return_value = mock_resp
        text = chat_completion(
            prompt="Chat: Buddies\nMood: funny\n\nhey",
            base_url="http://localhost:11434",
            model="style-lora",
        )
    assert text == "lol ok"
    client.post.assert_called_once()
    args, kwargs = client.post.call_args
    assert args[0] == "http://localhost:11434/api/generate"
    assert kwargs["json"]["model"] == "style-lora"
    assert kwargs["json"]["stream"] is False


def test_generate_builds_prompt_and_calls_ollama():
    # Package exports `generate`, which shadows the submodule name for patch().
    generate_mod = import_module("whatsapp_llm.infer.generate")
    with patch.object(generate_mod, "chat_completion", return_value="reply") as mock_cc:
        out = generate(
            "paste here",
            chat_id="buddies",
            mood="grumpy",
            extra_context="",
            chats_config={"chats": {"buddies": {"label": "Buddies"}}},
            ollama_base_url="http://localhost:11434",
            ollama_model="style-lora",
        )
    assert out == "reply"
    prompt = mock_cc.call_args.kwargs.get("prompt") or mock_cc.call_args[0][0]
    assert "Mood: grumpy" in prompt
    assert "paste here" in prompt
