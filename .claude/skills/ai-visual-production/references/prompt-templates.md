# Prompt templates

Fill the `<…>` parts. These are the prompts from the tutorial, generalised. Keep the
"change / keep" structure; it is what stops the model drifting.

## Casting (text-to-image, cheap photoreal model)

```
Make a realistic casting photo of <age, gender, hair, distinguishing features>, wearing <outfit>,
<standing/sitting> at <setting that matches the project>. Natural skin texture, clear daylight.
```
Batch 10, 3:4, 2K.

## Face swap / put a real person into a scene (editing model)

Image 1 = scene, image 2 = clear photo of the face.
```
Replace the <person>'s face in image 1 with the face from image 2. Keep everything else the same.
```

## Character sheet (editing model, from the chosen portrait)

```
Make a character sheet of the person in image 1 with exactly three panels on a plain gray
background: (1) a face close-up, (2) a full-body front view, (3) a full-body back view.
Keep their face, hair, skin texture and <outfit> exactly as in image 1. Change only the pose and
background. Same person, same lighting, in every panel.
```

## Outfit variant (editing model, from the existing sheet)

```
Keep this person's face, hair and the same three-panel layout from image 1. Change only the outfit
to <new outfit, colours, footwear, jewellery>.
```

## Location (cinematic model)

```
<Building/place, key features that must be visible> in <season/time of day>. Shown from a
three-quarter angle so the front and one side are visible. <Lighting>. Keep <entrance, key
features> clear and unobstructed.
```
Batch 10. Pick on colour and depth.

## Prop reference sheet (editing or image model)

```
Reference sheet of <object, colour, materials>. Show the same <object> from front three-quarter and
rear three-quarter angles on a plain background. Original design with no badges, logos or number
plates.
```
1:1, batch 4. Check shape and details match in both views.

## Blank product (when the client has no photo)

```
Generate a <product> for <audience/category>. Keep it completely blank: no label, no logo, no text.
Plain light gray background.
```

## Logo onto a product (editing model)

Image 1 = product, image 2 = logo.
```
Add the logo from image 2 to the front of the <product> in image 1 as <finish, e.g. a flat frosted
etching / printed label / embossed mark>, <colour/tone relative to the surface>. Keep the logo
shape exactly as in image 2. Keep the <product> and the same background as in image 1.
```

## Text onto a product (text-rendering model)

```
Add "<TEXT>" <position, e.g. near the bottom of the front panel below the logo>. Match the logo's
<finish>. Keep everything else in the photo unchanged.
```

## Campaign photo combining person + product (editing model)

Image 1 = person, image 2 = finished product.
```
Make a <style> campaign photo with the <person> from image 1 holding the <product> from image 2
close to the camera. <Outfit>, <background>, <light quality and shadows>. Keep their face and the
<product> design, including the logo and text, unchanged.
```
3:4, 2K, batch 4.

## Shot list for video (write this before generating)

Ask the LLM (or write it yourself):
```
Write a <length>-second <aspect> <ad/scene> for <product/story> as a timed shot list. For each
shot give: timecode, action, camera movement, lighting, sound, and which elements appear
(@Tags). Story: <who does what, in order>. Style: <e.g. cinematic shots mixed with short
VHS-style camcorder cutaways>. Audio: <instrumental music, sounds of the actions, no dialogue>.
End on <closing shot, e.g. product close-up>.
```
Then paste it into the video model with the element tags, duration and aspect set; draft at 480p,
2–4 takes.
