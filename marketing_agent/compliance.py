"""Deterministic checks run on every script before it reaches the approval email."""
from __future__ import annotations

import re

from .brand import Brand
from .models import VideoScript

# Caption limits per platform (characters).
CAPTION_LIMITS = {"tiktok": 2200, "instagram": 2200, "facebook": 63206, "youtube": 5000}
MAX_HASHTAGS = 6
DISCLOSURE = "#ad"
RISKY_PHRASES = [
    "guaranteed", "cure", "cures", "100% effective", "risk-free", "doctor recommended",
    "clinically proven", "get rich", "lose weight fast", "best in the world",
]


def full_caption(script: VideoScript, brand: Brand) -> str:
    tags = [f"#{t.lstrip('#')}" for t in script.hashtags]
    if brand.kind == "affiliate" and DISCLOSURE not in tags:
        tags.insert(0, DISCLOSURE)
    return f"{script.caption.strip()}\n\n{' '.join(tags)}".strip()


def check(script: VideoScript, brand: Brand) -> list[str]:
    issues: list[str] = []
    caption = full_caption(script, brand)
    text = " ".join([script.caption] + [s.voiceover + " " + s.on_screen_text for s in script.scenes]).lower()

    for platform in brand.platforms:
        limit = CAPTION_LIMITS.get(platform)
        if limit and len(caption) > limit:
            issues.append(f"Caption is {len(caption)} chars; {platform} allows {limit}.")
    if len(script.hashtags) > MAX_HASHTAGS:
        issues.append(f"{len(script.hashtags)} hashtags; keep to {MAX_HASHTAGS} or fewer.")
    if not 3 <= len(script.scenes) <= 8:
        issues.append(f"{len(script.scenes)} scenes; expected 3-8.")
    for scene in script.scenes:
        if len(scene.on_screen_text.split()) > 10:
            issues.append(f"On-screen text too long to read: '{scene.on_screen_text}'")
    for phrase in RISKY_PHRASES + [c.lower() for c in brand.banned_claims]:
        if re.search(rf"\b{re.escape(phrase)}\b", text):
            issues.append(f"Risky or banned claim: '{phrase}'")
    if brand.kind == "affiliate" and DISCLOSURE not in caption:
        issues.append("Affiliate post is missing the #ad disclosure.")
    return issues
