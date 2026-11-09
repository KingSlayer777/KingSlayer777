# Marketing Agent (MVP)

An agent that markets a Shopify store with **faceless short-form videos** on TikTok, Instagram,
Facebook and YouTube Shorts, waits for **your approval by email**, and tracks **which video made which sale**.

## What it does

**Every day (`daily`)**
1. Pulls your products from Shopify and ranks them by units sold in the last 30 days.
2. Claude proposes video ideas: one product, one buyer problem and one hook per video. It avoids hooks you've
   already used and copies the pattern of hooks that sold best last month.
3. Each post gets its own Shopify discount code and a tracked bio link (UTM tags).
4. Claude writes the script (scenes, on-screen text, voiceover, caption, hashtags).
5. Compliance checks: caption limits, hashtag count, risky claims ("guaranteed", "cure"…), your brand's
   banned claims, and `#ad` on affiliate posts. A failing script is rewritten once, and anything still
   wrong is flagged in the email.
6. Renders a 1080×1920 MP4: product images or brand-colour text cards, big captions and an AI voiceover (ElevenLabs).
7. Emails you one digest with every video, its caption, discount code and **Approve / Reject** buttons.

**When you click Approve (`serve`)**: the video is scheduled for the brand's next posting slot on all its
platforms through Ayrshare. Reject means it is never posted. Each link works only once and is signed,
so nobody can forge it.

**Every week (`report`)**: syncs Shopify orders, credits each order to a video by its discount code
(or by the UTM tag on the link), and emails you revenue per video.

Nothing is ever published without your approval.

## Setup

```bash
pip install -e ".[dev]"          # Python 3.11+, plus ffmpeg on the machine
cp .env.example .env             # fill in keys (see below)
cp brands/example.yaml brands/mystore.yaml   # edit: voice, audience, colours, posting times
python -m marketing_agent status # shows which services are live vs dry-run
```

| Key | Used for | Without it |
|---|---|---|
| `ANTHROPIC_API_KEY` | ideas + scripts (Claude) | **required** |
| `SHOPIFY_STORE_DOMAIN`, `SHOPIFY_ADMIN_TOKEN` | products, discount codes, orders (custom app scopes: `read_products`, `read_orders`, `write_discounts`) | demo products, no orders |
| `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID` | AI voiceover | silent placeholder audio |
| `AYRSHARE_API_KEY` | publishing to all platforms (link your social accounts in Ayrshare) | logs what it would post |
| `RESEND_API_KEY`, `APPROVAL_EMAIL_TO/FROM` | approval + report emails | emails saved to `data/outbox/` |
| `PUBLIC_BASE_URL`, `APPROVAL_SECRET` | where the approval server is reachable; signs the links | localhost |

`PUBLIC_BASE_URL` must be reachable from the internet. Your phone opens the approve links there, and
Ayrshare downloads the videos from `/media/<id>.mp4` there.

## Running it

```bash
python -m marketing_agent serve --brand mystore      # keep running (approval links + video hosting)
python -m marketing_agent daily --brand mystore      # e.g. cron: 0 6 * * *
python -m marketing_agent report --brand mystore     # e.g. cron: 0 8 * * 1
python -m pytest                                      # tests (run fully offline)
```

## Adding brands later
One YAML file per brand in `brands/`. `kind: affiliate` adds `#ad` automatically; `kind: client` keeps
the client's data separate under its own slug. Run `serve` with one `--brand` per brand.

## Not yet tested against live accounts
The code has been checked against the published API docs, but not yet run against live accounts.
Check these on the first real run:
- Shopify GraphQL (API `2025-10`): `discountCodeBasicCreate` with `context: {all: ALL}`, and the
  `images` / `landingPageUrl` fields.
- Ayrshare post payload (`mediaUrls`, `isVideo`, `scheduleDate`, `youTubeOptions`).

## Roadmap
Comment and message replies, trend research from TikTok/Reels data, A/B tests on hooks, affiliate network
sales (Amazon, Impact), a web dashboard, and promoting proven videos as paid ads (with approval before spending).
