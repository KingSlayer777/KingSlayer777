"""Command line: `python -m marketing_agent <command> --brand <slug>`."""
from __future__ import annotations

import argparse
import logging

from .brand import load_brand
from .config import load_settings
from .media import Voice
from .pipeline import Services, daily_run, weekly_report
from .publisher import Publisher
from .shopify import Shopify
from .store import Store


def build_services(settings, llm=None) -> Services:
    if llm is None:
        if settings.dry_run("claude"):
            raise SystemExit("ANTHROPIC_API_KEY is required: the agent uses Claude to research and write.")
        from .llm import ClaudeLLM
        llm = ClaudeLLM(settings.anthropic_key, settings.model)
    return Services(
        settings=settings,
        store=Store(settings.db_path),
        llm=llm,
        shopify=Shopify(settings.shopify_domain, settings.shopify_token, settings.dry_run("shopify")),
        voice=Voice(settings.elevenlabs_key, settings.elevenlabs_voice, settings.dry_run("voice"),
                    piper_model=settings.piper_model),
        publisher=Publisher(settings.buffer_key or settings.ayrshare_key, settings.dry_run("publish"),
                            backend="buffer" if settings.buffer_key else "ayrshare"),
    )


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="marketing-agent")
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_ in [("daily", "Research, script and render today's videos, then email them for approval"),
                        ("report", "Sync Shopify orders and email the sales report")]:
        p = sub.add_parser(name, help=help_)
        p.add_argument("--brand", required=True)
    p = sub.add_parser("serve", help="Run the approve/reject + media server")
    p.add_argument("--brand", action="append", required=True, help="Brand slug(s) to serve")
    p.add_argument("--port", type=int, default=8787)
    p = sub.add_parser("status", help="Show which services are live and which run in dry-run")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    settings = load_settings()

    if args.command == "status":
        for service in ("claude", "shopify", "voice", "publish", "email"):
            print(f"{service:8} {'DRY-RUN' if settings.dry_run(service) else 'live'}")
        return

    svc = build_services(settings)
    if args.command == "daily":
        ids = daily_run(svc, load_brand(settings.brands_dir, args.brand))
        print(f"{len(ids)} video(s) waiting for approval: {ids}")
    elif args.command == "report":
        weekly_report(svc, load_brand(settings.brands_dir, args.brand))
        print("Report sent.")
    elif args.command == "serve":
        from .server import serve
        serve(svc, {b: load_brand(settings.brands_dir, b) for b in args.brand}, port=args.port)
