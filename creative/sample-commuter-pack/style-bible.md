# Style bible: Sample commuter pack ad

A test run of the `ai-visual-production` skill. Every image or video task in this project starts
by reading this file and ends by updating it.

## Brief
- Client / brand: Example Store (brand file: `brands/example.yaml`)
- Product or story: "Daily Carry" commuter backpack. This is a made-up sample product, not a real
  store item.
- Audience: busy commuters and travellers aged 25-45 who want gear that just works
- Deliverables: one 15-second vertical (9:16) faceless product ad for TikTok, Reels and Shorts
- Must avoid: hype words, "lifetime warranty" (banned claim), faces, any real brand marks

## Look
- Mood: calm, practical, early-morning commute; quiet confidence, not hype
- Palette: navy #14213D (product and grade), white #FFFFFF (end-card text), warm sodium-lamp
  accents against cool blue hour
- Lighting: blue-hour daylight with warm practical lights; soft, directional
- Formats: 9:16 video; product sheet 1:1; location 9:16
- Style mix: clean cinematic product shots, hands only (faceless)

## Elements (reusable references)

| Tag | What | Model that made it | File / asset id | Notes |
|---|---|---|---|---|
| @DailyCarryPack | navy backpack, two-angle sheet | Seedream 5.5 | (pending) | no logos, no text |
| @Platform | commuter rail platform, blue hour, three-quarter view | Soul Cinema | (pending) | |

## Model choices for this project
- Casting: none (faceless, hands only) · Locations: Soul Cinema · Product: Seedream 5.5 ·
  Text: added in the edit, not generated · Video: Seedance 2.5 (omni reference)

## Shot list (15 s, 9:16)
| Time | Shot | Camera | Sound | Elements |
|---|---|---|---|---|
| 0-2 s | Macro: rain beads roll off the navy fabric | Slow push-in, shallow focus | Light rain | @DailyCarryPack |
| 2-5 s | Hands unzip the main compartment and slide a laptop into the padded sleeve | Top-down, static | Zip, soft thud | @DailyCarryPack |
| 5-8 s | Hands drop keys, earbuds case and a bottle into their pockets and zip it shut | Close side angle, slight handheld | Small clicks, zip | @DailyCarryPack |
| 8-11 s | From behind the shoulder: the pack swings on as a train pulls in | Over-the-shoulder, no face | Train arriving, rising beat | @DailyCarryPack, @Platform |
| 11-15 s | Hero: the pack on a platform bench, train doors behind; empty top third for end-card text | Slow dolly-in | Beat resolves, doors chime | @DailyCarryPack, @Platform |

Audio: soft instrumental with a light beat and the sounds of the actions. No dialogue.

## Candidate references (awaiting pick)
- @DailyCarryPack, Seedream 5.5, 1:1, 2K. Options 1-4, job ids: 71874088-d460-4126-b509-189996a38ef2,
  f629ea3c-d474-46b2-8485-c85acad42cf0, c97e324d-b0cc-43cf-91ad-4524a00a2d42,
  d3d5b46a-87a1-4559-953b-1014ccb0d000
- @Platform, Soul Cinema, 9:16, 2K. Options 1-4, job ids: 2b6aa078-8c1f-4391-99d6-29f5064a0ac7,
  6e8c914b-38d1-4c88-9cf2-e41462e2cc43, 8256ccbb-f7eb-4252-ba4a-95547750c1ac,
  8a5db1a7-83be-450d-aece-952053b34dc3

## Prompts used
- @DailyCarryPack: `Reference sheet of a minimalist commuter backpack in deep navy blue (#14213D)
  water-resistant matte nylon with black zips, a padded laptop compartment, a slim front zip pocket,
  a side bottle pocket and padded shoulder straps. Show the same backpack from a front three-quarter
  angle and a rear three-quarter angle, side by side, on a plain light gray background with soft
  even studio light. Original design with no logos, no badges, no labels and no text anywhere. Clean
  edges, realistic fabric texture and stitching.`
- @Platform: `A modern commuter rail platform at blue hour just before sunrise, shown from a
  three-quarter angle so the platform edge, a wooden bench, the canopy and the track receding into
  the distance are all visible. Cool blue sky, warm sodium lamps glowing along the canopy, wet
  concrete with soft reflections after light rain, a few empty benches, no people. Calm, clean,
  cinematic commercial look with real depth. Keep the bench and the platform edge clear and
  unobstructed. No signs with readable text, no logos.`

## What failed (don't repeat)
- Generated files can't be downloaded from the cloud session (the image host is blocked by its
  network rules), so picks are made by eye in Higgsfield, not checked here.

## Spend log
| Date | What | Credits |
|---|---|---|
| 2026-12-24 | 4 product sheets, Seedream 5.5 2K | 6 |
| 2026-12-24 | 4 platform options, Soul Cinema 2K | 0.48 |
| (quoted) | 2 draft takes, Seedance 2.5, 15 s, 480p, 9:16 | 90 |
