# Marketing Agent

An agent that markets a Shopify store with **faceless short-form videos** on TikTok, Instagram,
Facebook and YouTube Shorts. It waits for **your approval by email** before anything is posted, and it
tracks **which video made which sale**.

The default setup is the **near-free route**: everything is free except the AI brain
(Claude Haiku 5.5, which costs well under $1/month at 2 videos a day).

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
6. Renders a 1080×1920 MP4: product images or brand-colour text cards, big captions and a voiceover.
7. Emails you one digest with every video, its caption, discount code and **Approve / Reject** buttons.

**When you click Approve (`serve`)**: the video is scheduled for the brand's next posting slot on each
connected channel. Reject means it is never posted. Each link works only once and is signed, so nobody
can forge it.

**Every week (`report`)**: syncs Shopify orders, credits each order to a video by its discount code
(or by the UTM tag on the link), and emails you revenue per video.

## Services and cost

| Part | Near-free (default) | Paid upgrade |
|---|---|---|
| Brain | Claude Haiku 5.5: under $1/month | `MARKETING_MODEL=claude-opus-5-5`: a few $/month |
| Voice | Piper (free, runs on your server) | ElevenLabs |
| Posting | Buffer free plan (up to 3 channels) | Ayrshare, or a paid Buffer plan |
| Email | Gmail with an app password | Resend |
| Server | Oracle Cloud Always Free VM | Any $5–10/month VM |
| Video, Shopify | FFmpeg and the Shopify API: free | n/a |

The agent picks Buffer if `BUFFER_API_KEY` is set (otherwise Ayrshare), Gmail if `SMTP_*` is set
(otherwise Resend), and Piper if `PIPER_MODEL` is set (otherwise ElevenLabs).

## Setup (near-free route)

1. **Anthropic**: create a key at console.anthropic.com and add a few dollars of credit.
2. **Shopify**: Settings → Apps and sales channels → Develop apps → create an app with scopes
   `read_products, read_orders, write_discounts, read_discounts` → install → copy the Admin API token.
   (If Shopify sends you to its Developer Dashboard instead, create the app there with the same scopes.)
3. **Gmail**: turn on 2-Step Verification, then create an **App password** (Google Account → Security).
   Use it as `SMTP_PASSWORD`.
4. **Buffer**: sign up (free plan), connect up to 3 channels, create an API key in Buffer's developer
   settings, and put each channel's id under `buffer_channel_ids` in your brand file.
   Instagram must be a Business/Creator account.
5. **Piper voice**: download a voice whose licence allows **commercial use**. Check the voice's
   MODEL_CARD. Do **not** use voices built on *lessac* or *ryan*: those recordings are licensed for
   research only. The Piper project lists commercially usable voices in `docs/COMMERCIAL_USE.md` at
   github.com/OHF-Voice/piper1-gpl. Set `PIPER_MODEL=/path/to/voice.onnx` and keep the `.onnx.json`
   file next to it.
6. Fill in `.env` from `.env.example`, copy `brands/example.yaml` to `brands/<your-slug>.yaml`, and check:
   `python -m marketing_agent status`.

## Free server (Oracle Cloud Always Free)

Sign up at oracle.com/cloud/free. A card is requested to verify your identity, but Always Free resources
are not charged. Create an Ubuntu VM marked "Always Free eligible" and open port 8787 in its security
list. Then, on the server:

```text
sudo apt update && sudo apt install -y python3-pip python3-venv ffmpeg git
git clone https://github.com/KingSlayer777/KingSlayer777.git agent && cd agent
python3 -m venv .venv && . .venv/bin/activate && pip install -e . piper-tts
cp .env.example .env && nano .env        # set PUBLIC_BASE_URL=http://<server-ip>:8787 and the keys
nohup .venv/bin/python -m marketing_agent serve --brand mystore > serve.log 2>&1 &
crontab -e                               # then add the two schedule lines below

0 6 * * *  cd ~/agent && .venv/bin/python -m marketing_agent daily  --brand mystore >> daily.log 2>&1
0 8 * * 1  cd ~/agent && .venv/bin/python -m marketing_agent report --brand mystore >> report.log 2>&1
```

Free capacity is sometimes sold out in busy regions. If so, try another region or try again later.

## Commands

```text
python -m marketing_agent status                    # which services are live vs dry-run
python -m marketing_agent daily  --brand mystore    # make today's videos + approval email
python -m marketing_agent serve  --brand mystore    # approve/reject links + video hosting
python -m marketing_agent report --brand mystore    # weekly sales report
python -m pytest                                    # tests (run fully offline)
```

## Adding brands later
One YAML file per brand in `brands/`. `kind: affiliate` adds `#ad` automatically; `kind: client` keeps
the client's data separate under its own slug. Run `serve` with one `--brand` per brand.

## Not yet tested against live accounts
These are written to the published API docs but haven't been run against real accounts yet. Check them on
the first real run:
- Buffer `createPost` with a video asset (from developers.buffer.com). YouTube may need a video title
  that the API call doesn't send yet.
- Shopify GraphQL (API `2025-10`): `discountCodeBasicCreate` with `context: {all: ALL}`, and the
  `images` / `landingPageUrl` fields.
- Ayrshare payload (paid route only).

## Roadmap
Comment and message replies, trend research from TikTok/Reels data, A/B tests on hooks, affiliate network
sales (Amazon, Impact), a web dashboard, and promoting proven videos as paid ads (with approval before spending).
