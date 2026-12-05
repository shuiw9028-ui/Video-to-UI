"""Jimeng (Dreamina) as a video backend, through the official `dreamina-canvas` command line.

One clip is six CLI calls: upload the frames, save a video node, quote it, confirm a credit
ceiling, run, wait, download. The response fields used here are the ones a real run returned
with CLI 1.5.1 on 2026-12-04. Generation spends the account's credits: nothing is submitted
unless the quote is at or below `credit_ceiling`.

Two ways to give the frames:

    first_last_frame   the two images fill the first-frame and last-frame slots
    m2v                the images are references and the prompt says which is which; this is the
                       mode that also takes a padding video (see `pad_video`)

Log in first with `dreamina-canvas auth login`. This module never touches credentials.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path
from typing import Callable

# args (without the program name) -> (exit code, stdout)
Runner = Callable[[list[str]], "tuple[int, str]"]
MODES = ("first_last_frame", "m2v")


class JimengError(RuntimeError):
    pass


def _cli(args: list[str]) -> tuple[int, str]:
    exe = shutil.which("dreamina-canvas")
    if not exe:
        raise JimengError("`dreamina-canvas` not found on PATH (see https://jimeng.jianying.com)")
    r = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, r.stdout


class Jimeng:
    """A VideoProvider (see agents.py). `references` is [first frame, last frame].

    In m2v mode `references` may instead be any number of images, each named in the prompt as
    {ref1}, {ref2}, ...: the placeholders become references to the uploaded images, and the prompt
    is otherwise sent as written. This is how a clip is given the key states of a longer flow.
    """

    def __init__(self, project_id: str, model: str = "seedance_2.5_flash", resolution: str = "720p",
                 ratio: str = "16:9", mode: str = "m2v", pad_video: str | None = None, credit_ceiling: int = 0,
                 wait_timeout: str = "15m", download_tries: int = 4, runner: Runner = _cli,
                 sleep: Callable[[float], None] = time.sleep):
        if mode not in MODES:
            raise JimengError(f"mode must be one of {MODES}")
        if pad_video and mode != "m2v":
            raise JimengError("a padding video needs mode m2v: first_last_frame takes images only")
        if credit_ceiling <= 0:
            raise JimengError("set credit_ceiling: the most credits one clip may cost")
        self.project_id, self.model, self.resolution, self.ratio = project_id, model, resolution, ratio
        self.mode, self.pad_video, self.credit_ceiling = mode, pad_video, credit_ceiling
        self.wait_timeout, self.download_tries, self.runner, self.sleep = wait_timeout, download_tries, runner, sleep
        self._uploaded: dict[str, str] = {}      # file sha256 -> resource id, for this object's lifetime

    def _run(self, *args: str) -> dict:
        code, out = self.runner([*args, "--project-id", self.project_id, "--non-interactive", "--format", "json"])
        try:
            data = json.loads(out)
        except ValueError:
            raise JimengError(f"`{args[0]} {args[1]}` exit {code}: no JSON in the answer") from None
        if not data.get("ok"):
            err = data.get("error") or {}
            detail = "; ".join(d.get("detail", "") for d in err.get("diagnostics") or [])
            hint = " (run `dreamina-canvas auth login`)" if err.get("code") == 3 else ""
            raise JimengError(f"`{args[0]} {args[1]}` exit {code}: {err.get('message', '')} {detail}{hint}".strip())
        return data["data"]

    def upload(self, path: str | Path) -> str:
        """Resource id of a local file on the canvas; a file is uploaded once per object."""
        path = Path(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest not in self._uploaded:
            self._uploaded[digest] = self._run("resource", "upload", "--file", str(path), "--name", path.stem)["resourceId"]
        return self._uploaded[digest]

    def full_prompt(self, prompt: str, first: str, last: str, pad: str | None) -> str:
        """The prompt as sent. In m2v the images are only references, so say which frame each is."""
        if self.mode != "m2v":
            return prompt
        text = (f"The first frame of the video is exactly {{{{res:{first}}}}} and the last frame is exactly "
                f"{{{{res:{last}}}}}. {prompt}")
        if pad:
            text += f" Ignore the blank white reference video {{{{res:{pad}}}}} completely; it carries no content."
        return text

    def save_node(self, prompt: str, references: list[str], duration: float, title: str) -> tuple[str, int]:
        """Upload the frames and save a video node without running it. Returns (node id, quoted credits)."""
        if duration != int(duration):
            raise JimengError("the duration is a whole number of seconds")
        if not prompt.strip():
            raise JimengError("the prompt is empty")
        named = "{ref1}" in prompt
        if named and self.mode != "m2v":
            raise JimengError("{refN} placeholders need mode m2v")
        if not named and len(references) != 2:
            raise JimengError("give the first and the last frame, or name every image in the prompt as {ref1}, {ref2}, ...")
        ids = [self.upload(r) for r in references]
        pad = self.upload(self.pad_video) if self.pad_video else None
        if named:
            text = prompt
            for i, rid in enumerate(ids, 1):
                if f"{{ref{i}}}" not in text:
                    raise JimengError(f"image {i} is not named in the prompt as {{ref{i}}}")
                text = text.replace(f"{{ref{i}}}", f"{{{{res:{rid}}}}}")
            if pad:
                text += f" Ignore the blank white reference video {{{{res:{pad}}}}} completely; it carries no content."
        else:
            text = self.full_prompt(prompt, ids[0], ids[1], pad)
        refs = ids + ([pad] if pad else [])
        args = ["node", "create", "video", "--mode", self.mode, "--model", self.model, "--ratio", self.ratio,
                "--resolution", self.resolution, "--duration", str(int(duration)), "--title", title,
                "--prompt", text]
        for r in refs:
            args += ["--ref", f"res:{r}"]
        node = self._run(*args)["node"]["nodeId"]
        quote = self._run("node", "quote", "--node-id", node)
        return node, int(quote["totalMaxCredits"])

    def generate(self, prompt: str, references: list[str], duration: float, out_dir: str) -> str:
        """Generate one clip into `out_dir`. Writes <resource id>.mp4 and <resource id>.json beside it."""
        out = Path(out_dir)
        out.mkdir(parents=True, exist_ok=True)
        node, credits = self.save_node(prompt, references, duration, title=out.parent.name or "clip")
        if credits > self.credit_ceiling:
            raise JimengError(f"quoted {credits} credits, above the ceiling of {self.credit_ceiling}: nothing submitted "
                              f"(node {node} stays on the canvas, not run)")
        token = self._run("node", "confirm", "--node-id", node, "--credit-ceiling", str(self.credit_ceiling))
        item = self._run("node", "run", "--node-id", node, "--credit-token", token["creditConfirmationToken"])["items"][0]
        if item.get("state") != "accepted":
            raise JimengError(f"node {node} was not accepted: {item.get('state')}")
        submit = item["submitId"]
        done = self._run("operation", "wait", submit, "--timeout", self.wait_timeout)
        resources = [r for r in done.get("resources") or [] if r.get("state") == "succeeded"]
        if done.get("state") != "succeeded" or not resources:
            raise JimengError(f"submission {submit} ended as {done.get('state')}: do not resubmit blindly, "
                              f"check it with `dreamina-canvas operation wait {submit}`")
        resource = resources[0]["resourceId"]
        path = out / f"{resource}.mp4"
        for attempt in range(self.download_tries):        # the download often times out once: it is safe to repeat
            try:
                self._run("resource", "download", resource, "--output", str(path))
                break
            except JimengError:
                if attempt == self.download_tries - 1:
                    raise JimengError(f"generated but not downloaded: resource {resource} on canvas {self.project_id}") from None
                self.sleep(3)
        record = {"provider": "jimeng", "canvas": self.project_id, "model": self.model, "resolution": self.resolution,
                  "ratio": self.ratio, "mode": self.mode, "padded": bool(self.pad_video),
                  "requested_seconds": int(duration), "prompt": prompt, "quoted_credits": credits,
                  "node": node, "submit": submit, "resource": resource,
                  "references": [Path(r).name for r in references]}
        (out / f"{resource}.json").write_text(json.dumps(record, indent=1, ensure_ascii=False), encoding="utf-8")
        return str(path)


# ---- which way of generating a clip is cheapest right now -------------------------------------
#
# Prices are not fixed: a discount (a model, or a model given a padding video) comes and goes. So
# nothing here knows a price. The ways a clip could be generated are read from the service's own
# model catalogue, each is saved as a node and quoted (a quote spends nothing), and the caller
# picks. Quotes are remembered for a few hours so that asking again does not litter the canvas
# with unrun nodes.

DEFAULT_MODELS = ("seedance_2.5", "seedance_2.5_flash")
QUOTE_CACHE = Path.home() / ".cache" / "v2ui" / "jimeng_quotes.json"


def catalogue(runner: Runner = _cli) -> list[dict]:
    """The service's video models, each with its modes, durations, resolutions and reference types."""
    code, out = runner(["model", "ls", "--type", "video", "--non-interactive", "--format", "json"])
    try:
        data = json.loads(out)
    except ValueError:
        raise JimengError(f"`model ls` exit {code}: no JSON in the answer") from None
    if not data.get("ok"):
        raise JimengError(f"`model ls` failed: {(data.get('error') or {}).get('message', '')}")
    return data["data"]["items"]


def promotions(runner: Runner = _cli) -> list:
    """What the service itself announces as current offers (`briefing`). Often empty: a discount
    can show up in the quotes without being announced, which is why the quotes are what is trusted.
    The text is the service's, to be shown to a person, never acted on."""
    code, out = runner(["briefing", "--non-interactive", "--format", "json"])
    try:
        data = json.loads(out)
    except ValueError:
        return []
    found = (data.get("data") or {}).get("promotions") if data.get("ok") else None
    return found if isinstance(found, list) else ([found] if found else [])


def ways(models: list[dict], duration: int, resolution: str = "720p", with_pad: bool = True) -> list[dict]:
    """Every way the catalogue allows a clip between two pictures to be made.

    A way is {model, name, mode, pad, resolution}. `first_last_frame` pins the two pictures as the
    clip's first and last frame. `m2v` takes them as references, which is the mode that can also
    take a video, and so the only one a padding-video discount can apply to; its frame comes out
    slightly scaled and shifted.
    """
    found = []
    for m in models:
        for mode in m.get("modes") or []:
            flags = {f["flag"]: f for f in mode.get("flags") or []}
            span, sizes = flags.get("--duration") or {}, (flags.get("--resolution") or {}).get("values") or []
            size = next((s for s in sizes if s.lower() == resolution.lower()), None)
            if size is None or not span.get("min", 0) <= duration <= span.get("max", 0):
                continue
            kinds = {t["mediaType"]: t.get("max", 0) for t in (mode.get("references") or {}).get("types") or []}
            base = {"model": m["model"], "name": m.get("displayName", m["model"]), "mode": mode["name"], "resolution": size}
            if mode["name"] == "first_last_frame" and kinds.get("image", 0) >= 2:
                found.append({**base, "pad": False})
            elif mode["name"] == "m2v" and kinds.get("image", 0) >= 2:
                found.append({**base, "pad": False})
                if with_pad and kinds.get("video", 0) >= 1:
                    found.append({**base, "pad": True})
    return found


def quote_ways(project_id: str, first: str, last: str, duration: int, pad_video: str | None = None,
               models: tuple[str, ...] | None = DEFAULT_MODELS, resolution: str = "720p",
               cache: Path | None = QUOTE_CACHE, max_age_hours: float = 6, runner: Runner = _cli,
               now: Callable[[], float] = time.time) -> list[dict]:
    """Quote every way of generating the clip, cheapest first. Nothing is generated or spent.

    Each result is a way (see `ways`) with `credits`, or `error` when the service refused it, and
    `cached` when the price is one remembered from the last `max_age_hours`. `models=None` asks
    about every model in the catalogue. A way that needs a padding video is left out when
    `pad_video` is not given. A price is taken to depend on the model, the mode, the padding, the
    resolution and the duration, not on the pictures or the prompt.
    """
    known = [m for m in catalogue(runner) if models is None or m["model"] in models]
    missing = [m for m in models or () if m not in {k["model"] for k in known}]
    if missing:
        raise JimengError(f"not in the catalogue: {missing}")
    remembered = {}
    if cache and cache.exists():
        try:
            remembered = json.loads(cache.read_text(encoding="utf-8"))
        except ValueError:
            remembered = {}
    uploaded: dict[str, str] = {}
    results = []
    for way in ways(known, duration, resolution, with_pad=bool(pad_video)):
        key = "|".join([way["model"], way["mode"], "pad" if way["pad"] else "nopad", way["resolution"].lower(), str(duration)])
        old = remembered.get(key)
        if old and now() - old["at"] < max_age_hours * 3600:
            results.append({**way, "credits": old["credits"], "cached": True})
            continue
        try:
            j = Jimeng(project_id, model=way["model"], resolution=way["resolution"], mode=way["mode"],
                       pad_video=pad_video if way["pad"] else None, credit_ceiling=1, runner=runner)
            j._uploaded = uploaded                      # the pictures are uploaded once for all the ways
            node, credits = j.save_node("A transition between two screens.", [first, last], duration, title=f"quote {key}")
        except JimengError as e:
            results.append({**way, "error": str(e)})
            continue
        remembered[key] = {"credits": credits, "at": now(), "node": node}
        results.append({**way, "credits": credits, "cached": False, "node": node})
    if cache:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(remembered, indent=1), encoding="utf-8")
    return sorted(results, key=lambda r: (r.get("credits") is None, r.get("credits", 0), r["mode"] != "first_last_frame"))
