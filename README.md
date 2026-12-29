# AR Video Director 🎬✨

**Create studio-grade 3D AR Talking-Head Reels & Shoulder-Mascot Explainer Videos with any AI Coding Agent** *(Claude, Antigravity, Cursor, Codex, OpenClaw, Gemini CLI)*.

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Agent Skills Compatible](https://img.shields.io/badge/Agent%20Skills-Open%20Standard-1D63D6)](SKILL.md)

Turn a raw webcam/phone selfie clip + script into a **9:16 vertical AR reel** featuring:
- **Locked Outer-Shoulder Tracking** (connected garment contour + zero-phase filtering so characters ride naturally on real jacket/shirt shoulders — zero floating, zero jitter)
- **3D Voxel / Blocky Shoulder Characters** rendered in transparent Three.js WebGL with lip-synced mouths, blinking, waving hands, and flapping wings
- **Soft Swirling Smoke ("Dhuaan") Summon VFX** + mini fuse-bomb entry bursts (soft radial translucent cloud sprites, not harsh white spheres)
- **Expressive Multilingual Dialogue & Locked Stereo Unison** supporting ElevenLabs (`Eleven v4` / `v3`), HeyGen, or 100% offline **Kokoro-82M** blending
- **Lower-Third Safe-Zone Captions** (never blocking face or center frame)
- **3D Perspective Product Showcase Cutaway + Custom SVG Logo Stroke Outro**
- **Deterministic Frame-Exact MP4 Export** verified visually and aurally

---

## 🚀 Quick Use (2 Ways)

### Option A — Copy & Paste Directly to Claude (Zero Setup)
1. Open [CLAUDE_COPY_PASTE_PROMPT.md](CLAUDE_COPY_PASTE_PROMPT.md) (or copy [SKILL.md](SKILL.md) in full).
2. Paste it into **Claude** (`claude.ai`, Claude Code, or any AI agent chat), followed by your raw video path, brand/product details, and script lines.
3. Claude will follow the exact pipeline — cutting clean pauses, tracking shoulder coordinates visually with a contact sheet check, building 3D smoke + voxel overlays, syncing voiceovers + 30 fps lip-sync, verifying decoded frames, and exporting a final MP4.

### Option B — Install as an Agent Skill Repo
```bash
# Clone into your skills directory or project
git clone https://github.com/namanshri75-cell/ar-video-director.git
```
Or install via Agent Skills CLI:
```bash
npx skills add https://github.com/namanshri75-cell/ar-video-director
```

---

## 📁 What's Inside

```text
ar-video-director/
├── SKILL.md                          # Complete AI Agent SOP (copy-paste or installable skill)
├── CLAUDE_COPY_PASTE_PROMPT.md       # Clean starter prompt template for Claude & AI agents
├── README.md                         # Overview, usage & prerequisites
├── LICENSE                           # MIT License
├── .claude-plugin/
│   └── plugin.json                   # Claude plugin / marketplace manifest
├── scripts/
│   ├── prepare_footage.py            # Cut silent/speech segments, denoise footage (-g 15) & extract clean human audio stems
│   ├── track_shoulder_anchors.py     # Bottom-up outer-shoulder contour tracker + zero-phase smoother + fit verification sheet
│   ├── mix_ar_voices.py              # Clause-tightening, stereo shoulder panning, locked duo unison, SFX mix & 30fps lip-sync JSON
│   └── synth_kokoro_expressive.py    # Offline Kokoro-82M expressive clause-by-clause blended multilingual TTS
├── templates/
│   ├── voxel_characters.js           # Three.js procedural voxel angels/devils + swirling smoke sprite summon system
│   └── reel_composition.html         # 1080x1920 deterministic GSAP + Three.js AR & 3D showcase HyperFrames composition
└── references/
    └── workflow-deep-dive.md         # Tuning guide for tracking thresholds, ElevenLabs creative settings, safe zones & QA
```

---

## 🛠️ Prerequisites

- **FFmpeg + FFprobe** on `PATH` (media cutting, denoising, loudness normalization, verification)
- **Python 3.10+** with:
  ```bash
  pip install opencv-python numpy soundfile
  # Optional offline TTS:
  pip install kokoro-onnx
  ```
- **Node.js 22+** with **HyperFrames CLI** (or Chromium + Puppeteer) for deterministic frame-exact HTML/WebGL → MP4 rendering (`npx hyperframes render --quality delivery`).

---

## 🔁 Pipeline Overview

```text
Raw Camera Video ──▶ prepare_footage.py ──▶ clip1..N.mp4 (denoised, -an, -g 15)
                          │                        │
                          ▼                        ▼
                    human_*.wav          track_shoulder_anchors.py ──▶ shoulder_fit_check.jpg (Inspect!)
                                                                             │
TTS Clips (ElevenLabs / Kokoro / HeyGen) ──▶ mix_ar_voices.py ───────────────┴──▶ ar_data.js + voice_master.wav + sfx_master.wav
                                                                                           │
templates/reel_composition.html + templates/voxel_characters.js ◀──────────────────────────┘
        │
        ▼
Deterministic Check & Delivery Render ──▶ out.mp4 + Decoded Frame & Audio Verification
```

---

## 📜 License

MIT © 2026 [Naman Srivastava](https://github.com/namanshri75-cell)
