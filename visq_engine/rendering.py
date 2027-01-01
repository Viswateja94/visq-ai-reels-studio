from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from .assets import REGISTRY
from .timeline import Scene, keyword_caption

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
FPS = 30


def require_media_tools() -> None:
    missing = [name for name in ("ffmpeg", "ffprobe") if not shutil.which(name)]
    if missing:
        raise RuntimeError("Install FFmpeg and ffprobe and add them to PATH.")


def probe_duration(path: str | Path) -> float:
    require_media_tools()
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1", str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        duration = float(result.stdout.strip())
    except ValueError as error:
        raise ValueError(f"Unable to read media duration: {path}") from error
    if duration <= 0:
        raise ValueError(f"Media has no usable duration: {path}")
    return duration


def _find_image(folder: Path, stem: str) -> Path | None:
    for suffix in IMAGE_SUFFIXES:
        path = folder / f"{stem}{suffix}"
        if path.is_file():
            return path
    return None


def find_scene_assets(root: str | Path, scene_count: int) -> list[dict[str, Path | None]]:
    asset_root = Path(root).expanduser().resolve()
    if not asset_root.is_dir():
        raise FileNotFoundError(f"Asset folder does not exist: {asset_root}")
    layout = REGISTRY["scene_layout"]
    scene_root = asset_root / layout["root"]
    records: list[dict[str, Path | None]] = []
    for number in range(1, scene_count + 1):
        directory = next(
            (
                candidate for name in (
                    f"scene-{number:03d}", f"scene_{number:03d}",
                    f"scene-{number}", f"scene_{number}", str(number),
                )
                if (candidate := scene_root / name).is_dir()
            ),
            None,
        )
        if directory:
            background = (
                _find_image(directory, "background")
                or _find_image(directory, "image")
                or _find_image(directory, "still")
            )
            midground = _find_image(directory, "midground")
            foreground = _find_image(directory, "foreground")
        else:
            flat = next(
                (
                    candidate for name in (
                        f"scene-{number:03d}", f"scene_{number:03d}",
                        f"scene-{number}", f"scene_{number}",
                    )
                    if (candidate := next(
                        (asset_root / f"{name}{suffix}" for suffix in IMAGE_SUFFIXES
                         if (asset_root / f"{name}{suffix}").is_file()),
                        None,
                    ))
                ),
                None,
            )
            background = flat
            midground = foreground = None
        if not background:
            raise FileNotFoundError(
                f"Missing scene {number} background. Add "
                f"scenes/scene-{number:03d}/background.png or "
                f"scenes/scene-{number:03d}.png. Assets are never substituted automatically."
            )
        records.append({
            "background": background,
            "midground": midground,
            "foreground": foreground,
        })
    return records


def _has_alpha(path: Path) -> bool:
    from PIL import Image

    with Image.open(path) as image:
        return image.mode in ("RGBA", "LA") or "transparency" in image.info


def _caption_text(scene: Scene, mode: str) -> tuple[str, str]:
    if mode == "none" or not scene.text:
        return "", ""
    if mode == "keywords":
        return keyword_caption(scene.text), ""
    if mode != "full":
        raise ValueError(f"Unsupported caption mode: {mode}")
    words = scene.text.split()
    if len(words) > 5:
        return " ".join(words[:4]), " ".join(words[4:])
    return scene.text, ""


def _caption_y(position: str, height: int) -> str:
    if position == "top":
        return "H*0.14"
    if position == "middle":
        return "(H-h)/2"
    return "H-h-H*0.12"


def _run_scene(
    scene: Scene,
    assets: dict[str, Path | None],
    output: Path,
    width: int,
    height: int,
    caption: tuple[str, str],
    caption_layer: str,
    caption_position: str,
    font: str,
) -> None:
    from titles import title

    duration_frames = max(1, round(scene.end * FPS) - round(scene.start * FPS))
    duration = duration_frames / FPS
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y"]
    input_index: dict[str, int] = {}
    ordered = ["background", "midground"]
    if caption[0] and caption_layer == "behind":
        ordered.append("caption")
    ordered.extend(["foreground"])
    if caption[0] and caption_layer == "front":
        ordered.append("caption")

    caption_path = output.with_suffix(".caption.png")
    if caption[0]:
        title(caption[0], caption[1], width, height, caption_path, font)

    for name in ordered:
        path = caption_path if name == "caption" else assets.get(name)
        if path is None:
            continue
        input_index[name] = len(input_index)
        command.extend(["-loop", "1", "-framerate", str(FPS), "-i", str(path)])

    background_scale_w = int(width * 1.15) // 2 * 2
    background_scale_h = int(height * 1.15) // 2 * 2
    graph = [
        f"[{input_index['background']}:v]scale={background_scale_w}:{background_scale_h}:"
        f"force_original_aspect_ratio=increase,crop={background_scale_w}:{background_scale_h},"
        f"zoompan=z='1+0.045*on/{duration_frames}':"
        f"x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={width}x{height}:fps={FPS},"
        f"eq=contrast=1.06:saturation=1.08,setsar=1[base]"
    ]
    current = "base"
    output_index = 0
    for name in ordered[1:]:
        if name not in input_index:
            continue
        if name == "caption":
            graph.append(
                f"[{input_index[name]}:v]format=rgba,fade=t=in:d=0.18:alpha=1[caption{output_index}]"
            )
            layer = f"caption{output_index}"
            y = _caption_y(caption_position, height)
        else:
            graph.append(
                f"[{input_index[name]}:v]scale={width}:{height}:"
                f"force_original_aspect_ratio=decrease,"
                f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=black@0,"
                f"format=rgba[layer{output_index}]"
            )
            layer = f"layer{output_index}"
            drift = 14 if name == "foreground" else -9
            y = f"(H-h)/2+2*sin(2*PI*t/{max(duration, 0.1):.5f})"
        output_label = f"composite{output_index}"
        graph.append(
            f"[{current}][{layer}]overlay=x='(W-w)/2+{drift if name != 'caption' else 0}*"
            f"sin(2*PI*t/{max(duration, 0.1):.5f})':y='{y}':"
            f"shortest=1:eof_action=pass[{output_label}]"
        )
        current = output_label
        output_index += 1

    command.extend([
        "-filter_complex", ";".join(graph), "-map", f"[{current}]",
        "-frames:v", str(duration_frames), "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-an", str(output),
    ])
    subprocess.run(command, check=True)
    caption_path.unlink(missing_ok=True)


def render_2_5d(
    scenes: list[Scene],
    assets: list[dict[str, Path | None]],
    output: str | Path,
    resolution: tuple[int, int],
    caption_mode: str,
    caption_layer: str,
    caption_position: str,
    font: str,
) -> Path:
    require_media_tools()
    if len(scenes) != len(assets):
        raise ValueError("Every scene needs its own explicitly selected visual asset.")
    if caption_layer not in ("front", "behind"):
        raise ValueError("Caption layer must be 'front' or 'behind'.")
    if caption_layer == "behind":
        for scene, layers in zip(scenes, assets):
            foreground = layers.get("foreground")
            if caption_mode != "none" and scene.text and (
                foreground is None or not _has_alpha(foreground)
            ):
                raise ValueError(
                    "Text-behind-subject needs a transparent foreground.png in every "
                    "captioned scene. Segmentation is never fabricated."
                )

    target = Path(output).resolve()
    width, height = resolution
    if min(width, height) < 360 or max(width, height) > 4096:
        raise ValueError("Resolution dimensions must be between 360 and 4096 pixels.")
    if width % 2 or height % 2:
        raise ValueError("Resolution dimensions must be even for H.264 export.")
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="visq-2p5d-") as temporary:
        folder = Path(temporary)
        clips: list[Path] = []
        for scene, layer_assets in zip(scenes, assets):
            clip = folder / f"scene-{scene.index:04d}.mp4"
            _run_scene(
                scene, layer_assets, clip, width, height,
                _caption_text(scene, caption_mode), caption_layer,
                caption_position, font,
            )
            clips.append(clip)
        manifest = folder / "clips.txt"
        manifest.write_text(
            "".join(
                "file '" + str(clip).replace("'", "'\\''") + "'\n"
                for clip in clips
            ),
            encoding="utf-8",
        )
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-f", "concat", "-safe", "0", "-i", str(manifest),
                "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "18", "-pix_fmt", "yuv420p", str(target),
            ],
            check=True,
        )
    return target


def validate_srt_coverage(scenes: list[Scene], duration: float, fps: int = FPS) -> None:
    if not scenes or scenes[0].start > 1 / fps or duration - scenes[-1].end > 1 / fps:
        raise ValueError(
            "Timed caption files must cover the complete voice-over for scene rendering; "
            "use a plain script for automatically distributed scenes."
        )
    for current, following in zip(scenes, scenes[1:]):
        if following.start - current.end > 1 / fps:
            raise ValueError(
                "Timed caption gaps need separate scene visuals; fill them with timed "
                "captions or use a plain script for this production stage."
            )
