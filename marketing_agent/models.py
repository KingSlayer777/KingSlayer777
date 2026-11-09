"""Data shapes shared across the pipeline."""
from __future__ import annotations

from pydantic import BaseModel, Field


class Product(BaseModel):
    id: str
    title: str
    handle: str
    description: str = ""
    price: str = ""
    image_urls: list[str] = Field(default_factory=list)
    units_sold_30d: int = 0
    affiliate_url: str = ""  # set for affiliate products


class VideoIdea(BaseModel):
    product_id: str
    angle: str = Field(description="The content angle, e.g. problem/solution, before/after, myth-busting")
    hook: str = Field(description="First-2-seconds hook line shown on screen and spoken")
    why_it_sells: str


class IdeaList(BaseModel):
    ideas: list[VideoIdea]


class Scene(BaseModel):
    on_screen_text: str = Field(description="Max ~8 words, big bold caption")
    voiceover: str = Field(description="What the AI voice says during this scene")
    visual: str = Field(description="'product' to show a product image, or 'text' for a bold text card")


class VideoScript(BaseModel):
    title: str
    scenes: list[Scene] = Field(description="4-7 scenes; total spoken length 20-40 seconds")
    caption: str = Field(description="Post caption without hashtags, ending in a call to action")
    hashtags: list[str] = Field(description="3-6 hashtags, without the # sign")
