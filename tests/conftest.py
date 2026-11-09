import pytest

from marketing_agent.brand import Brand
from marketing_agent.config import Settings
from marketing_agent.media import Voice
from marketing_agent.models import IdeaList, Scene, VideoIdea, VideoScript
from marketing_agent.pipeline import Services
from marketing_agent.publisher import Publisher
from marketing_agent.shopify import Shopify
from marketing_agent.store import Store


def make_script(caption="Cold drinks all day. Tap the link in bio.", hashtags=("hydration", "travel", "gear")):
    return VideoScript(
        title="Why your bottle fails by noon",
        scenes=[
            Scene(on_screen_text="Warm water by noon?", voiceover="Is your water warm by noon?", visual="text"),
            Scene(on_screen_text="24 hours cold", voiceover="This bottle keeps it cold all day.", visual="product"),
            Scene(on_screen_text="Code SAVE10", voiceover="Link in bio. Use the code for ten percent off.", visual="text"),
        ],
        caption=caption,
        hashtags=list(hashtags),
    )


class FakeLLM:
    def __init__(self, scripts=None):
        self.prompts = []
        self.scripts = list(scripts or [])

    def structured(self, system, prompt, schema):
        self.prompts.append(prompt)
        if schema is IdeaList:
            return IdeaList(ideas=[
                VideoIdea(product_id="gid://shopify/Product/1", angle="problem/solution",
                          hook="Warm water by noon?", why_it_sells="Common pain"),
                VideoIdea(product_id="gid://shopify/Product/999", angle="x", hook="unknown product", why_it_sells="x"),
            ])
        return self.scripts.pop(0) if self.scripts else make_script()


class FakeShopify(Shopify):
    def __init__(self, orders=None):
        super().__init__("", "", dry_run=True)
        self.orders = orders or []
        self.codes = []

    def create_discount(self, code, percent, title):
        self.codes.append(code)

    def orders_since(self, since):
        return self.orders


@pytest.fixture
def brand():
    return Brand(slug="demo", name="Demo Store", store_url="https://demo.example", banned_claims=["lifetime warranty"])


@pytest.fixture
def settings(tmp_path):
    s = Settings(data_dir=tmp_path, brands_dir=tmp_path, approval_secret="test-secret")
    for d in (s.media_dir, s.outbox_dir):
        d.mkdir(parents=True, exist_ok=True)
    return s


@pytest.fixture
def services(settings):
    def build(llm=None, shopify=None):
        return Services(settings=settings, store=Store(settings.db_path), llm=llm or FakeLLM(),
                        shopify=shopify or FakeShopify(), voice=Voice("", "", dry_run=True),
                        publisher=Publisher("", dry_run=True))
    return build
