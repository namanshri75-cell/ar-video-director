# Technical Deep Dive — Tracking, VFX, Audio & Deterministic Rendering

## 1. Why Inner-Edge Shoulder Tracking Fails (and How Outer-Ridge Tracking Fixes It)
When a speaker wears a dark jacket or collared shirt against a lighter room wall:
- Scanning horizontally right/left from face center `cx` stops on the **raised neck collar flap** (`y ≈ 1220–1310px` on a `1080×1920` portrait frame), causing the mascot to float by the ear or wall.
- Simple global threshold contours dip artificially where specular fabric glare reflects indoor lighting.

**Fix in `scripts/track_shoulder_anchors.py`:**
1. Walk **bottom-up** from trunk base (`y_bot`) using a `run_bright=16` vertical box filter so single highlights never trigger false shoulder bottoms.
2. Push horizontally outward past `cx ± collar_clear_px` (`~315px` on `1080px` portrait) and lock onto the first flat plateau (`dy/dx < 0.70`), plus an explicit `boot_offset ≈ +10px` so character feet rest on leather/fabric creases.
3. Smooth with a **bidirectional zero-phase triangular filter** (`pad(..., mode='edge')`) so characters track head leans smoothly with zero temporal delay.

## 2. Screen-Pixel to Three.js World Mapping
With a perspective camera at `z = CAM_Z` and vertical field-of-view `FOV` (degrees) on an aspect-locked canvas (`1080×1920`):
```js
const H_WORLD = 2 * CAM_Z * Math.tan((FOV * Math.PI / 180) * 0.5);
const W_WORLD = H_WORLD * (width / height);
const screenToWorld = (px, py) => [
  ((px / width) - 0.5) * W_WORLD,
  (0.5 - (py / height)) * H_WORLD
];
```
Every tracked `[lx, ly, rx, ry]` pixel coordinate maps accurately into 3D space without manual calibration guesses.

## 3. Expressive Hindi & Multilingual TTS Notes
- **ElevenLabs `Eleven v4` / `Eleven v3`:** Set **Stability = ~0.35** ("Creative") and **Similarity = ~0.75**. Expressive Hindi punctuation (`!`, `?!`, comma pauses) delivers lively tonal inflection without needing square-bracket tags. Avoid adding unsupported `[tag]` literals unless selected directly from the model's tag picker so tags are never read aloud.
- **Kokoro-82M Offline Blending:** Combine voice style vectors before calling `k.create(...)`:
  - Playful devil male: `0.58 * hm_omega + 0.42 * am_puck` (+2.2 to +2.8 semitones)
  - Calm/confident guardian: `0.56 * hf_beta + 0.24 * hf_alpha + 0.20 * af_bella` (+0.6 to +1.0 semitones)
- **Tightening vs Speeding Up:** Always trim overlong silence islands (>140ms) down to crisp `130–175ms` beats before applying `atempo` so natural pitch and timbre remain intact.
- **Stereo Separation:** Pan left mascot `-0.32`, right mascot `+0.32`, showcase `0.00`, and locked unison clauses `-0.38` vs `+0.38`.

## 4. Safe Zones & Visual Hygiene on 9:16 Reels
- Keep dialogue speakers unobstructed across `[y: 350..1350px]`.
- Render speaker-badged captions in lower-third (`y ≈ 1585px` over jacket bottom scrim; `y ≈ 1475px` beneath product showcase cards) so viewers can read effortlessly without hiding the face or UI previews.
- Always scrub or snapshot every key state (hook, bomb drop, smoke swirl, both solo turns, promo 1, promo 2, unison smoke, shocked reaction, logo outro) and verify rendered MP4 loudness (`mean_volume` between `-19` and `-14 dBFS`, peak `< -0.5 dB`).
