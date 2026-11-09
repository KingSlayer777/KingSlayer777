import json
import subprocess

from conftest import FakeLLM, FakeShopify, make_script

from marketing_agent.media import duration
from marketing_agent.pipeline import daily_run, handle_decision, weekly_report


def test_daily_run_renders_video_and_emails_digest(services, brand, settings):
    shop = FakeShopify()
    svc = services(shopify=shop)
    ids = daily_run(svc, brand)

    assert len(ids) == 1  # the idea for an unknown product id is dropped
    post = svc.store.get(ids[0])
    assert post["status"] == "pending"
    assert post["discount_code"] == shop.codes[0]
    assert "utm_content=post" in post["tracked_link"]

    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", post["video_path"]],
                           capture_output=True, text=True, check=True)
    assert probe.stdout.strip() == "1080,1920"
    assert duration(post["video_path"]) > 3

    emails = list(settings.outbox_dir.glob("*.html"))
    assert len(emails) == 1
    body = emails[0].read_text()
    assert f"/approve?post={ids[0]}&token=" in body and "Warm water by noon?" in body


def test_failed_compliance_triggers_rewrite(services, brand):
    bad = make_script(caption="Guaranteed to work.")
    llm = FakeLLM(scripts=[bad, make_script()])
    svc = services(llm=llm)
    ids = daily_run(svc, brand)
    assert json.loads(svc.store.get(ids[0])["issues_json"]) == []
    assert "fix every one" in llm.prompts[-1]


def test_approve_publishes_and_reject_does_not(services, brand):
    svc = services()
    first = daily_run(svc, brand)[0]
    msg = handle_decision(svc, brand, first, "approve")
    assert "scheduled" in msg
    post = svc.store.get(first)
    assert post["status"] == "published"
    sent = json.loads(post["publish_result"])
    assert sent["platforms"] == brand.platforms and sent["mediaUrls"][0].endswith(f"/media/{first}.mp4")
    assert "already" in handle_decision(svc, brand, first, "reject")

    second = daily_run(svc, brand)[0]
    handle_decision(svc, brand, second, "reject")
    assert svc.store.get(second)["status"] == "rejected"


def test_weekly_report_attributes_orders(services, brand, settings):
    svc = services()
    pid = daily_run(svc, brand)[0]
    code = svc.store.get(pid)["discount_code"]
    svc.shopify = FakeShopify(orders=[
        {"id": "o1", "discount_codes": [code], "landing_page": "", "total": 29.0, "currency": "USD",
         "created_at": "2099-01-01T00:00:00Z"},
        {"id": "o2", "discount_codes": [], "landing_page": "", "total": 10.0, "currency": "USD",
         "created_at": "2099-01-01T00:00:00Z"},
    ])
    body = weekly_report(svc, brand)
    assert "29.00" in body and "Other orders: 1" in body
