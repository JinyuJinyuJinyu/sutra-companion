"""ASR contract shared between the ASR front-end (st3) and the tracker (st1).

See docs/DESIGN.md section 2. Keep `AsrEvent` and `AsrEngine` stable: the tracker codes
against them, and data/asr_out/*.jsonl files are serialised `AsrEvent`s (one JSON object per line).
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from typing import Any, Iterable, Iterator, Protocol, runtime_checkable

import numpy as np

SAMPLE_RATE = 16000  # every audio chunk in the pipeline is 16 kHz mono float32 in [-1, 1]


@dataclass
class AsrEvent:
    text: str            # recognised hanzi (or pinyin syllables separated by spaces)
    t_start: float       # seconds from stream start
    t_end: float
    is_final: bool       # the tracker consumes only finals; partials are for display/latency only
    tokens: list[tuple[str, float]] | None = None   # optional per-char (char, time)
    # optional frame posteriors (acoustic tracker): {"t0": s, "dt": s, "f": [[p_blank, [[syl, p], ...]], ...]}
    post: dict[str, Any] | None = None

    # ---- (de)serialisation helpers: one event per JSONL line --------------------------------
    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if self.post is None:
            d.pop("post")
        if self.tokens is not None:
            d["tokens"] = [[c, round(float(t), 3)] for c, t in self.tokens]
        d["t_start"] = round(float(self.t_start), 3)
        d["t_end"] = round(float(self.t_end), 3)
        return d

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> "AsrEvent":
        toks = d.get("tokens")
        return cls(
            text=d["text"],
            t_start=float(d["t_start"]),
            t_end=float(d["t_end"]),
            is_final=bool(d["is_final"]),
            tokens=[(str(c), float(t)) for c, t in toks] if toks is not None else None,
            post=d.get("post"),
        )

    @classmethod
    def from_json(cls, line: str) -> "AsrEvent":
        return cls.from_dict(json.loads(line))


@runtime_checkable
class AsrEngine(Protocol):
    def stream(self, audio: Iterator[np.ndarray]) -> Iterator[AsrEvent]: ...   # 16 kHz mono float32 chunks


def read_jsonl(path: str) -> list[AsrEvent]:
    """Load an event stream dumped by tools/asr_run.py (data/asr_out/<rec>.<engine>.jsonl)."""
    with open(path, encoding="utf-8") as f:
        return [AsrEvent.from_json(ln) for ln in f if ln.strip()]


def write_jsonl(path: str, events: Iterable[AsrEvent]) -> None:
    with open(path, "w", encoding="utf-8") as f:
        for ev in events:
            f.write(ev.to_json() + "\n")
