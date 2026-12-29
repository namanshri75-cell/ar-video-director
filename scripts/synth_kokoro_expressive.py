"""Offline expressive multilingual speech synthesis via blended Kokoro-82M style vectors.

Usage:
  python synth_kokoro_expressive.py --model kokoro-v1.0.onnx --voices voices-v1.0.bin ^
    --text "अरे कोई बात नहीं!" --blend hm_omega:0.58,am_puck:0.42 --semitones 2.4 --speed 1.16 --lang hi --out red_line.wav
"""

import argparse
import pathlib
import subprocess
import kokoro_onnx
import soundfile as sf


def parse_blend(blend_spec: str, model: kokoro_onnx.Kokoro):
    vec = None
    for part in blend_spec.split(","):
        name, w_str = part.strip().split(":")
        style = model.get_voice_style(name.strip()) * float(w_str)
        vec = style if vec is None else (vec + style)
    return vec


def synth_line(model_path: str, voices_path: str, text: str, blend: str, lang: str,
               speed: float, semitones: float, out_path: pathlib.Path):
    k = kokoro_onnx.Kokoro(model_path, voices_path)
    voice_vec = parse_blend(blend, k)
    audio, sr = k.create(text, voice=voice_vec, speed=speed, lang=lang)

    tmp_raw = out_path.with_suffix(".raw.wav")
    sf.write(str(tmp_raw), audio, sr)

    af = [
        "silenceremove=start_periods=1:start_threshold=-40dB:detection=peak",
        "areverse",
        "silenceremove=start_periods=1:start_threshold=-40dB:detection=peak",
        "areverse",
    ]
    if abs(semitones) > 0.03:
        factor = 2.0 ** (semitones / 12.0)
        af.extend([f"asetrate={sr}*{factor:.6f}", f"aresample={sr}", f"atempo={1.0 / factor:.6f}"])
    af.append("highpass=f=90,treble=g=2.0:f=4200,acompressor=threshold=-18dB:ratio=2.3:attack=5:release=60,loudnorm=I=-15:TP=-1.5:LRA=9")

    subprocess.run(
        ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_raw),
         "-af", ",".join(af), "-ar", "44100", "-ac", "1", "-c:a", "pcm_s16le", str(out_path)],
        check=True
    )
    tmp_raw.unlink(missing_ok=True)
    print("Synthesized expressive Kokoro line:", out_path)


def main():
    ap = argparse.ArgumentParser(description="Offline expressive Kokoro-82M voice synthesis with style blending.")
    ap.add_argument("--model", required=True, help="Path to kokoro-v1.0.onnx")
    ap.add_argument("--voices", required=True, help="Path to voices-v1.0.bin")
    ap.add_argument("--text", required=True)
    ap.add_argument("--blend", default="hm_omega:0.58,am_puck:0.42", help="Comma list voice:weight")
    ap.add_argument("--lang", default="hi")
    ap.add_argument("--speed", type=float, default=1.15)
    ap.add_argument("--semitones", type=float, default=0.0)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    synth_line(args.model, args.voices, args.text, args.blend, args.lang, args.speed, args.semitones, pathlib.Path(args.out))


if __name__ == "__main__":
    main()
