---
name: ai-visual-production
description: Reference-first workflow for producing AI images and AI video that stay consistent in a set context or style for a project, brand or client (ads, product shots, campaign photos, character-led videos, social reels, faceless marketing videos, storyboards, thumbnails with people or products). Use this skill whenever a task asks you to generate, plan, prompt or review images or videos that must match a look, brand, character, product or location, even if the user only says "make an ad", "make a video for the store", "product photo", "keep the same character", "on-brand visuals" or names a tool such as Higgsfield, Seedance, Soul, Seedream, GPT Image, Nano Banana, Kling, Veo, Runway or Krea. Covers model choice per job, reference sheets, reusable @tag elements, Claude-written shot lists, cheap draft renders and quality checks against AI slop.
---

# AI visual production: reference first, video last

Adapted from Higgsfield AI's "Master Higgsfield AI in 30 Minutes" tutorial (Dec 2026). The core
idea: **the quality and consistency of a video comes from the images you feed it.** Text-to-video
alone drifts: faces, products and wardrobe change between shots. So you lock every recurring
character, location and prop as a reference image first, then generate video from those
references, testing at low resolution and finishing only the takes you keep.

## 0. Before generating anything

1. **Find or create the project's style bible.** Look for `creative/<project>/style-bible.md`
   (and, in this repo, the brand file `brands/<slug>.yaml` for colours, voice, audience and banned
   claims). If there is none, copy `assets/style-bible-template.md` to that path and fill in what
   you know. The bible is what makes the next task look like this one: record every chosen
   reference, model, element tag and winning prompt in it as you go.
2. **Know the tools you actually have.** List the available image/video generation tools and
   models (for Higgsfield: `models_explore`, and follow the server's own instructions, such as
   `get_preset_instructions` for character sheets). Model names below are as of Dec 2026; if one
   is missing, use the closest model that fills the same *role* in the routing table.
3. **Credits are the user's money.** Get the price first (e.g. `estimate_image_cost`,
   `estimate_video_cost`, `balance`). Say the cost of a batch before running it and ask before
   anything large (video, upscales, batches over ~10 images). Small image tests can just run.

## 1. Pick the model by the job, not by habit

| Job | Default model | Role to look for if it's missing | Why |
|---|---|---|---|
| Create realistic people (casting) | **Soul 2** | cheap photoreal text-to-image | Natural skin texture, most variety, very cheap at 2K |
| Locations / sets | **Soul Cinema** | cinematic text-to-image | Better light, depth and framing; feels filmable |
| Edit an image: face swap, outfit change, logo on product, combine images, character sheets | **Seedream 5.5** | instruction-following image editor | Keeps head angle, lighting and identity; blends naturally |
| Readable text on a product or graphic | **GPT Image 2.6** | strongest text rendering | Centred, clean lettering |
| Video from references | **Seedance 2.5** | image/reference-to-video with multi-reference support | Holds consistency across shots |

Known weaknesses to steer around: Seedream makes skin too smooth when *creating* people from
scratch; GPT Image leaves noisy, artificial textures on skin; Nano Banana Pro gave soft,
stock-photo faces and pasted-on face swaps; Soul 2 cannot take a reference image and a text prompt
together, so all edits go to an editing model.

Chain models within one asset when that's best: the tutorial added the logo with Seedream, then
the product name with GPT Image, because each was better at its own change.

## 2. Image settings

- **Aspect ratio** to match the use: 3:4 portraits, 1:1 product or reference sheets, 9:16 vertical
  social, 16:9 landscape, 21:9 cinematic.
- **2K resolution** for references, so faces and textures can be inspected.
- **Batch 4–10** for anything you will choose from. Treat it like casting: compare, pick, discard.

## 3. Build the references (the step that makes or breaks consistency)

Do these in order and save each result into the style bible.

1. **Cast characters.** Short realistic prompt ("realistic casting photo of …, natural skin
   texture, clear daylight"), put the setting in the background to judge fit, 10 options, pick one.
2. **Character sheet, exactly 3 panels**: face close-up, full-body front, full-body back, on a plain
   gray background, made with the editing model from the chosen portrait. Three panels show who
   they are, what they wear, and the outfit from behind. Do **not** pack 20+ tiny views into one
   sheet: faces get unreadable and contradictory views produce the warping you're trying to avoid.
   Skip the sheet if the project only needs one simple shot from one angle.
3. **Outfit or state variants**: edit the *existing* sheet (keep face, hair, 3-panel layout; change
   only the outfit). Never re-cast for a costume change.
4. **Location**: cinematic model, 10 options, framed from a **three-quarter angle** so the video
   model sees the front and one side and understands the building's depth when the camera moves.
   Choose on colour and depth.
5. **Props and product**: a two-angle reference sheet (front and rear three-quarter, plain
   background, no badges, logos or plates you don't own) for anything seen from several sides; a
   single clean image for simple objects. For a real product, use a clear photo of it instead of
   generating one. Zoom in and check logos and text against the original.
6. **Save every reference as a reusable element** with a short tag (`@FemaleLead`,
   `@FemaleLeadPajamas`, `@Mansion`, `@RedCar`, `@Perfume`), e.g. Higgsfield `elements_create`.
   Use exactly those tag names in later prompts so the references attach automatically and nobody
   re-uploads or mixes up versions.

Write the detailed prompts for steps 2–5 yourself (or with the user's LLM of choice) using the
templates in `references/prompt-templates.md`.

## 4. Prompt rules

- **Number reference images and refer to them by number**: "the man in image 1", "the bottle in
  image 2".
- **Always say what to change and what to keep**: "…Keep everything else the same", "Keep the logo
  shape exactly as in image 2."
- **One change per edit step.** Several small edits beat one big one.
- **Specific beats short for video**: setting, order of actions, wardrobe, style mix (e.g.
  cinematic shots with VHS-style cutaways), music and the sounds of actions.
- Face references must be sharp and clear; a soft input gives a soft or waxy face.

## 5. Video

1. **Turn the idea into a timed shot list** before spending video credits: each shot gets its
   action, camera movement, lighting, sound and the element tags it uses. A 30-second spot was 13
   shots in the tutorial. (Higgsfield's video-prompting skill does this; otherwise write it with the
   shot template in `references/prompt-templates.md`.)
2. **Generate from references, not text alone.** Text-to-video is fine for a quick concept test but
   expect the face, product and props to change between shots.
3. **Draft mode first**: lowest resolution (e.g. 480p), 2–4 takes per scene. This is where most of
   the iteration happens, cheaply.
4. **Edit like a real shoot**: take the best moment from each take (the smile from take 2, the car
   arriving from take 4). One generation doesn't have to run start to finish.
5. **Upscale only the shots that made the cut**, then add music and voiceover.

## 6. Quality gate: check for AI slop before anything ships

Test a still in motion before committing to it; many faults only appear when the subject moves.
Reject or redo when you see:

- skin that is waxy, plastic, over-smooth, or covered in noisy artificial texture;
- a face that looks pasted on: brighter than the neck, flat with no shadows, wrong lighting;
- head too big for the body, wrong angle on hats or accessories;
- a face, outfit, product or logo that changes between shots or when the person turns;
- continuity errors (shoes already on *and* on the floor, props appearing or vanishing);
- logos or text that differ from the original, even slightly.

State which check each kept asset passed when you report back.

## 7. Report and record

When you finish, tell the user what was generated, which model made each asset, what it cost, and
which takes you'd keep and why. Update the style bible with the final references, element tags,
winning prompts and anything that failed, so the next task in the same project starts from there.

The same workflow is a sellable service: from one client product photo you can deliver several
campaign concepts, then campaign images, a finished video and short social cut-downs.
