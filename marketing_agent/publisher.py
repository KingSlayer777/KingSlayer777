"""Publishing through Ayrshare (TikTok, Instagram, Facebook, YouTube) via its official API."""
from __future__ import annotations

import datetime as dt
import logging

import requests

log = logging.getLogger(__name__)


def next_slot(post_times_utc: list[str], now: dt.datetime | None = None) -> dt.datetime:
    """The next HH:MM (UTC) slot from the brand's posting times, at least 10 minutes away."""
    now = now or dt.datetime.now(dt.UTC)
    earliest = now + dt.timedelta(minutes=10)
    for day in range(0, 3):
        for hhmm in sorted(post_times_utc):
            h, m = map(int, hhmm.split(":"))
            slot = (now + dt.timedelta(days=day)).replace(hour=h, minute=m, second=0, microsecond=0)
            if slot >= earliest:
                return slot
    return earliest


class Publisher:
    def __init__(self, api_key: str, dry_run: bool):
        self.api_key, self.dry_run = api_key, dry_run

    def publish(self, caption: str, video_url: str, platforms: list[str], title: str, when: dt.datetime) -> dict:
        payload = {
            "post": caption,
            "platforms": platforms,
            "mediaUrls": [video_url],
            "isVideo": True,
            "scheduleDate": when.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        if "youtube" in platforms:
            payload["youTubeOptions"] = {"title": title[:100], "shorts": True, "visibility": "public"}
        if self.dry_run:
            log.info("[dry-run] Would publish to %s at %s: %s", platforms, payload["scheduleDate"], video_url)
            return {"dry_run": True, **payload}
        r = requests.post(
            "https://api.ayrshare.com/api/post",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json=payload,
            timeout=60,
        )
        r.raise_for_status()
        return r.json()
