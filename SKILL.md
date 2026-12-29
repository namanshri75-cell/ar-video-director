---
name: ar-video-director
description: Complete end-to-end production pipeline and AI director skill for creating 3D AR talking-head reels and explainer videos (vertical 9:16 or landscape 16:9) — with connected-contour shoulder tracking, Three.js voxel/mascot overlays, soft translucent smoke summon VFX, expressive multilingual TTS + synced stereo unison, 30fps RMS lip-sync, lower-third captions, 3D product cutaway scenes, SVG brand-stroke outros, and deterministic MP4 rendering.
license: MIT
metadata:
  author: Naman Srivastava
  version: "1.0.0"
  homepage: https://github.com/namanshri75-cell/ar-video-director
---

# AR Video Director — 3D Shoulder-Character & Interactive AR Reel Skill

Use this skill whenever the user wants an **AR talking-head reel**, **3D shoulder angel vs. devil / AI mascot debate video**, **mixed real-camera + 3D product showcase video**, or **character-driven vertical promo (`1080×1920`) / landscape video (`1920×1080`)**.

This `SKILL.md` works both as an **installed agent skill** (using `scripts/` + `templates/` in this repository) **and as a self-contained copy-paste prompt** for Claude, Cursor, Codex, Antigravity, or any coding agent — every algorithm, timing math, Three.js shader/sprite structure, FFmpeg filter chain, and QA gate is specified below without hand-waving.

---

## Core Design Principles (Non-Negotiable)

1. **Shoulder Tracking Must Lock to the Outer Garment Ridge — Never Drift:**
   - Do **not** hardcode static `(x, y)` coordinates or attach overlays inside the inner shirt/jacket collar.
   - Trace the garment/jacket top contour **bottom-up** from the torso base, isolate the horizontal outer shoulder ridge *outside* any raised collar slope (`cx ± offset` past neck/collar), and apply **zero-phase bidirectional smoothing** so mascots ride naturally on every subtle head/shoulder movement with zero frame lag.
   - Visually inspect a bounding-box **verification sheet** (`shoulder_fit_check.jpg`) across every scene before generating final frames.
2. **Soft Swirling Smoke ("Dhuaan") Summon VFX — Never Hard White Spheres:**
   - Preceded by a brief (`-0.22s → 0s`) dropping mini-bomb/orb with lit spark, trigger a radial cloud of **16–20 translucent multi-lobe CanvasTexture sprites** (`depthWrite: false`) arranged around a ring outside the character chest + subtle voxel accent confetti (`back.out(2.1)` pop).
3. **Captions Never Cover Face or Center Action:**
   - Place speaker-badged captions cleanly in the **lower-third** (`y ≈ 1560–1600px` on `1920p` footage, `y ≈ 1460–1500px` below showcase cards), never in the middle over the speaker's mouth/eyes or floating across the promo grid.
4. **Expressive Contrasting Character Voices + Phrase-Locked Stereo Unison:**
   - Keep the presenter's real camera voice denoised and intact during their lines (`human_*.wav`).
   - Cast **two unmistakably distinct character voices** (e.g., cheeky playful energetic Voice A vs. calm authoritative advisor Voice B), pan left (`-0.32`) vs. right (`+0.32`), preserve natural cadence by tightening only dead internal pauses (>140ms → ~140–170ms) rather than warping playback speed, and for **"both together" unison lines**, stretch and RMS-match **clause by clause** (`atempo`) before panning `-0.38` / `+0.38` so both mascots hit every syllable together.
   - Ask whether the user wants background music or dialogue-only SFX; **never** add unrequested music tracks.
5. **Privacy Masking + Custom Brand Outro:**
   - Mask any real customer contacts, phone numbers (`+91 00000 00101`), emails, or tokens on product UI screenshots before compositing.
   - End with the brand's actual SVG/logo mark stroke sweep (`stroke-dasharray` → `stroke-dashoffset: 0`), never a generic star flash.

---

## Step-by-Step Production Workflow

### Phase 0 — Script, Beat Sheet & Speech Segmentation
1. Inspect the raw presenter clip with `ffprobe` and detect spoken segments vs. silent reaction/listening gaps:
   ```bash
   ffmpeg -i raw_camera.mp4 -af "silencedetect=noise=-32dB:d=0.4" -f null - 2>&1
   ```
   Or transcribe (`whisper` / `parakeet`) and extract evenly spaced frames (`ffmpeg -vf fps=2,scale=320:-1,tile=6x6`) so every reaction look and pause window is mapped to the millimeter.
2. Design a tight 6-scene vertical reel structure (`35–60s` total):
   - **SC1 — Hook:** Presenter states pain point/question (`human1.wav`).
   - **SC2 — AR Shoulder Debate:** Bomb + swirling smoke summons Character A (wrong shortcut) and Character B (correct solution) onto left/right shoulders during silent listening clip.
   - **SC3 — Pivot Question:** Presenter reacts/asks how (`human2.wav`), shoulder mascots listen attentively.
   - **SC4 — 3D Product / Workflow Showcase:** Clean light-themed 3D perspective card + `2×2` feature grid + CTA/pricing reveal (`Voice B` narrator).
   - **SC5 — Duo Unison Summon + Reaction:** Both mascots summon together in smoke burst, speak the closing CTA in locked stereo unison (`t5_unison.wav`), then pause ~0.8s before presenter reacts (`"Wait — both of you together?!"` / `human3_end.wav`).
   - **SC6 — Brand Stroke Outro:** Custom SVG path draw of the brand icon + tagline + pill CTA (`2.5–3.0s` hold).

### Phase 1 — Clean Denoised Video & Human Dialogue Stems
Run `scripts/prepare_footage.py` (or equivalent FFmpeg pipeline):
- **Video clips (`clip1..clipN.mp4`):**
  - Crop/scale to target canvas (`1080:1920`, `fps=30`), strip audio (`-an`), denoise gently (`hqdn3d=2.2:1.6:5:4,unsharp=3:3:0.35:3:3:0.0`), and enforce dense keyframes (`-g 15 -pix_fmt yuv420p`) so frame-by-frame browser capture seeks cleanly.
- **Human speech stems (`human_*.wav`):**
  - Extract from the exact same cut ranges with light noise reduction and broadcast loudness:
    `highpass=f=90,afftdn=nf=-25:tn=1,acompressor=threshold=-20dB:ratio=2.4:attack=5:release=60,loudnorm=I=-15:TP=-1.5:LRA=9` at `44100 Hz` stereo.

### Phase 2 — Outer-Shoulder Anchor Tracking & Verification
Run `scripts/track_shoulder_anchors.py`:
1. Per frame, detect head/face horizontal center `cx` (YCrCb skin mask or face detector, interpolated over missed frames, smoothed with zero-phase filter).
2. Extract **bottom-up sustained jacket/garment contour**: scan per column upward from lower frame trunk base through dark/garment pixels until hitting `>= 16` consecutive background pixels (eliminates false dips from fabric highlights).
3. Choose left/right anchor points **outside the raised collar hump** where `dy/dx` flattens (`< 0.80`) on the shoulder pad, keeping safe inset from frame edges (`x ∈ [150..210]` left, `x ∈ [830..905]` right for `1080px` width).
4. Smooth `[lx, ly, rx, ry]` with bidirectional triangular smoothing (`win=11` horizontal, `win=9` vertical) — **zero phase lag**.
5. **Mandatory Gate:** Inspect `shoulder_fit_check.jpg` visually before proceeding. Tweak collar thresholds or vertical boot-plant offset (`+8..+12px` onto shoulder crest) if boxes float above fabric or graze the chin/ear.

### Phase 3 — Expressive Character Voiceovers & Synced Stereo Mix
Choose the best TTS provider available in the environment:
- **Best Quality (Cloud / Authenticated):** ElevenLabs (`Eleven v4` or `Eleven v3` with Stability `0.30–0.40` "Creative", Similarity `~0.75`), or HeyGen Starfish / Gemini TTS. Use expressive punctuation (`!`, `?!`, pauses via commas) — **only** use bracketed audio tags like `[cheeky]` if verified supported by the active model so tags are never read aloud.
- **Zero-Network / Local:** Kokoro-82M (`scripts/synth_kokoro_expressive.py`), blending compatible style embeddings (`0.58 * hm_omega + 0.42 * am_puck` for cheeky male, `0.56 * hf_beta + 0.24 * hf_alpha + 0.20 * af_bella` for crisp female) with light phrase-specific semitone shaping (`asetrate` + `aresample` + `atempo`).

Run `scripts/mix_ar_voices.py`:
1. Tighten only internal dead silences between spoken islands (`130–175ms` gaps) so delivery feels punchy without unnatural fast-forward artifacts.
2. Apply equal-power stereo panning (`pan=-0.32` left mascot, `+0.32` right mascot, `0.0` promo).
3. For simultaneous unison (`t5_unison.wav`), align and RMS-match each clause between Voice A and Voice B individually, panning `-0.38` vs `+0.38`.
4. Layer subtle non-music SFX (`bomb_poof`, `pop`, `whoosh`, `impact`) in `sfx_master.wav` aligned to exact summon bombs, speaker switches, promo sweeps, and logo lock.
5. Extract normalized **30 fps RMS envelopes** (`envs[]`) with a silence noise-floor gate (`< 0.09 → 0`) into `ar_data.js` alongside per-frame shoulder tracks (`tracks[]`) and exact `schedule` JSON.

### Phase 4 — Deterministic 3D WebGL + HTML/GSAP Composition
Build from `templates/reel_composition.html` and `templates/voxel_characters.js`:
1. Keep **Three.js (`THREE.WebGLRenderer`)** synced strictly inside a pure deterministic `renderScene(t)` driven by GSAP timeline time (`tl.time()`, `tl.seek()`, `tl.pause()`, `onUpdate` — **never** `Date.now()`, `Math.random()`, `requestAnimationFrame` drift, or `repeat: -1`).
2. Seed particles via `mulberry32(seed)` for byte-identical multi-worker rendering.
3. Follow the HyperFrames render contract when rendering via HyperFrames (`npx hyperframes`):
   - Every timed scene/media element carries `class="clip"`, `data-start`, `data-duration`, `data-track-index`.
   - Never tween `display`, `visibility`, or `autoAlpha` on `.clip` elements (animate inner children).
   - Never manually call `.play()`, `.pause()`, or `.seek()` on `<video>`/`<audio>` elements. Keep raw `<video>` `muted` and give every `<audio>` a unique `id`.
   - Embed local fonts via `@font-face` in `./assets/fonts/` (especially Devanagari/non-Latin scripts like `Nirmala.ttf` / `NotoSansDevanagari`).

### Phase 5 — Verification & Delivery Render
Before finishing ANY render:
1. Run deterministic timeline/layout/contrast check (`npx hyperframes check --json` if using HyperFrames, or Playwright frame-scrubbing audit at key timestamps). Verify `0` runtime/lint/contrast errors.
2. Inspect keyframe PNGs / contact sheets across **every** scene (`hook`, `bomb drop`, `smoke burst`, `dialogue`, `promo 1`, `promo 2`, `duo unison smoke`, `reaction`, `outro`).
3. Render final delivery MP4 (`1080×1920 @ 30fps`, `yuv420p`, H.264 High + AAC 48kHz stereo).
4. Verify rendered file:
   - `ffprobe -v error -show_format -show_streams` (exact expected duration, resolution, fps, 2 streams)
   - `ffmpeg -i out.mp4 -af volumedetect -f null -` (healthy loudness `-19..-14 dBFS`, max peak `< -0.5 dB`, no clipping)
   - Decode rendered frames into a verification contact sheet + extract muxed audio to inspect **both** visually and aurally!

---

## Repository Structure (`ar-video-director`)

- `SKILL.md` — Complete agent instructions & self-contained prompt reference
- `CLAUDE_COPY_PASTE_PROMPT.md` — Ready-to-paste starter prompt for Claude & chat agents
- `scripts/prepare_footage.py` — Speech/silence cut + denoise + GOP-15 video prep + human audio stems
- `scripts/track_shoulder_anchors.py` — Connected-contour outer-shoulder tracker + zero-phase smoothing + fit check sheet
- `scripts/mix_ar_voices.py` — Phrase-island tightener, stereo unison sync, SFX cues & 30fps lip-sync JSON builder
- `scripts/synth_kokoro_expressive.py` — Offline expressive Kokoro-82M multilingual voice synthesizer
- `templates/voxel_characters.js` — Three.js procedural voxel mascots & multi-lobe soft smoke summon system
- `templates/reel_composition.html` — Ready-to-customize `1080×1920` AR + Promo + Brand SVG Outro composition
- `references/workflow-deep-dive.md` — Deep technical notes on camera math, voice styles, safe zones & debugging
