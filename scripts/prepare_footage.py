"""Prepare raw talking-head video into denoised timeline-safe clips and clean human speech stems.

Usage:
  python prepare_footage.py --input raw_camera.mp4 --inspect
  python prepare_footage.py --input raw_camera.mp4 --cuts-json cuts.json --out-dir ./assets
"""

import argparse
import json
import pathlib
import re
import subprocess


def run(cmd):
    subprocess.run(cmd, check=True)


def inspect_footage(video_path: pathlib.Path, out_sheet: pathlib.Path):
    """Print speech/silence intervals via FFmpeg silencedetect and save a 2fps frame contact sheet."""
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "format=duration:stream=width,height,r_frame_rate",
        "-of", "json", str(video_path)
    ], text=True)
    print("MEDIA PROBE:\n", probe)

    res = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(video_path), "-af", "silencedetect=noise=-32dB:d=0.40", "-f", "null", "-"],
        capture_output=True, text=True
    )
    events = re.findall(r"(silence_start|silence_end): ([\d.]+)", res.stderr)
    print("SILENCE EVENTS:", events)

    out_sheet.parent.mkdir(parents=True, exist_ok=True)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(video_path),
        "-vf", "fps=2,scale=270:-1,tile=6x10", "-frames:v", "1", str(out_sheet)
    ])
    print("Saved 2fps timeline contact sheet:", out_sheet)


def process_cuts(video_path: pathlib.Path, cuts_file: pathlib.Path, out_dir: pathlib.Path, width: int, height: int):
    """Cut muted denoised GOP-15 video clips and matching denoised human WAV stems."""
    cuts = json.loads(cuts_file.read_text(encoding="utf-8"))
    foot_dir = out_dir / "footage"
    voice_dir = out_dir / "voices"
    foot_dir.mkdir(parents=True, exist_ok=True)
    voice_dir.mkdir(parents=True, exist_ok=True)

    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},fps=30,"
        f"hqdn3d=2.2:1.6:5:4,unsharp=3:3:0.35:3:3:0.0,format=yuv420p"
    )
    af = (
        "highpass=f=90,afftdn=nf=-25:tn=1,"
        "acompressor=threshold=-20dB:ratio=2.4:attack=5:release=60,"
        "loudnorm=I=-15:TP=-1.5:LRA=9"
    )

    for seg in cuts:
        name = seg["name"]
        ss = str(seg["start"])
        dur = str(seg["duration"])
        v_out = foot_dir / f"{name}.mp4"
        run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-ss", ss, "-t", dur, "-i", str(video_path),
            "-vf", vf, "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-g", "15", "-keyint_min", "15",
            str(v_out)
        ])
        print("Wrote muted video clip:", v_out)

        if seg.get("extract_voice"):
            a_name = seg.get("voice_name", f"{name}.wav")
            a_out = voice_dir / a_name
            run([
                "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                "-ss", ss, "-t", dur, "-i", str(video_path),
                "-vn", "-af", af, "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le",
                str(a_out)
            ])
            print("Wrote denoised human voice stem:", a_out)


def main():
    ap = argparse.ArgumentParser(description="Inspect and prepare raw footage for AR Reel compositing.")
    ap.add_argument("--input", required=True, help="Raw camera MP4 path")
    ap.add_argument("--inspect", action="store_true", help="Inspect silence intervals and export 2fps contact sheet")
    ap.add_argument("--sheet", default="timeline_2fps.jpg", help="Contact sheet path for --inspect")
    ap.add_argument("--cuts-json", help="JSON array: [{name, start, duration, extract_voice?, voice_name?}]")
    ap.add_argument("--out-dir", default="./assets", help="Assets output folder")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    args = ap.parse_args()

    src = pathlib.Path(args.input)
    if args.inspect:
        inspect_footage(src, pathlib.Path(args.sheet))
    if args.cuts_json:
        process_cuts(src, pathlib.Path(args.cuts_json), pathlib.Path(args.out_dir), args.width, args.height)


if __name__ == "__main__":
    main()
