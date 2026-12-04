"""GSAP's named eases in numpy, so measured motion can be fitted to them.

Each ease maps progress p in [0, 1] to a value that starts at 0 and ends at 1. The formulas
follow gsap-core.js 3.12; tests/test_browser.py checks them against GSAP itself.
"""
from __future__ import annotations

import math
import re
from typing import Callable

import numpy as np

Ease = Callable[[np.ndarray], np.ndarray]


def _in_out(ease_in: Ease) -> Ease:
    return lambda p: np.where(p < 0.5, ease_in(np.minimum(p * 2, 1)) / 2,
                              1 - ease_in(np.clip((1 - p) * 2, 0, 1)) / 2)


def _out(ease_in: Ease) -> Ease:
    return lambda p: 1 - ease_in(1 - p)


def _in_out_from_out(ease_out: Ease) -> Ease:
    return lambda p: np.where(p < 0.5, (1 - ease_out(np.clip(1 - p * 2, 0, 1))) / 2,
                              0.5 + ease_out(np.clip((p - 0.5) * 2, 0, 1)) / 2)


def _family(ease_in: Ease) -> dict[str, Ease]:
    return {"in": ease_in, "out": _out(ease_in), "inOut": _in_out(ease_in)}


def _back(overshoot: float) -> dict[str, Ease]:
    def out(p):
        q = p - 1
        return np.where(p > 0, q * q * ((overshoot + 1) * q + overshoot) + 1, 0.0)
    return {"out": out, "in": _out(out), "inOut": _in_out_from_out(out)}


def _elastic(kind: str, amplitude: float = 1.0, period: float | None = None) -> Ease:
    p1 = amplitude if amplitude >= 1 else 1.0
    p2 = (period or (0.3 if kind != "inOut" else 0.45)) / (amplitude if amplitude < 1 else 1.0)
    p3 = p2 / (2 * math.pi) * math.asin(1 / p1)
    k = 2 * math.pi / p2

    def out(p):
        return np.where(p >= 1, 1.0, p1 * 2.0 ** (-10 * p) * np.sin((p - p3) * k) + 1)
    return {"out": out, "in": _out(out), "inOut": _in_out_from_out(out)}[kind]


def _bounce_out(p):
    n1, n2 = 7.5625, 1 / 2.75
    return np.where(p < n2, n1 * p * p,
           np.where(p < 0.7272727272, n1 * (p - 1.5 / 2.75) ** 2 + 0.75,
           np.where(p < 0.9090909090, n1 * (p - 2.25 / 2.75) ** 2 + 0.9375,
                    n1 * (p - 2.625 / 2.75) ** 2 + 0.984375)))


_FAMILIES: dict[str, dict[str, Ease]] = {
    **{f"power{n}": _family(lambda p, n=n: p ** (n + 1)) for n in (1, 2, 3, 4)},
    "sine": _family(lambda p: np.where(p >= 1, 1.0, 1 - np.cos(p * math.pi / 2))),
    "expo": _family(lambda p: np.where(p > 0, 2.0 ** (10 * (p - 1)), 0.0)),
    "circ": _family(lambda p: 1 - np.sqrt(np.clip(1 - p * p, 0, 1))),
    "bounce": {"out": _bounce_out, "in": _out(_bounce_out),
               "inOut": lambda p: np.where(p < 0.5, (1 - _bounce_out(1 - p * 2)) / 2,
                                           _bounce_out(p * 2 - 1) / 2 + 0.5)},
}
_NAME = re.compile(r"^(\w+)(?:\.(in|out|inOut))?(?:\(([\d.,\s-]+)\))?$")


def ease(name: str) -> Ease:
    """The ease function for a GSAP ease name such as "power2.out", "back.out(2.5)" or "none"."""
    m = _NAME.match(name.strip())
    if not m:
        raise ValueError(f"cannot parse ease {name!r}")
    family, kind, args = m.group(1), m.group(2) or "out", m.group(3)
    params = [float(a) for a in args.split(",")] if args else []
    if family in ("none", "linear"):
        return lambda p: np.asarray(p, dtype=float)
    if family == "back":
        return _back(*params[:1] or [1.70158])[kind]
    if family == "elastic":
        return _elastic(kind, *params[:2])
    if family in _FAMILIES and not params:
        return _FAMILIES[family][kind]
    raise ValueError(f"unknown ease {name!r}")


def evaluate(name: str, p) -> np.ndarray:
    """Ease `name` at progress p, with p clamped to [0, 1]."""
    return np.asarray(ease(name)(np.clip(np.asarray(p, dtype=float), 0.0, 1.0)), dtype=float)


# The eases tried when fitting, simplest first. When two fit about equally well the earlier wins.
CANDIDATES: list[str] = (
    ["none"]
    + [f"{f}.{k}" for f in ("power1", "sine", "power2", "power3", "power4", "expo", "circ")
       for k in ("out", "in", "inOut")]
    + ["back.out", "back.in", "back.inOut"]
    + [f"back.{k}({s})" for s in (1, 1.4, 2, 2.5, 3, 4) for k in ("out", "in")]
    + ["bounce.out", "bounce.in"]
    + [f"elastic.out({a},{p})" for a in (1, 1.2) for p in (0.3, 0.4, 0.5, 0.75)]
)
