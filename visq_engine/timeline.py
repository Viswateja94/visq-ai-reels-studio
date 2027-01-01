from __future__ import annotations

import re
import unicodedata
from dataclasses import asdict, dataclass
from pathlib import Path

SENTENCE_RE = re.compile(r"(?<=[.!?।॥؟])\s+|\n+")
SRT_TIME_RE = re.compile(
    r"(?P<start>\d{2}:\d{2}:\d{2}[,.]\d{3})\s*-->\s*"
    r"(?P<end>\d{2}:\d{2}:\d{2}[,.]\d{3})"
)


@dataclass(frozen=True)
class Scene:
    index: int
    text: str
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


def _tokens(text: str) -> list[str]:
    words: list[str] = []
    current: list[str] = []
    for character in text:
        if unicodedata.category(character)[0] in ("L", "M", "N"):
            current.append(character)
        elif current:
            words.append("".join(current))
            current.clear()
    if current:
        words.append("".join(current))
    return words


def _seconds(timestamp: str) -> float:
    hours, minutes, remainder = timestamp.replace(",", ".").split(":")
    return int(hours) * 3600 + int(minutes) * 60 + float(remainder)


def _srt_scenes(text: str, duration: float) -> list[Scene]:
    scenes: list[Scene] = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = block.splitlines()
        time_index = next(
            (index for index, line in enumerate(lines) if SRT_TIME_RE.search(line)),
            None,
        )
        if time_index is None:
            continue
        match = SRT_TIME_RE.search(lines[time_index])
        assert match is not None
        start = _seconds(match.group("start"))
        end = _seconds(match.group("end"))
        caption = " ".join(line.strip() for line in lines[time_index + 1:] if line.strip())
        caption = re.sub(r"</?[^>]+>", "", caption)
        if not caption or end <= start or start < 0 or end > duration + 1 / 30:
            raise ValueError(f"Invalid or out-of-range subtitle cue: {block[:80]}")
        if scenes and start < scenes[-1].end:
            raise ValueError("Subtitle cues must be in chronological, non-overlapping order.")
        scenes.append(Scene(len(scenes) + 1, caption, start, min(end, duration)))
    if not scenes:
        raise ValueError("The SRT file contains no valid timed caption cues.")
    return scenes


def plan_scenes(script: str | Path, duration: float, fps: int = 30) -> list[Scene]:
    """Create a frame-aligned scene plan; timed SRT cues retain their supplied timing."""
    path = Path(script)
    text = path.read_text(encoding="utf-8-sig") if path.is_file() else str(script)
    if duration <= 0 or fps <= 0:
        raise ValueError("Voice duration and frame rate must be positive.")
    if path.suffix.lower() == ".srt":
        return _srt_scenes(text, duration)

    blocks = [part.strip() for part in SENTENCE_RE.split(text) if part.strip()]
    if not blocks:
        raise ValueError("The script contains no speakable text.")
    if len(blocks) > round(duration * fps):
        raise ValueError("The script has more scenes than available output frames.")
    weights = [max(1, len(_tokens(part))) for part in blocks]
    frame_count = round(duration * fps)
    weight_total = sum(weights)
    scenes: list[Scene] = []
    consumed_weight = 0
    previous_frame = 0
    for index, (caption, weight) in enumerate(zip(blocks, weights), start=1):
        consumed_weight += weight
        end_frame = (
            frame_count
            if index == len(blocks)
            else round(frame_count * consumed_weight / weight_total)
        )
        end_frame = max(previous_frame + 1, end_frame)
        scenes.append(Scene(index, caption, previous_frame / fps, end_frame / fps))
        previous_frame = end_frame
    return scenes


def keyword_caption(text: str, limit: int = 3) -> str:
    """Select prominent script words without translating or altering the recording."""
    words = _tokens(text)
    if not words:
        return ""
    selected = {word.casefold() for word in sorted(words, key=len, reverse=True)[:limit]}
    result = [word for word in words if word.casefold() in selected]
    return " · ".join(result[:limit])


def scene_manifest(scenes: list[Scene]) -> list[dict[str, float | int | str]]:
    return [asdict(scene) | {"duration": scene.duration} for scene in scenes]
