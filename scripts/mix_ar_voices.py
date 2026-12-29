"""Tighten TTS speech islands, sync stereo unison clauses, mix SFX cues, and export 30fps lip-sync envelopes.

Usage:
  python mix_ar_voices.py --manifest ar_manifest.json --tracks tracks.json --out-js ar_data.js
"""

import argparse
import json
import pathlib
import subprocess
import numpy as np
import soundfile as sf

SR = 44100


def load_mono(path: pathlib.Path, tmp: pathlib.Path):
    w = tmp / f"_{path.stem}_44k.wav"
    subprocess.run(["ffmpeg", "-y", "-i", str(path), "-ar", str(SR), "-ac", "1", str(w)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    y, _ = sf.read(str(w), dtype="float32")
    return y


def extract_islands(y, thr=0.012, min_gap_ms=140, pad_pre_ms=25, pad_post_ms=45):
    """Split speech clip at true silent pauses while preserving consonant attacks and tails."""
    hop = int(SR * 0.01)
    rms = np.array([np.sqrt(np.mean(y[i:i + hop] ** 2)) for i in range(0, len(y), hop)])
    active = rms > thr
    gap_bins = max(4, min_gap_ms // 10)
    raw = []
    in_seg, s, g = False, 0, 0
    for idx, a in enumerate(active):
        if a:
            if not in_seg:
                s, in_seg = idx, True
            g = 0
        elif in_seg:
            g += 1
            if g >= gap_bins:
                raw.append((s * hop, (idx - g + 1) * hop))
                in_seg, g = False, 0
    if in_seg:
        raw.append((s * hop, len(y)))

    out = []
    pre, post = int(SR * pad_pre_ms / 1000.0), int(SR * pad_post_ms / 1000.0)
    for i, (s0, s1) in enumerate(raw):
        a = max(0 if i == 0 else raw[i - 1][1], s0 - pre)
        b = min(len(y) if i == len(raw) - 1 else raw[i + 1][0], s1 + post)
        seg = y[a:b].copy()
        fade = min(len(seg) // 4, int(SR * 0.008))
        if fade > 1:
            ramp = np.linspace(0.0, 1.0, fade, dtype=np.float32)
            seg[:fade] *= ramp
            seg[-fade:] *= ramp[::-1]
        out.append(seg)
    return out


def pan_stereo(mono, pan=0.0):
    """Equal-power stereo panning from left (-1.0) to right (+1.0)."""
    ang = (pan + 1.0) * (np.pi / 4.0)
    return np.stack([mono * np.cos(ang), mono * np.sin(ang)], axis=1)


def polish_and_save(stereo, dst_wav: pathlib.Path, eq_filter: str, tmp: pathlib.Path, target_max_s=None):
    pre = tmp / f"_{dst_wav.stem}_pre.wav"
    sf.write(str(pre), np.clip(stereo, -0.98, 0.98), SR)
    af = [eq_filter] if eq_filter else []
    dur = len(stereo) / SR
    if target_max_s is not None and dur > target_max_s:
        ratio = min(1.22, max(1.005, dur / (target_max_s - 0.03)))
        af.append(f"atempo={ratio:.5f}")
    af.append("loudnorm=I=-15:TP=-1.5:LRA=9")
    subprocess.run(
        ["ffmpeg", "-y", "-i", str(pre), "-af", ",".join(af), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(dst_wav)],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return float(sf.info(str(dst_wav)).duration)


def time_stretch_mono(seg, target_dur: float, tag: str, tmp: pathlib.Path):
    cur = len(seg) / SR
    if abs(cur - target_dur) < 0.012:
        return seg
    ratio = float(np.clip(cur / target_dur, 0.78, 1.32))
    pin, pout = tmp / f"_{tag}_in.wav", tmp / f"_{tag}_out.wav"
    sf.write(str(pin), seg, SR)
    subprocess.run(["ffmpeg", "-y", "-i", str(pin), "-af", f"atempo={ratio:.6f}", "-ar", str(SR), "-ac", "1", str(pout)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    out, _ = sf.read(str(pout), dtype="float32")
    return out


def env_30fps(wav_path: pathlib.Path):
    """Extract normalized 30 fps RMS energy array with low-level floor gate for crisp mouth closure."""
    y, sr = sf.read(str(wav_path), dtype="float32")
    if y.ndim > 1:
        y = y.mean(axis=1)
    hop = int(round(sr / 30.0))
    n = int(np.ceil(len(y) / hop)) + 1
    rms = np.array([
        np.sqrt(np.mean(y[max(0, fi * hop - hop // 2):min(len(y), fi * hop + (3 * hop) // 2)] ** 2))
        if max(0, fi * hop - hop // 2) < len(y) else 0.0
        for fi in range(n)
    ])
    mx = max(1e-5, float(np.percentile(rms, 95)) if len(rms) else 1.0)
    norm = np.clip(rms / mx, 0.0, 1.0)
    norm = np.where(norm < 0.09, 0.0, norm)
    return [round(float(v), 3) for v in norm]


def build_from_manifest(manifest_path: pathlib.Path, tracks_path: pathlib.Path, out_js: pathlib.Path):
    """
    Manifest JSON schema:
    {
      "total_duration": 50.0,
      "voices_dir": "./assets/voices",
      "sfx_dir": "./assets/sfx",
      "schedule": {...},
      "tighten": [{"id": "t1_red", "src": "raw/red_1.mp3", "gaps_ms": [150], "pan": -0.32, "eq": "...", "max_s": 3.95}],
      "unison": {"id": "t5_unison", "left_src": "raw/red_uni.mp3", "right_src": "raw/blue_uni.mp3", "max_s": 5.45},
      "placements": [{"start": 3.347, "file": "t1_red.wav", "gain": 1.0}],
      "sfx_cues": [{"start": 3.16, "file": "bomb_poof.wav", "gain": 0.56, "pan": -0.32}]
    }
    """
    cfg = json.loads(manifest_path.read_text(encoding="utf-8"))
    vdir = pathlib.Path(cfg["voices_dir"])
    sdir = pathlib.Path(cfg["sfx_dir"])
    tmp = vdir / "_mix_tmp"
    tmp.mkdir(parents=True, exist_ok=True)

    envs = {}
    for item in cfg.get("tighten", []):
        y = load_mono(pathlib.Path(item["src"]), tmp)
        islands = extract_islands(y, min_gap_ms=item.get("min_gap_ms", 140))
        gaps = item.get("gaps_ms", [150])
        parts = []
        for i, seg in enumerate(islands):
            parts.append(seg)
            if i < len(islands) - 1:
                parts.append(np.zeros(int(SR * gaps[min(i, len(gaps) - 1)] / 1000.0), dtype=np.float32))
        mono = np.concatenate(parts) if parts else y
        dst = vdir / f"{item['id']}.wav"
        polish_and_save(pan_stereo(mono, item.get("pan", 0.0)), dst, item.get("eq", ""), tmp, item.get("max_s"))
        envs[item["id"]] = env_30fps(dst)

    uni = cfg.get("unison")
    if uni:
        yr = load_mono(pathlib.Path(uni["left_src"]), tmp)
        yb = load_mono(pathlib.Path(uni["right_src"]), tmp)
        ir, ib = extract_islands(yr, min_gap_ms=160), extract_islands(yb, min_gap_ms=160)
        if len(ir) == len(ib) and len(ir) >= 2:
            r_list, b_list = [], []
            for idx, (rs, bs) in enumerate(zip(ir, ib)):
                tgt = ((len(rs) / SR) * 0.45 + (len(bs) / SR) * 0.55) * 0.96
                rs2 = time_stretch_mono(rs, tgt, f"ur{idx}", tmp)
                bs2 = time_stretch_mono(bs, tgt, f"ub{idx}", tmp)
                rs2 *= 0.14 / max(1e-4, float(np.sqrt(np.mean(rs2 ** 2))))
                bs2 *= 0.14 / max(1e-4, float(np.sqrt(np.mean(bs2 ** 2))))
                nmin = min(len(rs2), len(bs2))
                r_list.append(rs2[:nmin])
                b_list.append(bs2[:nmin])
                if idx < len(ir) - 1:
                    pad = np.zeros(int(SR * 0.155), dtype=np.float32)
                    r_list.append(pad)
                    b_list.append(pad)
            rf, bf = np.concatenate(r_list), np.concatenate(b_list)
        else:
            tgt = ((len(yr) + len(yb)) / (2.0 * SR)) * 0.92
            rf = time_stretch_mono(yr, tgt, "ur_all", tmp)
            bf = time_stretch_mono(yb, tgt, "ub_all", tmp)
            nmin = min(len(rf), len(bf))
            rf, bf = rf[:nmin], bf[:nmin]
        dst_u = vdir / f"{uni['id']}.wav"
        stereo_u = pan_stereo(rf, -0.38) * 0.72 + pan_stereo(bf, 0.38) * 0.72
        polish_and_save(stereo_u, dst_u, "highpass=f=85,acompressor=threshold=-18dB:ratio=2.2:attack=5:release=60",
                        tmp, uni.get("max_s"))
        envs[uni["id"]] = env_30fps(dst_u)

    total_samples = int(round(cfg["total_duration"] * SR))
    voice_master = np.zeros((total_samples, 2), dtype=np.float32)
    for pl in cfg.get("placements", []):
        y, _ = sf.read(str(vdir / pl["file"]), dtype="float32")
        if y.ndim == 1:
            y = np.stack([y, y], axis=1)
        i0 = int(round(pl["start"] * SR))
        i1 = min(total_samples, i0 + len(y))
        if i1 > i0:
            voice_master[i0:i1] += y[:i1 - i0] * pl.get("gain", 1.0)
    sf.write(str(vdir / "voice_master.wav"), np.clip(voice_master, -0.96, 0.96), SR, subtype="PCM_16")

    sfx_master = np.zeros((total_samples, 2), dtype=np.float32)
    for cue in cfg.get("sfx_cues", []):
        y, _ = sf.read(str(sdir / cue["file"]), dtype="float32")
        mono = y.mean(axis=1) if y.ndim > 1 else y
        st = pan_stereo(mono, cue.get("pan", 0.0)) * cue.get("gain", 0.45)
        i0 = int(round(cue["start"] * SR))
        i1 = min(total_samples, i0 + len(st))
        if i1 > i0:
            sfx_master[i0:i1] += st[:i1 - i0]
    sf.write(str(sdir / "sfx_master.wav"), np.clip(sfx_master, -0.96, 0.96), SR, subtype="PCM_16")

    payload = {
        "schedule": cfg["schedule"],
        "tracks": json.loads(tracks_path.read_text(encoding="utf-8")),
        "envs": envs,
    }
    out_js.write_text("window.AR_DATA = " + json.dumps(payload, ensure_ascii=False) + ";\n", encoding="utf-8")
    print("Wrote voice_master.wav, sfx_master.wav, and", out_js)


def main():
    ap = argparse.ArgumentParser(description="Mix AR character voices, SFX cues, and 30fps lip-sync envelopes.")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--tracks", required=True)
    ap.add_argument("--out-js", default="ar_data.js")
    args = ap.parse_args()
    build_from_manifest(pathlib.Path(args.manifest), pathlib.Path(args.tracks), pathlib.Path(args.out_js))


if __name__ == "__main__":
    main()
