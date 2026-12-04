"""Ceiling and sensitivity of the v2ui appearance and timing scores.

Two questions:

  ceiling      What do the scores read when the code is exactly right, and the only difference
               is that the source went through a video (compression, noise, a lower frame rate)?
  sensitivity  How far do the scores move when one known parameter of the motion is wrong
               (easing, duration, start time, stagger gap), and does a hard cut hide it?

The reference and every variant are the same page (stage.html) with different query strings, so
the true error is known. It is read back from the DOM as the position of each tracked element.

    python experiments/metric_ceiling/run.py            # writes results.json next to this file

Needs ffmpeg, Chromium and the vendored GSAP, like the browser tests.
"""
from __future__ import annotations

import io
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

from v2ui import metrics
from v2ui.browser import browser, open_anim, serve, stage_size
from v2ui.video import all_frames, need

HERE = Path(__file__).resolve().parent
PAGE = HERE / "stage.html"
OUT = HERE / "out"
FPS = 24
SCORE_W = 192                     # the working width v2ui diff scores at
STILL_EVERY = 12                  # v2ui diff looks at one still every 0.5 s by default

SCENES = ["slide", "stagger", "cut"]
REFERENCE = {"ease": "power2.inOut", "k": 1.0, "delay": 0.0, "gap": 0.08}

EASES = ["none", "power1.inOut", "sine.inOut", "power3.inOut", "power4.inOut",
         "power2.out", "power2.in", "back.out(1.7)", "elastic.out(1,0.4)"]
DURATIONS = [0.5, 0.8, 0.9, 1.1, 1.25, 2.0]
DELAYS = [0.04, 0.08, 0.16, 0.32]
GAPS = [0.0, 0.04, 0.12, 0.16]

# How the reference video is degraded before the exact same code is compared with it.
DEGRADATIONS = {
    "h264 crf16 (v2ui render)": ["-crf", "16"],
    "h264 crf30": ["-crf", "30"],
    "h264 crf40": ["-crf", "40"],
    "temporal noise": ["-vf", "noise=alls=12:allf=t", "-crf", "16"],
    "heavy temporal noise": ["-vf", "noise=alls=30:allf=t", "-crf", "16"],
    "12 fps source": ["-vf", "fps=12,fps=24", "-crf", "16"],
    "8 fps source": ["-vf", "fps=8,fps=24", "-crf", "16"],
}


def conditions() -> list[dict]:
    rows = []
    for scene in SCENES:
        rows += [{"scene": scene, "group": "ease", "label": e, "ease": e} for e in EASES]
        rows += [{"scene": scene, "group": "duration", "label": f"x{k}", "k": k} for k in DURATIONS]
        rows += [{"scene": scene, "group": "delay", "label": f"+{int(d * 1000)} ms", "delay": d} for d in DELAYS]
    rows += [{"scene": "stagger", "group": "gap", "label": f"{int(g * 1000)} ms", "gap": g} for g in GAPS]
    return rows


def query(scene: str, c: dict) -> str:
    p = {**REFERENCE, **{k: c[k] for k in REFERENCE if k in c}}
    return f"external=1&scene={scene}&ease={p['ease']}&k={p['k']}&delay={p['delay']}&gap={p['gap']}"


def capture(b, base: str, scene: str, c: dict, size, score_size, keep_png: bool = False):
    """Every frame of one variant: small frames for scoring, DOM tracks, optionally full PNGs."""
    anim = open_anim(b, PAGE, base, HERE, size, query=query(scene, c))
    n = round(anim.duration * FPS)
    frames, tracks, pngs = [], [], []
    for i in range(n):
        png = anim.shot_png(i / FPS)
        tracks.append(anim.page.evaluate("window.anim.tracks()"))
        frames.append(np.asarray(Image.open(io.BytesIO(png)).convert("RGB").resize(score_size, Image.BOX)))
        if keep_png:
            pngs.append(png)
    errors = anim.errors
    anim.close()
    if errors:
        raise RuntimeError(f"{scene} {c}: page errors {errors[:2]}")
    return np.stack(frames), np.array(tracks, dtype=np.float64), pngs


def encode(pngs: list[bytes], out: Path, args: list[str]) -> None:
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "image2pipe", "-framerate", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-pix_fmt", "yuv420p", *args, str(out)], stdin=subprocess.PIPE)
    for png in pngs:
        ff.stdin.write(png)
    ff.stdin.close()
    if ff.wait() != 0:
        raise RuntimeError(f"ffmpeg failed writing {out}")


def clipped(profile: np.ndarray) -> np.ndarray:
    """Motion profile with spikes capped at 1.5 x the 75th percentile of the frames that move.

    Exploratory: a hard cut is a spike many times larger than any eased motion, and it dominates
    a Pearson correlation. Capping it is the idea behind motiscope's P75-anchored threshold.
    """
    moving = profile[profile > 1e-6]
    return profile if len(moving) == 0 else np.minimum(profile, 1.5 * np.percentile(moving, 75))


def profile_l1(a: np.ndarray, b: np.ndarray) -> float:
    """Exploratory: share of the motion that happens at different moments, 0 (same) to 1 (disjoint)."""
    total = float(a.sum() + b.sum())
    return float(np.abs(a - b).sum() / total) if total > 1e-9 else 0.0


def score(ref: np.ndarray, code: np.ndarray) -> dict:
    """The scores v2ui diff reports, on every frame and on the default stills, plus two probes."""
    n = min(len(ref), len(code))
    ref, code = ref[:n], code[:n]
    diffs = np.array([metrics.mean_abs_diff(ref[i], code[i]) for i in range(n)])
    ssims = np.array([metrics.ssim(ref[i], code[i]) for i in range(n)])
    stills = slice(0, n, STILL_EVERY)
    a, b = metrics.motion_profile(ref), metrics.motion_profile(code)
    lag, lag_corr = metrics.best_lag(a, b, max_lag=FPS // 2)
    return {
        "diff_mean": round(float(diffs.mean()), 3), "diff_max": round(float(diffs.max()), 3),
        "ssim_mean": round(float(ssims.mean()), 4),
        "stills_diff_mean": round(float(diffs[stills].mean()), 3),
        "stills_diff_max": round(float(diffs[stills].max()), 3),
        "timing_corr": round(metrics.profile_correlation(a, b), 4),
        "best_lag": lag, "best_lag_corr": round(lag_corr, 4),
        "clipped_corr": round(metrics.profile_correlation(clipped(a), clipped(b)), 4),
        "profile_l1": round(profile_l1(a, b), 4),
    }


def track_error(ref: np.ndarray, code: np.ndarray) -> dict:
    """True error from the DOM: how far tracked elements are from where they should be, in stage px."""
    dist = np.linalg.norm(ref[..., :2] - code[..., :2], axis=-1)       # frames x elements
    return {"px_mean": round(float(dist.mean()), 2), "px_max": round(float(dist.max()), 2),
            "opacity_mean": round(float(np.abs(ref[..., 2] - code[..., 2]).mean()), 4)}


def main() -> int:
    need("ffmpeg")
    OUT.mkdir(exist_ok=True)
    size = stage_size(PAGE)
    score_size = (SCORE_W, round(SCORE_W * size[1] / size[0]))
    result = {"fps": FPS, "stage": size, "score_size": score_size, "reference": REFERENCE,
              "ceiling": [], "sensitivity": []}
    started = time.time()

    with serve(HERE) as base, browser() as b:
        refs = {}
        for scene in SCENES:
            clean, tracks, pngs = capture(b, base, scene, {}, size, score_size, keep_png=True)
            again, tracks2, _ = capture(b, base, scene, {}, size, score_size)
            result["ceiling"].append({"scene": scene, "source": "same page captured twice",
                                      **score(clean, again), **track_error(tracks, tracks2)})
            videos = {}
            for name, args in DEGRADATIONS.items():
                path = OUT / f"{scene}_{name.split(' (')[0].replace(' ', '_')}.mp4"
                encode(pngs, path, args)
                videos[name] = all_frames(path, score_size)
                result["ceiling"].append({"scene": scene, "source": name, **score(videos[name], clean)})
            refs[scene] = {"clean": clean, "tracks": tracks, "video": videos["h264 crf16 (v2ui render)"],
                           "noisy": videos["temporal noise"]}
            print(f"reference {scene}: {len(clean)} frames, {time.time() - started:.0f} s", flush=True)

        for c in conditions():
            ref = refs[c["scene"]]
            frames, tracks, _ = capture(b, base, c["scene"], c, size, score_size)
            result["sensitivity"].append({
                "scene": c["scene"], "group": c["group"], "label": c["label"],
                "true": track_error(ref["tracks"], tracks),
                "vs_video": score(ref["video"], frames),       # what v2ui diff sees in practice
                "vs_clean": score(ref["clean"], frames),       # no codec in the way
                "vs_noisy": score(ref["noisy"], frames),       # a noisier source
            })
            row = result["sensitivity"][-1]
            print(f"{c['scene']:8s} {c['group']:9s} {c['label']:20s} px {row['true']['px_mean']:7.2f}  "
                  f"diff {row['vs_video']['diff_mean']:6.2f}  corr {row['vs_video']['timing_corr']:.3f}  "
                  f"{time.time() - started:.0f} s", flush=True)

    (HERE / "results.json").write_text(json.dumps(result, indent=1), encoding="utf-8")
    print(f"wrote {HERE / 'results.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
