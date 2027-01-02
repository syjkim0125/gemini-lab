---
name: rig-character
description: Turn one piece of character concept art in any pose (seated, arms crossed, full scene, turnaround sheet) into a moving 2D rig with idle, walk and run in Pixel Rig Studio. Analyses the body plan, has Gemini redraw the character standing and as separate parts, places the skeleton, assembles and checks the rig. Use for "/rig-character <image>", "이 원화 리깅해줘", "걷기/뛰기 모션 만들어줘", or when a rig in the studio tears, floats or misses parts.
---

# rig-character: concept art → moving rig

One drawing cannot be cut into a rig: whatever an arm, a skirt or a seated pose covers was never drawn. So the character is
drawn twice more, once standing and once in pieces, and the tool puts the pieces back exactly where they belong.

```
art ─ 1 analyse ─ 2 redraw standing (base) ─ 3 redraw as parts ─ 4 joints ─ 5 build + check ─ 6 studio
        you          Gemini, 1 image           Gemini, 1 image     you         tool               you + user
```

`PY` = a Python with numpy, scipy and pillow (the pixelbanana skill's own Python has them, if it is installed).
`TOOL` = `studio/tools/rig_character.py`. One folder per character: `studio/characters/<name>/`. The art, the drawings and the built
rigs stay on this computer (`.gitignore`): the repository is public. Commit them only when the user says so.

## 1. Analyse the art

Look at the image and write `character.json`. Decide, in this order:

1. **Body plan**: `biped`, `quadruped` or `floating` (no legs: ghost, slime, fish). It decides the gait, not the species: a
   dragon girl on two legs is a biped with a tail and wings.
2. **What the pose hides**: seated legs, arms across the chest, hair over a shoulder. This is what the redraw must invent; list it in `analysis`.
3. **What moves on its own**: tail, ears, long hair, ribbons → a `chain`; wings → a `wing`; a loose skirt or coat hem → `mode: "skirt"`.
   Horns, hats, badges and glasses do not move: they stay in the part they sit on.
4. **What is held**: a prop that is always hugged (a pillow) is drawn together with the arms as one part on `chest`, with
   `"arms": []`. A prop that is only carried in the picture (a lantern) goes in `leave_out`.
5. **Where the eye goes**: face first, then hands and what they hold, then the chest. Those parts must match the art most closely;
   accept small differences in legs and back hair before a changed face.
6. **Mood** (optional) `"mood": "happy" | "sad" | "angry"`: the gait and posture that fit the personality. Sleepy or tired → `sad`. Default `calm`.
   A hat that sits badly in the studio (옷장) is fixed with `"hat": {"size": 1, "x": 0, "y": 0, "tilt": 0}` or by exporting `joints.json` with the hat on.
7. **Key color** `bg`: green `#00FF00`, or magenta `#FF00FF` when the character is green or teal. Never a color the character wears.

```json
{
  "name": "dragon_keeper", "title": "꼬마 용 수호자", "plan": "biped", "source": "source.png", "base": "base.png", "bg": "#00FF00",
  "analysis": {"원화 자세": "쪼그려 앉아 턱을 굄", "가려진 부분": "다리 위쪽, 배, 왼팔 안쪽", "따로 움직이는 부위": "꼬리, 날개, 양갈래 머리"},
  "draw": {"subject": "...", "features": ["The dragon tail curves out to the left ..."], "leave_out": "the lantern"},
  "sheets": {"parts": {"image": "parts.png", "bg": "#00FF00"}},
  "joints": {}, "chains": [], "wings": [],
  "parts": [ {"id": "tail", "bones": ["tail_0", "tail_1", "tail_2"], "draw": "the whole tail with its bow", "from": {}}, ... ]
}
```

`parts` runs **back to front**. Usual order: wing_far, hair_back, tail, arm_far, leg_far, leg_near, (skirt), torso, head, eyes_closed, arm_near.
`draw` is the piece as Gemini should draw it. Keep it to 12 pieces: more makes each too small. Rules that keep rigs from tearing:
- a leg is one piece from the hip to the shoe **including its own trouser or shorts leg**; an arm is one piece from the shoulder to the fingers;
- the torso includes the neck, and the skirt or coat unless it needs its own part;
- `eyes_closed` is a second copy of the head with the eyes shut, listed after `head`: `"bones": ["head"], "show": "eyes", "box": [x0, y0, x1, y1]`.
  `box` surrounds both eyes on the base (fill it in at step 4). Only that area is swapped when the character blinks.
- a part bends along **one** chain. Twin tails or two ribbons are two parts with a chain each, also when Gemini draws them as one
  piece: give both the same `from` and take the other half away with `minus`;
- a doll or pillow hugged with both arms leaves the character without arm bones, so it cannot swap tops with others in the studio.
- leave every `from` empty until the parts sheet exists.

## 2–3. Redraw

`PY TOOL prompts <folder>` writes both requests. Draw them with Gemini as in the `pixelbanana` skill, step 2 (its rules on
accounts, sign-in, limits and consent dialogs apply; use the Google account the user chose for this project).

- **base**: attach the source art. Accept it only if it is one figure, facing right, the same character, arms clear of the body,
  a gap between the legs, nothing cut off. Save it as `base.png`.
- **parts**: attach **base.png** (not the source). Accept it only if every piece is there once, complete, and no piece carries a
  neighbour (hair on the torso, a hand on the skirt). Save it as `parts.png`, run `PY TOOL parts <folder>`, open
  `parts_numbered.png` and put each number in the matching part's `from`: `{"n": 9}`. Look at every piece: Gemini changes the
  order, and the wrong picture on a part is the most common mistake. One part drawn as two pieces (twin tails): `{"n": [3, 4]}`.
  Left and right are as in the picture, so the `near` leg and arm are the left ones. Expect them **swapped** against the order you
  asked for (it happened on 5 of 6 sheets): the near arm leans from top right to bottom left, the far arm the other way.
- Refused or wrong twice: change the wording that failed. A missing piece can be cut from the base instead (`cut`, below).

## 4. Joints

`PY TOOL grid base.png grid.png`, open it, and read off pixel positions. The anatomical joint is **inside** the clothes, not at their edge.

`hips chest neck head` (head = top of the skull), and for each side `near` (closer to the viewer: the left one in the picture)
and `far`: `shoulder_ elbow_ wrist_ hip_ knee_ ankle_ heel_ toe_`. `heel` and `toe` lie on the sole: they are what stays on the ground.

- chain: `{"id": "tail", "kind": "tail|hair|ear|ribbon|cloth", "parent": "hips", "points": [[root], ..., [tip]]}` → bones `tail_0…`
- wing: `{"id": "wing_near", "points": [[root], [tip]], "side": 1}`; use `side: -1` when it should turn the other way
- arms that keep holding something but are parts of their own: `"arms": [{"id": "near", "hold": true}, "far"]`
- `quadruped`: no arms; four legs named `bn fn bf ff` (back/front, near/far), so the joints are `hip_bn knee_bn ankle_bn heel_bn toe_bn`
  and so on, and the parts use `thigh_bn shin_bn foot_bn`. `hips` is above the hind legs, `chest` above the front legs. Gaits are built in.
- `floating`: only `hips chest neck head`, plus chains and wings.

## 5. Build and check

`PY TOOL build <folder>` (about 20 s) looks for each piece near its own bones by color, bends it a little so that its lines fall on
the base's, keeps the base's own pixels where a part is visible (all of the visible face and shoes), and
writes `studio/assets/rigs/<name>.js`. Under 4% `changed` in `restack` is a good fit. **Open `review.png` every time** and fix what it shows:

| Sign | Cause | Fix |
|---|---|---|
| `drawings [..] belong to no part` | an extra or split piece, numbers shifted | check `parts_numbered.png`, fix `from` |
| `bone .. lies .. outside part ..` | two numbers swapped, or a joint misread | fix `from`, or the joint |
| `weak match`, or a piece in the wrong place | look-alike areas, or Gemini drew it differently | `"at": [x, y]` (its center on the base) with `"reach"` in pixels, or `"place": [scale, angle, x, y]` |
| one piece too big or small | Gemini changed its size | `"spread": 0.3` (search ±30% around the sheet's scale) |
| a piece drawn at another angle | Gemini turned it | `"turn": [-20, -10, 0, 10, 20]` (degrees to try; arms already try ±12) |
| a hand, sleeve or wing left behind on the part below it when the limb moves | the limb was placed a little off, so the part below took its pixels | fix the limb's `place` or `turn`; else `"own": "sheet"` on the part that shows it |
| too much on a piece: a neck under the chin, a second skirt under a coat, hips below a sweater | Gemini painted what lies under it | `"minus": [[[x, y], ...]]` in base pixels |
| a line, badge or key drawn twice | base and sheet disagree there | `"own": "base"`, or `minus` on the piece that covers it |
| a dark coat lining or shorts hem that sticks to the legs | no part owns those pixels | add a part with `cut` + `fill` on `hips`, `mode: "skirt"` |
| `sheet scale .. at the end of the searched range` | very small or large pieces | `"sheet_scale"` at the top level: base pixels per sheet pixel |
| `the background is #...` | no flat key color | redraw the image |
| `covered by no part` | a piece is missing or cut short | redraw the parts, or add `"cut": [[[x, y], ...]]` from the base |
| a rim of the neighbour's color on a part | the piece carries it | redraw, or `"own": "sheet"` to ignore the base's pixels |
| pale clothes eaten away | art used directly on a pale background | `"bg_tol": 13, "bg_islands": false` |

A part cut from the base: `cut` = polygons of what is visible, `fill` = polygons continuing under its neighbours, `minus` = polygons taken out.
`bone hips lies outside part ..` is normal for such a cut piece, and `bone chest ..` for a hugged doll.

### Fists for running

Open hands look like flailing at a run. Once the rig is built, have the hands drawn a second time:

1. `PY TOOL hands <scratch>/hands.png <folder> [<folder> ...]` lays the lower arms of all these characters on one sheet and writes the request
   next to it (`hands.prompt.txt`). One image serves five characters; do them together, image limits are small.
2. Attach `hands.png` in Gemini as in step 2. Accept it only if every cuff is where it was and every hand is a fist. Top row: back of the hand.
   Bottom row: curled fingers and palm. **In both rows the thumb is on the right**, or the palm looks at the floor once the arm is raised. One wrong
   hand: ask for that hand again in the same chat. The bottom strip stays empty: that is where Gemini puts its mark.
3. `PY TOOL fists <scratch>/hands.json <drawn.png>` writes `fist_near.png` and `fist_far.png` into each folder; build each folder again.
   `cuff_error` in the report above 0.09 means the sleeve was redrawn too: look at `review.png`, ask again if it shows.

Skip it for characters that hug or hold something. Without the files the open hand is used.

### Shoes that point the way the character walks

A standing figure is drawn with its toes apart: the near shoe looks at the viewer, which is wrong as soon as the character moves sideways.

1. `PY TOOL shoes <scratch>/shoes.png <folder> [<folder> ...]` lays all feet on one sheet, four per row. One image serves six characters.
2. Attach it in Gemini as in step 2. Accept it only if every shoe points right with its whole sole visible and the legs are where they were.
3. `PY TOOL fists <scratch>/shoes.json <drawn.png>` writes `shoe_near.png` and `shoe_far.png`; build again. Heel and toe of the new sole are found by
   the build. `leg_error` above 0.09 means the leg was redrawn too.

The drawn shoes stay in the standing motions; the turned ones show in 걷기 and 뛰기.

### Blemishes

Options of a part in `character.json`, in base pixels: `"mark": [x, y]` takes Gemini's pale star off at that center, `"pale": [x0, y0, x1, y1]` does it on
skin (the box must have clean skin above it), `"trim": [[[x, y], ...]]` cuts off leftovers of a neighbour.

### Faces: gaze, expressions, a talking mouth

One more image per character. Without it the character still blinks, but the eyes cannot look around and the mouth stays as drawn.

1. `PY TOOL faces <scratch>/<name>_faces.png <folder>` writes a sheet with the same close-up four times, and the request next to it (`.prompt.txt`).
   What is special about a mouth (a fang, a sulky lip) goes into `character.json` first: `"expressions": {"talk": "...", "joy": "...", "cold": "..."}`.
2. Attach it in Gemini as in step 2. Accept it only if the four heads are where they were and differ in eyes, brows and mouth alone: top left empty eye
   whites, no brows, no mouth; top right an open mouth; bottom left laughing with shut eyes; bottom right a displeased mouth.
3. `PY TOOL face <folder> <drawn.png>` saves it as `faces.png`; build the folder again. The build stops when the sheet belongs to another character.
   In the report, `off` above 1 means a face was drawn off its place.
4. In the studio look at every 표정, at 말하기 and at 마우스 보기 with the eyes at all four sides: no second mouth or brow under the moved one, no skin in the eyes.

Download one image per tab and check which character it is: several downloads from one page may be blocked by Chrome without a message.

## 6. In the studio

Open `studio/pixel_rig_studio_v6.html`, pick the character, and look at every motion with 뼈대 on:
- 기본 자세 equals the base; no gap opens at shoulders, hips or neck in 뛰기; the near arm passes in front of the body, the far arm behind;
- 대기, for at least 20 seconds: the feet do not move, the weight shifts, the eyes lead the head, blinks do not pull the fringe down;
- 뛰기: the hands are fists and the shoes bend at the ball; wrists and shoe bends are found from the drawing, there is no joint to place;
- 걷기 and 뛰기, paused and **zoomed in** on each hand and foot at ten points of the cycle, beside a 3D figure doing the same (docs/05): thumb up, palm to
  the body, far elbow close to the body, both shoes pointing forward, no fold in the shoe, no crumbs floating beside the clothes;
- the tail and hair bend, they do not swing like a board; the face close-up has no seam.
- pixel mode: at 96px the face of a tall character (head under a fifth of the height) turns to mush; use 128px or more.

A joint in the wrong place can be dragged with 관절 편집; 관절 위치 JSON saves the moved ones as `joints.json`. Put it in the character folder and build again.
Show the user the motions and `review.png`. Report restack numbers and any part that was hand-placed.

How each body part should move, and what to measure after changing the engine: `docs/05_BODY_PART_GUIDE.md`.

Limits: one view (three-quarter, mirrored for left), so there is no turning around; motion is procedural, so acting beyond the six motions needs new code in `studio/rig/engine.js`.
