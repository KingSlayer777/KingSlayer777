"""Brand profiles: one YAML file per brand under brands/."""
from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class Brand(BaseModel):
    slug: str
    name: str
    kind: str = Field("own", description="own | client | affiliate")
    store_url: str = ""
    voice: str = "Friendly, confident, plain-spoken. No hype words."
    audience: str = ""
    offers: list[str] = Field(default_factory=list)
    banned_claims: list[str] = Field(default_factory=list)
    platforms: list[str] = Field(default_factory=lambda: ["tiktok", "instagram", "facebook", "youtube"])
    buffer_channel_ids: dict[str, str] = Field(default_factory=dict, description="platform -> Buffer channel id")
    videos_per_day: int = 2
    post_times_utc: list[str] = Field(default_factory=lambda: ["17:00", "23:00"])
    discount_percent: int = 10
    brand_color: str = "#111111"
    text_color: str = "#FFFFFF"


def load_brand(brands_dir: Path, slug: str) -> Brand:
    path = brands_dir / f"{slug}.yaml"
    if not path.exists():
        raise FileNotFoundError(f"No brand profile at {path}. Copy brands/example.yaml to start one.")
    data = yaml.safe_load(path.read_text()) or {}
    data.setdefault("slug", slug)
    return Brand(**data)
