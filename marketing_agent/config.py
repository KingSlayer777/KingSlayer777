"""Settings read from the environment (and an optional .env file).

A service whose credentials are missing runs in dry-run mode: the agent
does the work locally and logs what it would have sent.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip())


@dataclass
class Settings:
    data_dir: Path
    brands_dir: Path
    model: str = "claude-opus-5-5"
    anthropic_key: str = ""
    shopify_domain: str = ""
    shopify_token: str = ""
    elevenlabs_key: str = ""
    elevenlabs_voice: str = ""
    ayrshare_key: str = ""
    resend_key: str = ""
    email_to: str = ""
    email_from: str = ""
    public_base_url: str = "http://localhost:8787"
    approval_secret: str = "change-me"
    extra: dict = field(default_factory=dict)

    @property
    def db_path(self) -> Path:
        return self.data_dir / "agent.db"

    @property
    def media_dir(self) -> Path:
        return self.data_dir / "media"

    @property
    def outbox_dir(self) -> Path:
        return self.data_dir / "outbox"

    def dry_run(self, service: str) -> bool:
        needed = {
            "claude": [self.anthropic_key],
            "shopify": [self.shopify_domain, self.shopify_token],
            "voice": [self.elevenlabs_key, self.elevenlabs_voice],
            "publish": [self.ayrshare_key],
            "email": [self.resend_key, self.email_to, self.email_from],
        }[service]
        return not all(needed)


def load_settings(root: Path | None = None) -> Settings:
    root = root or Path.cwd()
    _load_dotenv(root / ".env")
    env = os.environ.get
    s = Settings(
        data_dir=Path(env("MARKETING_DATA_DIR", str(root / "data"))),
        brands_dir=Path(env("MARKETING_BRANDS_DIR", str(root / "brands"))),
        model=env("MARKETING_MODEL", "claude-opus-5-5"),
        anthropic_key=env("ANTHROPIC_API_KEY", ""),
        shopify_domain=env("SHOPIFY_STORE_DOMAIN", ""),
        shopify_token=env("SHOPIFY_ADMIN_TOKEN", ""),
        elevenlabs_key=env("ELEVENLABS_API_KEY", ""),
        elevenlabs_voice=env("ELEVENLABS_VOICE_ID", ""),
        ayrshare_key=env("AYRSHARE_API_KEY", ""),
        resend_key=env("RESEND_API_KEY", ""),
        email_to=env("APPROVAL_EMAIL_TO", ""),
        email_from=env("APPROVAL_EMAIL_FROM", ""),
        public_base_url=env("PUBLIC_BASE_URL", "http://localhost:8787").rstrip("/"),
        approval_secret=env("APPROVAL_SECRET", "change-me"),
    )
    for d in (s.data_dir, s.media_dir, s.outbox_dir):
        d.mkdir(parents=True, exist_ok=True)
    return s
