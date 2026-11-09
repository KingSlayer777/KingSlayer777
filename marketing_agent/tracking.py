"""Per-post discount codes and tracked links, and matching orders back to posts."""
from __future__ import annotations

import re
import secrets
from urllib.parse import urlencode


def make_discount_code(brand_slug: str, post_id: int) -> str:
    prefix = re.sub(r"[^A-Z0-9]", "", brand_slug.upper())[:6] or "SAVE"
    return f"{prefix}{post_id}{secrets.token_hex(2).upper()}"


def tracked_link(base_url: str, platform: str, post_id: int, campaign: str = "faceless_video") -> str:
    params = {"utm_source": platform, "utm_medium": "social", "utm_campaign": campaign,
              "utm_content": f"post{post_id}"}
    sep = "&" if "?" in base_url else "?"
    return f"{base_url}{sep}{urlencode(params)}"


_UTM_POST = re.compile(r"utm_content=post(\d+)")


def attribute(order: dict, code_to_post: dict[str, int]) -> int | None:
    """Return the post id an order came from: discount code first, then utm_content."""
    for code in order.get("discount_codes", []):
        if code.upper() in code_to_post:
            return code_to_post[code.upper()]
    match = _UTM_POST.search(order.get("landing_page", "") or "")
    return int(match.group(1)) if match else None
