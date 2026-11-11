import datetime as dt
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

from conftest import make_script

from marketing_agent import media, notify
from marketing_agent.config import Settings
from marketing_agent.models import IdeaList
from marketing_agent.publisher import Publisher

WHEN = dt.datetime(2026, 11, 12, 17, 0, tzinfo=dt.UTC)


class FakeResponse:
    def __init__(self, body):
        self.body = body

    def raise_for_status(self):
        pass

    def json(self):
        return self.body


def test_buffer_posts_one_video_per_channel_and_skips_unmapped(monkeypatch):
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append((url, headers, json))
        return FakeResponse({"data": {"createPost": {"post": {"id": "p1", "dueAt": "x"}}}})

    monkeypatch.setattr("marketing_agent.publisher.requests.post", fake_post)
    pub = Publisher("buf-key", dry_run=False, backend="buffer")
    result = pub.publish("caption", "https://host/media/3.mp4", ["tiktok", "instagram", "youtube"], "T", WHEN,
                         channel_ids={"tiktok": "ch1", "instagram": "ch2", "youtube": ""})

    assert [c[2]["variables"]["input"]["channelId"] for c in calls] == ["ch1", "ch2"]
    url, headers, body = calls[0]
    assert url == "https://api.buffer.com" and headers["Authorization"] == "Bearer buf-key"
    inp = body["variables"]["input"]
    assert inp["mode"] == "customScheduled" and inp["dueAt"] == "2026-11-12T17:00:00.000Z"
    assert inp["assets"] == [{"video": {"url": "https://host/media/3.mp4", "metadata": {"thumbnailOffset": 1000}}}]
    assert "createPost(input: $input)" in body["query"]
    assert result["skipped"] == ["youtube"]


def test_buffer_mutation_error_is_raised(monkeypatch):
    monkeypatch.setattr("marketing_agent.publisher.requests.post",
                        lambda *a, **k: FakeResponse({"data": {"createPost": {"message": "Video too long"}}}))
    pub = Publisher("k", dry_run=False, backend="buffer")
    try:
        pub.publish("c", "u", ["tiktok"], "t", WHEN, channel_ids={"tiktok": "ch1"})
    except RuntimeError as exc:
        assert "Video too long" in str(exc)
    else:
        raise AssertionError("expected RuntimeError")


def test_gmail_smtp_email(monkeypatch, tmp_path):
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent["host"], sent["port"] = host, port

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def login(self, user, password):
            sent["login"] = (user, password)

        def send_message(self, msg):
            sent["msg"] = msg

    monkeypatch.setattr(notify.smtplib, "SMTP_SSL", FakeSMTP)
    s = Settings(data_dir=tmp_path, brands_dir=tmp_path, email_to="me@x.com", email_from="agent@x.com",
                 smtp_host="smtp.gmail.com", smtp_password="app-pass")
    assert not s.dry_run("email")
    notify.send_email(s, "Subject", "<b>hi</b>")
    assert sent["host"] == "smtp.gmail.com" and sent["port"] == 465
    assert sent["login"] == ("agent@x.com", "app-pass")
    assert sent["msg"]["To"] == "me@x.com"
    assert "<b>hi</b>" in sent["msg"].get_body(("html",)).get_content()


def test_piper_voice_command_and_render(monkeypatch, tmp_path, brand):
    real_run = media._run
    piper_calls = []

    def fake_run(cmd):
        if cmd[1:3] == ["-m", "piper"]:  # stand in for the voice model: write 1s of silence
            piper_calls.append(cmd)
            out = cmd[cmd.index("-f") + 1]
            return real_run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono", "-t", "1", out])
        return real_run(cmd)

    monkeypatch.setattr(media, "_run", fake_run)
    voice = media.Voice("", "", dry_run=False, piper_model="/models/voice.onnx")
    from marketing_agent.shopify import DEMO_PRODUCTS
    final = media.render_video(make_script(), DEMO_PRODUCTS[0], brand, voice, tmp_path / "w")

    assert len(piper_calls) == 3
    cmd = piper_calls[0]
    assert cmd[cmd.index("-m", 2) + 1] == "/models/voice.onnx"
    assert (tmp_path / "w" / "vo0.txt").read_text() == "Is your water warm by noon?"
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0",
                            str(final)], capture_output=True, text=True, check=True)
    assert set(probe.stdout.split()) == {"video", "audio"}


def test_haiku_request_has_no_fallbacks():
    seen = {}

    class H(BaseHTTPRequestHandler):
        def do_POST(self):
            seen["beta"] = self.headers.get("anthropic-beta")
            seen["body"] = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            resp = {"id": "m", "type": "message", "role": "assistant", "model": "claude-haiku-5-5",
                    "stop_reason": "end_turn", "stop_sequence": None,
                    "content": [{"type": "text", "text": json.dumps({"ideas": []})}],
                    "usage": {"input_tokens": 1, "output_tokens": 1}}
            b = json.dumps(resp).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    import anthropic
    from marketing_agent.llm import ClaudeLLM
    llm = ClaudeLLM("k")
    llm._client = anthropic.Anthropic(api_key="k", base_url=f"http://127.0.0.1:{srv.server_port}")
    assert llm.structured("s", "p", IdeaList).ideas == []
    srv.shutdown()
    assert seen["body"]["model"] == "claude-haiku-5-5"
    assert "fallbacks" not in seen["body"] and not seen["beta"]
    assert seen["body"]["output_config"]["format"]["type"] == "json_schema"
