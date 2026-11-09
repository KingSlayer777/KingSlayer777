import datetime as dt

from conftest import make_script

from marketing_agent import compliance, notify, tracking
from marketing_agent.brand import Brand
from marketing_agent.publisher import next_slot
from marketing_agent.store import Store


def test_clean_script_passes(brand):
    assert compliance.check(make_script(), brand) == []


def test_banned_and_risky_claims_flagged(brand):
    script = make_script(caption="Guaranteed results with a lifetime warranty.")
    issues = compliance.check(script, brand)
    assert any("guaranteed" in i for i in issues)
    assert any("lifetime warranty" in i for i in issues)


def test_too_many_hashtags_flagged(brand):
    issues = compliance.check(make_script(hashtags=[f"t{i}" for i in range(9)]), brand)
    assert any("hashtags" in i for i in issues)


def test_affiliate_caption_gets_disclosure():
    aff = Brand(slug="aff", name="Aff", kind="affiliate")
    caption = compliance.full_caption(make_script(), aff)
    assert "#ad" in caption
    assert compliance.check(make_script(), aff) == []


def test_tracked_link_and_attribution():
    link = tracking.tracked_link("https://shop.example/products/x", "bio", 42)
    assert "utm_content=post42" in link and "utm_source=bio" in link
    codes = {"DEMO42AB12": 42}
    assert tracking.attribute({"discount_codes": ["demo42ab12"]}, codes) == 42
    assert tracking.attribute({"discount_codes": [], "landing_page": link}, codes) == 42
    assert tracking.attribute({"discount_codes": ["OTHER"], "landing_page": "/"}, codes) is None


def test_discount_codes_unique_and_prefixed():
    codes = {tracking.make_discount_code("my-shop", 7) for _ in range(20)}
    assert all(c.startswith("MYSHOP7") for c in codes)
    assert len(codes) > 1


def test_signed_links():
    tok = notify.sign("s", 5, "approve")
    assert notify.verify("s", 5, "approve", tok)
    assert not notify.verify("s", 5, "reject", tok)
    assert not notify.verify("s", 6, "approve", tok)
    assert not notify.verify("other", 5, "approve", tok)


def test_decide_only_once(tmp_path):
    store = Store(tmp_path / "db.sqlite")
    pid = store.create_post("demo", "p1", "Product", "hook")
    assert not store.decide(pid, "approved")  # still a draft, not pending
    store.update(pid, status="pending")
    assert store.decide(pid, "approved")
    assert not store.decide(pid, "rejected")
    assert store.get(pid)["status"] == "approved"


def test_next_slot_picks_upcoming_time():
    now = dt.datetime(2026, 11, 9, 16, 0, tzinfo=dt.UTC)
    assert next_slot(["17:00", "23:00"], now) == now.replace(hour=17)
    late = dt.datetime(2026, 11, 9, 23, 55, tzinfo=dt.UTC)
    assert next_slot(["17:00", "23:00"], late) == dt.datetime(2026, 11, 10, 17, 0, tzinfo=dt.UTC)
