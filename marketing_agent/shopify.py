"""Shopify Admin GraphQL: products, discount codes, orders.

In dry-run mode (no credentials) it returns demo products and no orders.
"""
from __future__ import annotations

import datetime as dt
import logging
from collections import Counter

import requests

from .models import Product

log = logging.getLogger(__name__)
API_VERSION = "2025-10"

DEMO_PRODUCTS = [
    Product(id="gid://shopify/Product/1", title="Demo Insulated Bottle", handle="insulated-bottle",
            description="Keeps drinks cold for 24 hours. Leak-proof lid. Fits car cup holders.",
            price="29.00 USD", units_sold_30d=120),
    Product(id="gid://shopify/Product/2", title="Demo Travel Organizer", handle="travel-organizer",
            description="Six compartments for cables, chargers and passports. Water-resistant.",
            price="24.00 USD", units_sold_30d=75),
]

PRODUCTS_QUERY = """
query Products($q: String) {
  products(first: 50, query: $q) {
    nodes {
      id title handle description
      priceRangeV2 { minVariantPrice { amount currencyCode } }
      images(first: 3) { nodes { url } }
    }
  }
}"""

ORDERS_QUERY = """
query Orders($q: String, $after: String) {
  orders(first: 100, query: $q, after: $after) {
    pageInfo { hasNextPage endCursor }
    nodes {
      id name createdAt discountCodes landingPageUrl
      totalPriceSet { shopMoney { amount currencyCode } }
      lineItems(first: 50) { nodes { quantity product { id } } }
    }
  }
}"""

DISCOUNT_MUTATION = """
mutation CreateCode($d: DiscountCodeBasicInput!) {
  discountCodeBasicCreate(basicCodeDiscount: $d) {
    codeDiscountNode { id }
    userErrors { field message }
  }
}"""


class Shopify:
    def __init__(self, domain: str, token: str, dry_run: bool):
        self.domain, self.token, self.dry_run = domain, token, dry_run

    def _gql(self, query: str, variables: dict) -> dict:
        r = requests.post(
            f"https://{self.domain}/admin/api/{API_VERSION}/graphql.json",
            json={"query": query, "variables": variables},
            headers={"X-Shopify-Access-Token": self.token},
            timeout=30,
        )
        r.raise_for_status()
        body = r.json()
        if body.get("errors"):
            raise RuntimeError(f"Shopify GraphQL error: {body['errors']}")
        return body["data"]

    def orders_since(self, since: dt.datetime) -> list[dict]:
        if self.dry_run:
            return []
        out, after = [], None
        while True:
            data = self._gql(ORDERS_QUERY, {"q": f"created_at:>={since.date().isoformat()}", "after": after})
            page = data["orders"]
            for o in page["nodes"]:
                out.append({
                    "id": o["id"], "name": o["name"], "created_at": o["createdAt"],
                    "discount_codes": o.get("discountCodes") or [],
                    "landing_page": o.get("landingPageUrl") or "",
                    "total": float(o["totalPriceSet"]["shopMoney"]["amount"]),
                    "currency": o["totalPriceSet"]["shopMoney"]["currencyCode"],
                    "product_ids": [li["product"]["id"] for li in o["lineItems"]["nodes"] if li.get("product")],
                    "quantities": [li["quantity"] for li in o["lineItems"]["nodes"] if li.get("product")],
                })
            if not page["pageInfo"]["hasNextPage"]:
                return out
            after = page["pageInfo"]["endCursor"]

    def best_sellers(self) -> list[Product]:
        if self.dry_run:
            log.info("[dry-run] Shopify: using demo products")
            return list(DEMO_PRODUCTS)
        nodes = self._gql(PRODUCTS_QUERY, {"q": "status:active"})["products"]["nodes"]
        sold: Counter = Counter()
        for o in self.orders_since(dt.datetime.now(dt.UTC) - dt.timedelta(days=30)):
            for pid, qty in zip(o["product_ids"], o["quantities"]):
                sold[pid] += qty
        products = [
            Product(
                id=n["id"], title=n["title"], handle=n["handle"], description=n.get("description") or "",
                price=f'{n["priceRangeV2"]["minVariantPrice"]["amount"]} {n["priceRangeV2"]["minVariantPrice"]["currencyCode"]}',
                image_urls=[i["url"] for i in n["images"]["nodes"]],
                units_sold_30d=sold[n["id"]],
            )
            for n in nodes
        ]
        return sorted(products, key=lambda p: p.units_sold_30d, reverse=True)

    def create_discount(self, code: str, percent: int, title: str) -> None:
        if self.dry_run:
            log.info("[dry-run] Shopify: would create discount code %s (%s%% off)", code, percent)
            return
        data = self._gql(DISCOUNT_MUTATION, {"d": {
            "title": title, "code": code,
            "startsAt": dt.datetime.now(dt.UTC).isoformat(),
            "context": {"all": "ALL"},
            "customerGets": {"value": {"percentage": percent / 100}, "items": {"all": True}},
            "appliesOncePerCustomer": True,
        }})
        errors = data["discountCodeBasicCreate"]["userErrors"]
        if errors:
            raise RuntimeError(f"Shopify rejected discount {code}: {errors}")
