# Visual & Audio Design System

Locked: 2026-12-09  
Channel focus: **The Economics of Owning a Business** (English voiceover, 16:9 long-form documentary case studies)

## Creative Direction & Personality
- **References:** MagnatesMedia / James Jani (moody dark documentary atmosphere) + How Money Works / Wendover Productions (clean analytical breakdowns).
- **Personality:** **Moody, Analytical, Authoritative** — *Why:* serious dark finance cinema keeps focus on real unit economics and earns trust without hype.

## Colour Palette
| Role | Name | Hex | Contrast on BG | Usage & Why |
|---|---|---|---|---|
| Background (`background`) | Deep Obsidian | `#0E1014` | — | Primary canvas with subtle depth; dark cinema tone avoids harsh pure-black monotony and fatiguing light backgrounds. |
| Text (`text`) | Pure White | `#FFFFFF` | `19.04:1` | All primary headlines and body text; maximum legibility over moody obsidian frames. |
| Main Accent (`accent`) | Profit Emerald | `#22C55E` | `8.36:1` | Highlight numbers, profits, positive callouts, active caption word; unmistakable finance/growth signal. |
| Loss Accent (`accent_2`) | Loss Red | `#E5484D` | `4.70:1` | **Strictly reserved for losses, negative cashflow, red numbers, mistakes, and warnings**; keeping red exclusive preserves instant visual contrast against emerald profits. |

## Typography & Text Style
- **Titles (`font_title`):** `Montserrat` (Black `900`) — wide geometric authority for chapter titles and big financial hooks.
- **Body & UI (`font_body`):** `Inter` (Bold `700` / Regular `400`) — razor-sharp legibility on charts, cards, and mobile screens.
- **Numbers & Data (`font_mono`):** `JetBrains Mono` (Medium `500` / Bold `700`) — tabular alignment so currency figures, percentages, and timelines never jitter when animating.
- **Big Text Style:** **Flat Solid + Clean Shadow** (`#FFFFFF` or `#22C55E` solid fill with subtle dark drop shadow) — crisp documentary feel with zero neon glow or hollow strokes.
- **Text Rule:** Always use the creator's exact script words on screen; never paraphrase.

## Captions (`caption_size`: 56, `caption_position`: bottom)
- **Format:** On — **1 single line, maximum 5–6 words per caption**, active word highlighted in **Profit Emerald (`#22C55E`)** on `Inter Bold` white text (`#FFFFFF`) with subtle dark shadow/scrim.
- **Placement (Important):** Position at **low bottom, just above the YouTube player bar zone** (~90–120 px / ~9–11% from bottom edge on `1920x1080`), **NOT** in the lower-middle third of the frame. (*Note for scripts:* override `tools/captions.py`'s higher default `0.3` `MarginV` when generating `.ass` captions so lines sit cleanly right above the scrubber bar.)
- *Why:* keeps the center visual area clear for charts and b-roll while staying effortlessly readable above YouTube controls.

## Thumbnails
- **Manual Workflow:** Creator designs thumbnails manually — skip automated thumbnail generation unless explicitly requested. Visual tone still pairs with Deep Obsidian + White + Profit Emerald (`#22C55E`) / Loss Red (`#E5484D`).

## Sound & Music (`music`: true, `sfx`: click, whoosh, pop, ding, typing)
- **Music:** Subtle analytical/cinematic documentary underscore enabled — dynamically balanced (dips cleanly under voiceover narration, swells subtly in silent transitions; voice stays cleanly dominant around `-14 LUFS`).
- **SFX (`sfx/`):** 5 royalty-free Pixabay Content License effects verified in `sfx/`: `click.mp3`, `whoosh.mp3`, `pop.mp3`, `ding.mp3`, `typing.mp3`.
- **SFX Discipline:** Only trigger where a visual change clearly needs audio reinforcement; one sound at a time, minimum `0.35s` gap between cues.

## Editing Pace & Formats (`max_hold`: 4.5)
- **Pace:** Balanced Documentary — introduce a fresh visual change every **~2.5–3.5 seconds** (cut, chart reveal, highlight, camera push), never holding any single static state longer than **`4.5` seconds** (`max_hold`).
- *Why:* fast enough to hold viewer retention while giving viewers enough time to absorb real cost and margin numbers.
- **Formats:** **16:9 Long-Form Business Economics Case Studies** (all long-form videos share one unified signature look; 9:16 Shorts skipped for now).

## 2D Illustrated Scenes & Storyboard Rules (Hybrid V2, Locked 2026-12-09)
- **Visual Hybrid Rule:** Combine **Money Mechanics V2** storytelling discipline (16:9 clean polished 2D editorial illustration with clean black outlines) with our **Dark MagnatesMedia palette** (`#0E1014` moody dark backgrounds/lighting, deep slate/charcoal tones, **Profit Emerald `#22C55E`** for growth/opportunity/profit, **Loss Red `#E5484D`** strictly for losses/risk/warnings — overriding V2's bright pastel backgrounds).
- **Viewer-as-Owner Perspective:** Visuals follow the narrator's exact ownership journey (evaluating deal -> committing capital -> operations -> revenue -> costs -> risks -> net outcome), using a deliberate mix of avatar scenes, first-person POV hands, over-the-shoulder views, operational cutaways, and cash-flow diagrams.
- **Locked Recurring Viewer Avatar:** Whenever the owner-avatar appears (never in real-world historical case studies as a participant), keep this exact design unchanged: *"45-year-old slightly chubby, well-established businessman and experienced entrepreneur, light skin, messy brown hair, minimal facial features, wearing a dark navy blazer over a light-coloured shirt, dark charcoal trousers, and polished brown leather shoes."*
- **Script-Locked Text Overlays:** Keep generated 2D illustrations clean of baked-in garbled numbers/text (leave negative space/blank documents/screens); add all exact script terms and exact financial figures as editable HyperFrames overlays.
- **Minimal Text + 2D Animation Priority (Locked 2026-12-11):** Keep on-screen HUD text strictly minimal — NEVER display wordy explanatory subtext paragraphs, stacked bullet cards, or permanent chapter/status headers (`"01 · CHAPTER"`, `"HYPOTHETICAL"`). Prioritize full widescreen 2D character/environment animation (`svg_scenes` multi-layer motion), showing ONLY concise hero figures (`$47.64/HR`), 1–2 word tags, or clean proportional comparison bars briefly when numbers/proof need emphasis, keeping the rest of the frame purely 2D visual storytelling + bottom 1-line emerald captions.
- **Factual Boundaries:** Explicitly separate `HYPOTHETICAL MODEL`, `DOCUMENTED CASE`, and `GENERAL INDUSTRY EXPLANATION`; zero invented statistics or fake logos.

## Never List
1. **No flashy effects or cheap looks:** Never use 3D spins, harsh glitches, shaky camera, flashing strobes, neon outlines/glow, or light/pastel backgrounds.
2. **No screen clutter or overlap:** Max 1 animated element entering at a time; never overlap text or UI cards; never slap text onto clean full-bleed b-roll.
3. **No fake numbers or clickbait:** Never display guessed, rounded-up, or invented statistics — every on-screen figure must match real verified script data.
4. **No cheesy stock clichés:** Never use generic suit-and-tie handshakes, flying dollar bills, or cheap cartoon clip-art.
5. **No noisy or crowded audio:** Never stack two SFX together (`>= 0.35s` gap) and never let background music compete with the voiceover.
