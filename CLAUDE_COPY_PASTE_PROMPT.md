# Ready-to-Paste Prompt for Claude / Any AI Agent

Copy everything inside the code block below (or paste the contents of `SKILL.md` right after it) when asking **Claude**, **Cursor**, **Codex**, or **Antigravity** to edit a talking-head video into a 3D AR Reel:

```text
You are my AR Video Director. Follow every technical rule, visual verification gate, and pipeline step from the `ar-video-director` skill below.

### MY PROJECT INPUTS (Edit these lines before sending)
- Raw camera video path: <e.g. ./raw_camera.mp4>
- Brand / Product name & URL: <e.g. AcmeCRM · acme.com>
- Language & Voice preference: <Hindi / Hinglish / English · ElevenLabs / offline Kokoro / HeyGen>
- Background music: <None — dialogue + SFX only | OR path/style>
- Product screenshots / logo folder: <e.g. ./assets/screens/ — mask any real phone numbers/emails with dummy placeholders>
- Target format: Vertical 9:16 (1080x1920 @ 30fps)

### DIALOGUE & SCENE SCRIPT
- SC1 (Human Hook - original voice): "..."
- SC2 (Character A Left Shoulder - playful/mischievous): "..."
- SC2 (Character B Right Shoulder - smart/helpful): "..."
- SC3 (Human Question - original voice): "..."
- SC4 (3D Product Showcase - Character B narrator): "..."
- SC5 (Both Characters Summon Together in Smoke + Speak in Locked Unison): "..."
- SC5 (Human Shocked Reaction - original voice): "..."
- SC6 (Custom SVG Logo Stroke Outro): Brand icon + tagline + CTA pill

### MANDATORY QUALITY REQUIREMENTS
1. Extract and denoise my original voice clips cleanly; do NOT overwrite my on-camera lines with AI voices.
2. Track outer jacket/shirt shoulders frame-by-frame (zero-phase smoothed, NEVER sliding onto the neck collar or drifting off the shoulder) and generate `shoulder_fit_check.jpg` to inspect visually BEFORE rendering.
3. Add a brief dropping mini-bomb + soft swirling translucent smoke ("dhuaan") puff effect on EVERY shoulder summon — NO hard white ball spheres.
4. Keep ALL captions strictly in the lower-third — NEVER in the center blocking the face or product cards.
5. Mix stereo dialogue (`loudnorm -15 LUFS`) with crisp non-music SFX (`bomb_poof`, `pop`, `whoosh`, `impact`), synced 30fps RMS lip movement, and locked unison timing across both voices.
6. Render deterministic 1080x1920 30fps MP4, then inspect both decoded video contact sheets and extracted audio before reporting done.
```

---

### If the agent has terminal/workspace access:
Also tell the agent:
> Clone or reference `https://github.com/namanshri75-cell/ar-video-director` for `scripts/prepare_footage.py`, `scripts/track_shoulder_anchors.py`, `scripts/mix_ar_voices.py`, `scripts/synth_kokoro_expressive.py`, `templates/voxel_characters.js`, and `templates/reel_composition.html`.
