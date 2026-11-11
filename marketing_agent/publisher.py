"""Publishing: Buffer (free plan available) or Ayrshare, both through their official APIs."""
from __future__ import annotations

import datetime as dt
import logging

import requests

log = logging.getLogger(__name__)

BUFFER_MUTATION = """
mutation CreatePost($input: CreatePostInput!) {
  createPost(input: $input) {
    ... on PostActionSuccess { post { id dueAt } }
    ... on MutationError { message }
  }
}"""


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
    def __init__(self, api_key: str, dry_run: bool, backend: str = "ayrshare", channel_ids: dict | None = None):
        self.api_key, self.dry_run, self.backend = api_key, dry_run, backend
        self.channel_ids = channel_ids or {}

    def publish(self, caption: str, video_url: str, platforms: list[str], title: str, when: dt.datetime,
                channel_ids: dict | None = None) -> dict:
        if self.backend == "buffer":
            return self._buffer(caption, video_url, platforms, when, channel_ids or self.channel_ids)
        return self._ayrshare(caption, video_url, platforms, title, when)

    def _buffer(self, caption, video_url, platforms, when, channel_ids) -> dict:
        missing = [p for p in platforms if not channel_ids.get(p)]
        if missing:
            log.warning("No Buffer channel id for %s; those platforms are skipped", missing)
        results = {}
        for platform in [p for p in platforms if channel_ids.get(p)]:
            variables = {"input": {
                "text": caption,
                "channelId": channel_ids[platform],
                "schedulingType": "automatic",
                "mode": "customScheduled",
                "dueAt": when.strftime("%Y-%m-%dT%H:%M:%S.000Z"),
                "assets": [{"video": {"url": video_url, "metadata": {"thumbnailOffset": 1000}}}],
            }}
            if self.dry_run:
                log.info("[dry-run] Would schedule on Buffer (%s): %s", platform, video_url)
                results[platform] = {"dry_run": True, **variables["input"]}
                continue
            r = requests.post("https://api.buffer.com",
                              headers={"Authorization": f"Bearer {self.api_key}"},
                              json={"query": BUFFER_MUTATION, "variables": variables}, timeout=60)
            r.raise_for_status()
            body = r.json()
            if body.get("errors"):
                raise RuntimeError(f"Buffer error for {platform}: {body['errors']}")
            created = body["data"]["createPost"]
            if "message" in created:
                raise RuntimeError(f"Buffer rejected the {platform} post: {created['message']}")
            results[platform] = created
        return {"backend": "buffer", "skipped": missing, "posts": results}

    def _ayrshare(self, caption, video_url, platforms, title, when) -> dict:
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
