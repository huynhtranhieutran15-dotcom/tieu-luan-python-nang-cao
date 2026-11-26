"""Kiểm thử Thỏ tư vấn bằng phản hồi giả (không gọi mạng thật)."""

import io
import json
import sys
import urllib.error
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services import assistant as a  # noqa: E402


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def fake_urlopen(lines):
    def _open(req, timeout=None):
        return FakeResponse(lines)
    return _open


def test_ollama_stream_joins_chunks(monkeypatch):
    monkeypatch.setattr(a, "PROVIDER", "ollama")
    lines = (
        json.dumps({"message": {"role": "assistant", "content": "Chào "}, "done": False}) + "\n"
        + json.dumps({"message": {"role": "assistant", "content": "bạn!"}, "done": False}) + "\n"
        + json.dumps({"message": {"role": "assistant", "content": ""}, "done": True}) + "\n"
    ).encode()
    monkeypatch.setattr(a.urllib.request, "urlopen", fake_urlopen(lines))
    assert "".join(a.stream([{"role": "user", "content": "hi"}], "cau-3")) == "Chào bạn!"


def test_anthropic_stream_reads_sse(monkeypatch):
    monkeypatch.setattr(a, "PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test")
    ev = lambda t: ("event: content_block_delta\ndata: " + json.dumps(
        {"type": "content_block_delta", "delta": {"type": "text_delta", "text": t}}) + "\n\n")
    lines = (ev("Xin ") + ev("chào") + "data: [DONE]\n").encode()
    monkeypatch.setattr(a.urllib.request, "urlopen", fake_urlopen(lines))
    assert "".join(a.stream([{"role": "user", "content": "hi"}])) == "Xin chào"


def test_missing_key_is_reported(monkeypatch):
    monkeypatch.setattr(a, "PROVIDER", "anthropic")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    try:
        a.require_key()
        raise AssertionError("phải báo thiếu khóa")
    except a.AssistantError as err:
        assert err.status == 503 and "ANTHROPIC_API_KEY" in str(err)


def test_ollama_needs_no_key(monkeypatch):
    monkeypatch.setattr(a, "PROVIDER", "ollama")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    a.require_key()   # không được báo lỗi


def test_ollama_offline_gives_readable_message(monkeypatch):
    monkeypatch.setattr(a, "PROVIDER", "ollama")
    def boom(req, timeout=None):
        raise urllib.error.URLError("refused")
    monkeypatch.setattr(a.urllib.request, "urlopen", boom)
    text = "".join(a.stream([{"role": "user", "content": "hi"}]))
    assert "Ollama" in text


def test_system_prompt_names_the_bunny_and_section():
    p = a.build_system_prompt("cau-2")
    assert "Bạn là Thỏ" in p and "Câu 2" in p
