"""Research ideas and write video scripts with Claude."""
from __future__ import annotations

import json

from .brand import Brand
from .llm import LLM
from .models import IdeaList, Product, VideoIdea, VideoScript


def _brand_brief(brand: Brand) -> str:
    return (
        f"Brand: {brand.name} ({brand.kind})\n"
        f"Voice: {brand.voice}\n"
        f"Audience: {brand.audience}\n"
        f"Offers: {'; '.join(brand.offers) or 'none'}\n"
        f"Never claim: {'; '.join(brand.banned_claims) or 'nothing listed'}"
    )


SYSTEM = (
    "You are a direct-response short-form video strategist for an e-commerce brand. "
    "Your videos are faceless: product images, bold on-screen text and an AI voiceover. "
    "Every video exists to drive purchases, so each one centres on one product, one buyer "
    "problem and one clear call to action. Write in the brand's voice. Never invent "
    "statistics, reviews, guarantees or medical/financial claims."
)


def generate_ideas(llm: LLM, brand: Brand, products: list[Product], count: int, avoid_hooks: list[str],
                   winning_hooks: list[str] | None = None) -> list[VideoIdea]:
    catalog = [
        {"id": p.id, "title": p.title, "price": p.price, "units_sold_30d": p.units_sold_30d,
         "description": p.description[:400]}
        for p in products
    ]
    prompt = (
        f"{_brand_brief(brand)}\n\nProduct catalog (best sellers first):\n"
        f"{json.dumps(catalog, indent=1)}\n\n"
        f"Propose {count} video ideas for TikTok/Reels/Shorts. Favour proven best sellers but "
        f"spread across products. Use only product ids from the catalog.\n"
        f"Hooks already used recently (do not repeat): {json.dumps(avoid_hooks[-30:])}"
    )
    if winning_hooks:
        prompt += ("\nHooks that drove the most sales recently (reuse their pattern, not their words): "
                   f"{json.dumps(winning_hooks[:10])}")
    ideas = llm.structured(SYSTEM, prompt, IdeaList).ideas
    known = {p.id for p in products}
    return [i for i in ideas if i.product_id in known][:count]


def write_script(llm: LLM, brand: Brand, product: Product, idea: VideoIdea, discount_code: str,
                 feedback: list[str] | None = None) -> VideoScript:
    prompt = (
        f"{_brand_brief(brand)}\n\nProduct: {product.title} ({product.price})\n"
        f"Description: {product.description[:1200]}\n\n"
        f"Angle: {idea.angle}\nHook: {idea.hook}\n\n"
        f"Write a 20-40 second vertical video script. Scene 1 must deliver the hook. "
        f"The last scene is the call to action: 'link in bio' plus discount code {discount_code} "
        f"for {brand.discount_percent}% off."
    )
    if feedback:
        prompt += "\n\nA previous draft failed these checks; fix every one:\n- " + "\n- ".join(feedback)
    return llm.structured(SYSTEM, prompt, VideoScript)
