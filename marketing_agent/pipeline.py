"""The agent's jobs: daily content run, approval handling, weekly sales report."""
from __future__ import annotations

import datetime as dt
import html
import json
import logging
import shutil
from dataclasses import dataclass

from . import compliance, creative, tracking
from .brand import Brand
from .config import Settings
from .llm import LLM
from .media import Voice, render_video
from .models import VideoScript
from .notify import digest_html, send_email
from .publisher import Publisher, next_slot
from .shopify import Shopify
from .store import Store

log = logging.getLogger(__name__)


@dataclass
class Services:
    settings: Settings
    store: Store
    llm: LLM
    shopify: Shopify
    voice: Voice
    publisher: Publisher


def daily_run(svc: Services, brand: Brand) -> list[int]:
    """Research -> script -> compliance -> video -> approval email. Returns pending post ids."""
    s = svc.settings
    products = svc.shopify.best_sellers()
    if not products:
        raise RuntimeError("No products found to promote.")
    by_id = {p.id: p for p in products}
    month_ago = (dt.datetime.now(dt.UTC) - dt.timedelta(days=30)).isoformat(timespec="seconds")
    winners = [r["hook"] for r in svc.store.revenue_by_post(brand.slug, month_ago)]
    ideas = creative.generate_ideas(svc.llm, brand, products, brand.videos_per_day,
                                    svc.store.recent_hooks(brand.slug), winners)
    pending: list[int] = []
    for idea in ideas:
        product = by_id[idea.product_id]
        post_id = svc.store.create_post(brand.slug, product.id, product.title, idea.hook)
        try:
            code = tracking.make_discount_code(brand.slug, post_id)
            svc.shopify.create_discount(code, brand.discount_percent, f"Video post {post_id}")
            link = tracking.tracked_link(f"{brand.store_url.rstrip('/')}/products/{product.handle}", "bio", post_id)

            script = creative.write_script(svc.llm, brand, product, idea, code)
            issues = compliance.check(script, brand)
            if issues:  # one automatic rewrite; anything left is flagged in the email
                script = creative.write_script(svc.llm, brand, product, idea, code, feedback=issues)
                issues = compliance.check(script, brand)

            workdir = s.media_dir / f"post{post_id}"
            video = render_video(script, product, brand, svc.voice, workdir)
            final = s.media_dir / f"{post_id}.mp4"
            shutil.move(video, final)
            shutil.rmtree(workdir, ignore_errors=True)

            svc.store.update(post_id, script_json=script.model_dump_json(),
                             caption=compliance.full_caption(script, brand), discount_code=code,
                             tracked_link=link, video_path=str(final), issues_json=issues, status="pending")
            pending.append(post_id)
        except Exception as exc:  # keep going with the other ideas
            log.exception("Post %s failed", post_id)
            svc.store.update(post_id, status="failed", publish_result=str(exc)[:2000])

    if pending:
        rows = [svc.store.get(i) for i in pending]
        send_email(s, f"[{brand.name}] {len(rows)} video(s) to approve", digest_html(s, brand, rows))
    return pending


def handle_decision(svc: Services, brand: Brand, post_id: int, action: str) -> str:
    status = "approved" if action == "approve" else "rejected"
    if not svc.store.decide(post_id, status):
        post = svc.store.get(post_id)
        return f"Post #{post_id} was already {post['status'] if post else 'missing'}."
    if status == "rejected":
        return f"Post #{post_id} rejected. It will not be published."
    post = svc.store.get(post_id)
    script = VideoScript(**json.loads(post["script_json"]))
    when = next_slot(brand.post_times_utc)
    try:
        result = svc.publisher.publish(post["caption"], f"{svc.settings.public_base_url}/media/{post_id}.mp4",
                                       brand.platforms, script.title, when, channel_ids=brand.buffer_channel_ids)
        svc.store.update(post_id, status="published", publish_result=json.dumps(result)[:4000])
        return f"Post #{post_id} approved and scheduled for {when:%Y-%m-%d %H:%M} UTC on {', '.join(brand.platforms)}."
    except Exception as exc:
        log.exception("Publishing post %s failed", post_id)
        svc.store.update(post_id, status="failed", publish_result=str(exc)[:2000])
        return f"Post #{post_id} approved but publishing failed: {exc}"


def sync_orders(svc: Services, brand: Brand, days: int) -> int:
    since = dt.datetime.now(dt.UTC) - dt.timedelta(days=days)
    codes = svc.store.code_map(brand.slug)
    orders = svc.shopify.orders_since(since)
    for o in orders:
        svc.store.record_order(o["id"], tracking.attribute(o, codes), o["total"], o["currency"], o["created_at"])
    return len(orders)


def weekly_report(svc: Services, brand: Brand, days: int = 7) -> str:
    sync_orders(svc, brand, days)
    since = (dt.datetime.now(dt.UTC) - dt.timedelta(days=days)).isoformat(timespec="seconds")
    rows = svc.store.revenue_by_post(brand.slug, since)
    n_other, other = svc.store.unattributed_revenue(since)
    published = len(svc.store.by_status("published", brand.slug))
    lines = "".join(
        f"<tr><td>#{r['id']}</td><td>{html.escape(r['product_title'])}</td><td>{html.escape(r['hook'])}</td>"
        f"<td>{r['orders']}</td><td>{r['revenue']:.2f} {r['currency'] or ''}</td></tr>"
        for r in rows
    ) or "<tr><td colspan=5>No orders traced to videos yet.</td></tr>"
    total = sum(r["revenue"] for r in rows)
    body = (f"<div style='font-family:sans-serif'><h2>{html.escape(brand.name)}: last {days} days</h2>"
            f"<p>Revenue traced to videos: <b>{total:.2f}</b> · Other orders: {n_other} ({other:.2f}) · "
            f"Videos published so far: {published}</p>"
            f"<table border=1 cellpadding=6 style='border-collapse:collapse'><tr><th>Post</th><th>Product</th>"
            f"<th>Hook</th><th>Orders</th><th>Revenue</th></tr>{lines}</table>"
            f"<p>Top-earning hooks are fed back into tomorrow's idea research.</p></div>")
    send_email(svc.settings, f"[{brand.name}] Weekly sales report", body)
    return body
