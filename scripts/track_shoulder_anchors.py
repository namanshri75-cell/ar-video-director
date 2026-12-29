"""Track outer-shoulder garment ridges frame-by-frame with zero-phase smoothing and verification sheet.

Usage:
  python track_shoulder_anchors.py --clips clip1_hook.mp4 clip2_listen.mp4 --out-json tracks.json --out-sheet shoulder_fit_check.jpg
"""

import argparse
import json
import pathlib
import cv2
import numpy as np


def zero_phase_smooth(arr, win=9):
    """Bidirectional triangular smoother with edge replication (zero lag, zero jitter)."""
    a = np.asarray(arr, dtype=np.float64)
    if len(a) < 3:
        return a
    half = win // 2
    w = np.array([half + 1 - abs(i - half) for i in range(win)], dtype=np.float64)
    w /= w.sum()
    return np.convolve(np.pad(a, (half, half), mode="edge"), w, mode="valid")


def detect_face_cx(frame):
    """Estimate horizontal face center via YCrCb skin chrominance inside upper torso/head zone."""
    h, w = frame.shape[:2]
    y0, y1 = int(h * 0.34), int(h * 0.66)
    x0, x1 = int(w * 0.18), int(w * 0.82)
    ycrcb = cv2.cvtColor(frame[y0:y1, x0:x1], cv2.COLOR_BGR2YCrCb)
    cr, cb = ycrcb[:, :, 1], ycrcb[:, :, 2]
    skin = (cr > 136) & (cr < 180) & (cb > 78) & (cb < 130)
    xs = np.where(skin)[1]
    if len(xs) < 400:
        return np.nan
    return float(x0) + float(np.median(xs))


def bottom_up_shoulder_curve(frame, y_top=1100, y_bot=1860, bg_thresh=126, run_bright=16):
    """
    Scan upward per column from torso base (y_bot) through darker garment pixels until
    hitting >= run_bright sustained background pixels, ignoring specular highlights on fabric.
    For bright shirts against a dark wall, invert bg_thresh logic or pass --light-shirt.
    """
    h, w = frame.shape[:2]
    y_top = max(0, min(y_top, h - 100))
    y_bot = min(h, y_bot)
    gray = cv2.cvtColor(frame[y_top:y_bot, :], cv2.COLOR_BGR2GRAY)

    bright = (gray >= bg_thresh).astype(np.float32)
    kernel = np.ones((run_bright, 1), dtype=np.float32) / float(run_bright)
    sustained = cv2.filter2D(bright, -1, kernel, borderType=cv2.BORDER_REPLICATE) > 0.94

    has_garment_base = gray[-30:, :].mean(axis=0) < (bg_thresh - 14)
    h_roi = sustained.shape[0]
    rev = sustained[::-1, :]
    first_from_bot = np.argmax(rev, axis=0)
    any_bg = rev.any(axis=0)

    top_y = np.full(w, np.nan, dtype=np.float64)
    for col in range(w):
        if has_garment_base[col] and any_bg[col]:
            boundary_row = (h_roi - 1) - int(first_from_bot[col])
            y_abs = y_top + boundary_row + (run_bright // 2)
            sub = gray[max(0, y_abs - y_top - 4):min(h_roi, y_abs - y_top + 22), col]
            dk = np.where(sub < (bg_thresh - 22))[0]
            if len(dk):
                y_abs = max(0, y_abs - 4) + int(dk[0])
            top_y[col] = float(np.clip(y_abs, y_top, y_bot))
    return top_y


def track_clip(video_path: pathlib.Path, boot_offset=10, collar_clear_px=315, bg_thresh=126):
    """Return [lx, ly, rx, ry] shoulder coordinates per frame plus sampled frames."""
    cap = cv2.VideoCapture(str(video_path))
    raw_cx, curves, frames_cache = [], [], []
    w_frame = None
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        w_frame = frame.shape[1]
        frames_cache.append(frame)
        raw_cx.append(detect_face_cx(frame))
        curves.append(bottom_up_shoulder_curve(frame, bg_thresh=bg_thresh))
    cap.release()

    n = len(frames_cache)
    cx_arr = np.array(raw_cx, dtype=np.float64)
    valid = ~np.isnan(cx_arr)
    if valid.any():
        cx_arr = np.interp(np.arange(n), np.where(valid)[0], cx_arr[valid])
    else:
        cx_arr = np.full(n, (w_frame or 1080) * 0.48)
    cx_arr = zero_phase_smooth(cx_arr, win=11)

    lx_list, ly_list, rx_list, ry_list = [], [], [], []
    for i in range(n):
        curve = curves[i]
        cx = cx_arr[i]

        # Left shoulder ridge outside raised collar/jaw margin
        l_target = float(np.clip(cx - collar_clear_px, 145.0, 205.0))
        l_win = np.arange(max(0, int(l_target) - 20), min(len(curve), int(l_target) + 21))
        l_vals = curve[l_win]
        l_good = l_vals[~np.isnan(l_vals)]
        lx = l_target
        ly = float(np.nanpercentile(l_good, 35)) if len(l_good) >= 4 else 1510.0

        # Right shoulder ridge strictly outward past raised collar drop into horizontal plateau
        r_lo = int(np.clip(cx + collar_clear_px, 800, 875))
        r_hi = min(len(curve) - 60, 950)
        r_slice = curve[r_lo:r_hi]
        r_flat_idx = np.where((~np.isnan(r_slice)) & (r_slice >= 1335.0))[0]
        if len(r_flat_idx) >= 10:
            xs_r = np.arange(r_lo, r_hi)
            r_interp = np.interp(xs_r, xs_r[r_flat_idx], r_slice[r_flat_idx])
            found_rx = None
            for k in range(0, len(r_interp) - 24):
                slope = (r_interp[k + 20] - r_interp[k]) / 20.0
                if slope < 0.70:
                    found_rx = float(np.clip(xs_r[k] + 24.0, r_lo + 12, 905.0))
                    break
            rx = found_rx if found_rx is not None else float(np.clip(cx + 380.0, 845.0, 905.0))
            r_win = np.arange(max(0, int(rx) - 18), min(len(curve), int(rx) + 19))
            r_vals = curve[r_win]
            r_good = r_vals[(~np.isnan(r_vals)) & (r_vals >= 1335.0)]
            ry = float(np.nanmedian(r_good)) if len(r_good) >= 5 else float(np.nanmedian(r_slice[r_flat_idx]))
        else:
            rx = float(np.clip(cx + 380.0, 845.0, 905.0))
            ry = 1410.0

        lx_list.append(lx)
        ly_list.append(ly + boot_offset)
        rx_list.append(rx)
        ry_list.append(ry + boot_offset)

    lx_s = zero_phase_smooth(lx_list, win=11)
    ly_s = zero_phase_smooth(ly_list, win=9)
    rx_s = zero_phase_smooth(rx_list, win=11)
    ry_s = zero_phase_smooth(ry_list, win=9)

    pts = [
        [round(float(lx_s[k]), 1), round(float(ly_s[k]), 1), round(float(rx_s[k]), 1), round(float(ry_s[k]), 1)]
        for k in range(n)
    ]
    return pts, frames_cache


def save_check_sheet(samples, out_img: pathlib.Path, cols=5):
    """Draw character placement boxes onto sampled frames so alignment is inspected visually."""
    tiles = []
    for name, fidx, frame, (lx, ly, rx, ry) in samples:
        vis = frame.copy()
        lx_i, ly_i, rx_i, ry_i = int(lx), int(ly), int(rx), int(ry)
        cv2.rectangle(vis, (lx_i - 62, ly_i - 210), (lx_i + 62, ly_i), (0, 0, 255), 4)
        cv2.circle(vis, (lx_i, ly_i), 10, (0, 255, 255), -1)
        cv2.rectangle(vis, (rx_i - 62, ry_i - 210), (rx_i + 62, ry_i), (255, 130, 0), 4)
        cv2.circle(vis, (rx_i, ry_i), 10, (0, 255, 255), -1)
        cv2.putText(vis, f"{name} f={fidx} L({lx_i},{ly_i}) R({rx_i},{ry_i})", (24, 70),
                    cv2.FONT_HERSHEY_SIMPLEX, 1.1, (0, 255, 255), 3)
        tiles.append(cv2.resize(vis, (360, 640)))

    rows = [np.hstack(tiles[i:i + cols]) for i in range(0, len(tiles) - (len(tiles) % cols or 0), cols)]
    if rows:
        out_img.parent.mkdir(parents=True, exist_ok=True)
        cv2.imwrite(str(out_img), np.vstack(rows), [cv2.IMWRITE_JPEG_QUALITY, 92])
        print("Saved diagnostic shoulder check sheet:", out_img)


def main():
    ap = argparse.ArgumentParser(description="Track outer shoulder coordinates for AR overlays.")
    ap.add_argument("--clips", nargs="+", required=True, help="Input muted video clip paths")
    ap.add_argument("--out-json", default="tracks.json", help="Output tracks JSON")
    ap.add_argument("--out-sheet", default="shoulder_fit_check.jpg", help="Diagnostic check image")
    ap.add_argument("--boot-offset", type=int, default=10, help="Vertical px planting feet onto shoulder ridge")
    ap.add_argument("--bg-thresh", type=int, default=126, help="Grayscale background threshold above dark garment")
    args = ap.parse_args()

    all_tracks = {}
    samples = []
    for clip_str in args.clips:
        p = pathlib.Path(clip_str)
        key = p.stem
        pts, frames = track_clip(p, boot_offset=args.boot_offset, bg_thresh=args.bg_thresh)
        all_tracks[key] = pts
        for fidx in np.linspace(2, max(2, len(frames) - 3), 5, dtype=int):
            samples.append((key, int(fidx), frames[fidx], pts[fidx]))
        print(f"Tracked {key}: {len(pts)} frames")

    pathlib.Path(args.out_json).write_text(json.dumps(all_tracks), encoding="utf-8")
    save_check_sheet(samples, pathlib.Path(args.out_sheet))


if __name__ == "__main__":
    main()
