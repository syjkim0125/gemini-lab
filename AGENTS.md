# Gemini Lab — Agent Guardrails & Router

Keep context lean. Do **NOT** preload `docs/` files unless the task explicitly requires deep theory or mathematical specs.

## 1. Non-Negotiable Guardrails (High-Leverage Only)
### Game Design & Core Loop
- **Show, Don't Tell:** Never verbalize visual tells in dialogue (e.g., *"You averted your eyes!"*). Visual micro-tells must remain unspoken cues discovered by the player.
- **No Locked Clues in RNG:** Never hide required deduction evidence behind random card draws. Keep core evidence accessible; use tools/cards to manipulate tension, lighting, or bluffing.
- **Avoid Dominant Strategies:** Vary lie tells and reverse-bluffs per character so hover-scanning never becomes a mechanical shortcut.
- **Tactile Game Feel:** Prioritize direct spatial manipulation (dragging lights, rotating artifacts, pushing chips) over static text-button clicks.

### Pixel Art & 2D Rigging
- **Never slice one illustration into a rig.** Hidden areas were never drawn. New characters go through the `rig-character` skill: redraw standing, redraw as parts, then assemble.
- **Anatomical Arm Floor:** Enforce minimum total arm length ($L_{\text{arm}} \ge 0.36H$ for 4.3H proportions; $\ge 0.41H$ for 3.5H SD) so hands reach mid-thigh and can clasp front props.
- **3-Track Pixel Integrity:**
  1. *Eyes/Face:* Integer pixel translation + binary sclera mask clipping only (never rotate low-res eye bitmaps).
  2. *Body/Limbs:* Composite parts without internal black borders, then apply a real-time hue-shifted Selective Outline (`Sel-Out`, ~$0.36\times$ brightness) on the outer silhouette.
  3. *Occluded Props:* Never rectangular-slice arms folded across chests/pillows; use soft-mesh deform or amodal body completion.

## 2. Progressive Disclosure Router (Read On-Demand Only)
Open these files **only** when working on the corresponding subsystem:
- Core loop redesign or playtest debugging → `docs/01_GAME_DESIGN_BIBLE.md`
- Empirical citations, uncertainty matrix, or pacing FSM → `docs/research/01_game_design_deep_research_raw.md`
- Why the art-to-rig workflow is built this way → `docs/03_ART_TO_RIG_WORKFLOW.md` (how to run it: the `rig-character` skill)
- Walk/run/mood numbers, pose and visual-emphasis evidence → `docs/04_MOTION_AND_ART_RESEARCH.md`
- Changing how any body part moves (hands, feet, head, blink, breath, hair, tail, cloth), gait curves, or motion checks → `docs/05_BODY_PART_GUIDE.md`
- Proportion canons, Oklab quantization, or Sel-Out → `docs/02_PIXEL_ART_RIGGING_PIPELINE.md`
- BBW/Green Coordinates math, LBS volume preservation, or amodal specs → `docs/research/02_pixel_rigging_deep_research_raw.md`

## 3. Web App Constraints
- Standalone prototypes in `studio/` and `prototypes/` must run zero-build in browsers (`imageSmoothingEnabled = false`, integer pixel scaling, no `alert()`/`confirm()`).
