from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from .assets import index_assets, search_assets
from .rendering import (
    FPS,
    find_scene_assets,
    probe_duration,
    render_2_5d,
    require_media_tools,
    validate_srt_coverage,
)
from .timeline import Scene, keyword_caption, plan_scenes, scene_manifest

ROOT = Path(__file__).resolve().parent.parent
LANGUAGES = {
    "auto", "te", "hi", "ml", "or", "ta", "kn", "bn", "mr", "gu", "pa", "en",
}
MUSIC_SUFFIXES = {".wav", ".mp3", ".m4a", ".aac"}
INDIAN_MUSIC_TAGS = {
    "indian", "indian-cinematic", "devotional", "carnatic", "hindustani",
    "bansuri", "veena", "sitar", "tabla", "mridangam", "santoor", "tanpura",
    "nadaswaram", "shehnai", "dhol", "temple-bell", "shankh",
}


def _select_bgm(
    explicit: str | None,
    asset_root: Path | None,
    disabled: bool,
) -> Path | None:
    if disabled:
        return None
    if explicit:
        track = Path(explicit).expanduser().resolve()
        if not track.is_file():
            raise FileNotFoundError(f"Selected background music not found: {track}")
        return track
    if asset_root:
        manifest_path = asset_root / "asset_manifest.json"
        manifest = {}
        if manifest_path.is_file():
            manifest_doc = json.loads(manifest_path.read_text(encoding="utf-8"))
            manifest_entries = manifest_doc.get("assets", [])
            if not isinstance(manifest_entries, list):
                raise ValueError(f"{manifest_path} must contain an 'assets' list.")
            manifest = {
                item.get("path"): item
                for item in manifest_entries
                if isinstance(item, dict)
            }
        matches = []
        for candidate in asset_root.rglob("*"):
            if not candidate.is_file() or candidate.suffix.lower() not in MUSIC_SUFFIXES:
                continue
            relative = candidate.relative_to(asset_root).as_posix()
            metadata = manifest.get(relative, {})
            declared_tags = metadata.get("tags", [])
            if not isinstance(declared_tags, list) or not all(
                isinstance(tag, str) for tag in declared_tags
            ):
                raise ValueError(f"Music tags for {relative} must be strings.")
            labels = {
                token
                for label in [
                    *candidate.parts, candidate.stem, *declared_tags,
                    str(metadata.get("category", "")),
                ]
                if isinstance(label, str)
                for token in re.findall(r"[a-z0-9]+", label.casefold().replace("_", "-"))
            }
            if labels & INDIAN_MUSIC_TAGS:
                matches.append(candidate)
        if matches:
            return sorted(matches, key=lambda path: path.as_posix().casefold())[0].resolve()
    bundled = ROOT / "assets" / "bgm.wav"
    if not bundled.is_file():
        raise FileNotFoundError(
            "No Indian-tagged local music or bundled instrumental sample was found."
        )
    return bundled


def _resolution(value: str) -> tuple[int, int]:
    try:
        width, height = (int(part) for part in value.lower().split("x", maxsplit=1))
    except (ValueError, TypeError) as error:
        raise argparse.ArgumentTypeError("Use WIDTHxHEIGHT, e.g. 1080x1920.") from error
    if min(width, height) < 360 or max(width, height) > 4096:
        raise argparse.ArgumentTypeError("Resolution dimensions must be between 360 and 4096.")
    if width % 2 or height % 2:
        raise argparse.ArgumentTypeError("H.264 output dimensions must both be even.")
    return width, height


def _script_caption(scene: Scene, mode: str) -> tuple[float, float, str, str]:
    if mode == "none" or not scene.text:
        return scene.start, scene.end, "", ""
    if mode == "keywords":
        headline, subtitle = keyword_caption(scene.text), ""
    else:
        words = scene.text.split()
        headline = " ".join(words[:4]) if len(words) > 5 else scene.text
        subtitle = " ".join(words[4:]) if len(words) > 5 else ""
    return scene.start, scene.end, headline, subtitle


def _sound_cues(scenes: list[Scene], frequency: str) -> list[dict[str, Any]]:
    if frequency == "none":
        return []
    cues = [{"effect": "whoosh", "time": 0.04, "gain_db": -10}]
    if frequency == "scene":
        cues.extend(
            {"effect": "whoosh", "time": scene.start, "gain_db": -12}
            for scene in scenes[1:]
        )
    climax_words = {
        "climax", "reveal", "impact", "విజయం", "మలుపు", "శిఖరం",
        "सफलता", "चरम", "विजय", "வெற்றி",
    }
    for scene in scenes:
        if any(word.casefold() in scene.text.casefold() for word in climax_words):
            cues.append({"effect": "hit", "time": scene.start, "gain_db": -13})
    return cues


def _render_3d(
    project: Path,
    visual_path: Path,
    duration: float,
    resolution: tuple[int, int],
) -> None:
    blender = shutil.which("blender")
    if not blender:
        raise RuntimeError("Genuine 3D mode requires Blender on PATH.")
    project = project.expanduser().resolve()
    if not project.is_file() or project.suffix.lower() != ".blend":
        raise FileNotFoundError(f"Provide a Blender .blend project: {project}")
    width, height = resolution
    frames = max(1, round(duration * FPS))
    with tempfile.TemporaryDirectory(prefix="visq-blender-") as temporary:
        folder = Path(temporary)
        setup = folder / "render_setup.py"
        setup.write_text(
            "import bpy, sys\n"
            "args = sys.argv[sys.argv.index('--') + 1:]\n"
            "folder, width, height, frames = args[0], int(args[1]), int(args[2]), int(args[3])\n"
            "scene = bpy.context.scene\n"
            "scene.render.engine = 'BLENDER_EEVEE_NEXT' if bpy.app.version >= (4, 2, 0) "
            "else 'BLENDER_EEVEE'\n"
            "scene.render.resolution_x, scene.render.resolution_y = width, height\n"
            "scene.render.resolution_percentage = 100\n"
            "scene.render.fps, scene.render.fps_base = 30, 1.0\n"
            "scene.frame_start, scene.frame_end = 1, frames\n"
            "scene.render.image_settings.file_format = 'PNG'\n"
            "scene.render.filepath = folder + '/frame-'\n"
            "bpy.ops.render.render(animation=True)\n",
            encoding="utf-8",
        )
        subprocess.run(
            [
                blender, "--background", "--disable-autoexec", str(project),
                "--python-exit-code", "1", "--python", str(setup), "--",
                str(folder), str(width), str(height), str(frames),
            ],
            check=True,
        )
        subprocess.run(
            [
                "ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
                "-framerate", str(FPS), "-i", str(folder / "frame-%04d.png"),
                "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
                "-crf", "18", "-pix_fmt", "yuv420p", "-an", str(visual_path),
            ],
            check=True,
        )


def _verify_export(path: Path, voice_duration: float, resolution: tuple[int, int]) -> None:
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_streams", "-show_format",
            "-of", "json", str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    data = json.loads(result.stdout)
    video = next((stream for stream in data["streams"] if stream["codec_type"] == "video"), None)
    audio = next((stream for stream in data["streams"] if stream["codec_type"] == "audio"), None)
    if video is None or audio is None:
        raise RuntimeError("Export validation failed: MP4 must contain video and original voice audio.")
    if (int(video["width"]), int(video["height"])) != resolution:
        raise RuntimeError("Export validation failed: video resolution does not match the request.")
    if video.get("codec_name") != "h264" or audio.get("codec_name") != "aac":
        raise RuntimeError("Export validation failed: expected H.264 video and AAC audio.")
    if int(audio.get("sample_rate", 0)) != 48000:
        raise RuntimeError("Export validation failed: audio sample rate must be 48 kHz.")
    try:
        numerator, denominator = video["avg_frame_rate"].split("/")
        frame_rate = int(numerator) / int(denominator)
    except (KeyError, ValueError, ZeroDivisionError) as error:
        raise RuntimeError("Export validation failed: unreadable video frame rate.") from error
    if abs(frame_rate - FPS) > 0.01:
        raise RuntimeError("Export validation failed: video frame rate must be 30 FPS.")
    if "mp4" not in data["format"].get("format_name", ""):
        raise RuntimeError("Export validation failed: output container is not MP4.")
    actual_duration = float(data["format"]["duration"])
    if abs(actual_duration - voice_duration) > 1 / FPS + 0.02:
        raise RuntimeError(
            f"Export duration {actual_duration:.3f}s does not match voice "
            f"duration {voice_duration:.3f}s within one frame."
        )


def produce(args: argparse.Namespace) -> Path:
    require_media_tools()
    voice = Path(args.voice).expanduser().resolve()
    if not voice.is_file():
        raise FileNotFoundError(f"Original human-recorded voice-over not found: {voice}")
    from render import info, run as render

    if not any(stream.get("codec_type") == "audio" for stream in info(voice)["streams"]):
        raise ValueError("The supplied voice-over file contains no audio stream.")
    duration = probe_duration(voice)
    scenes = plan_scenes(args.script, duration)
    if Path(args.script).suffix.lower() == ".srt":
        validate_srt_coverage(scenes, duration)

    mode = args.mode
    source_video = Path(args.source_video).expanduser().resolve() if args.source_video else None
    asset_root = Path(args.assets).expanduser().resolve() if args.assets else None
    blender_project = Path(args.blender_project).expanduser().resolve() if args.blender_project else None
    if sum((source_video is not None, asset_root is not None, blender_project is not None)) != 1:
        raise ValueError("Choose exactly one visual source: --assets, --source-video, or --blender-project.")
    if mode == "3d" and not blender_project:
        raise ValueError("--mode 3d requires --blender-project with a real Blender scene.")
    if mode == "2.5d" and blender_project:
        raise ValueError("A Blender project requires --mode 3d.")
    if mode == "3d" and source_video:
        raise ValueError("For a pre-rendered source video, use --mode 2.5d.")
    if args.caption_layer == "behind" and source_video:
        raise ValueError(
            "Text-behind-subject requires a transparent foreground asset layer; "
            "use scene layers under --assets."
        )

    output = Path(args.output).expanduser() if args.output else (
        ROOT / "output" / datetime.now().strftime("VISQ-V3-%Y%m%d-%H%M%S.mp4")
    )
    if output.suffix.lower() != ".mp4":
        raise ValueError("Final output path must use the .mp4 extension.")
    if not output.is_absolute():
        output = ROOT / output
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    resolution = args.resolution
    cues = _sound_cues(scenes, args.whoosh_frequency)
    fx_paths = {
        "whoosh": ROOT / "assets" / "whoosh.wav",
        "hit": ROOT / "assets" / "hit.wav",
    }
    for cue in cues:
        if not fx_paths[cue["effect"]].is_file():
            raise FileNotFoundError(f"Bundled sound effect is missing: {fx_paths[cue['effect']]}")

    with tempfile.TemporaryDirectory(prefix="visq-production-") as temporary:
        folder = Path(temporary)
        visual = folder / "visuals.mp4"
        if asset_root:
            if mode != "2.5d":
                raise ValueError("Image/layer scene assets currently require --mode 2.5d.")
            layers = find_scene_assets(asset_root, len(scenes))
            visual = render_2_5d(
                scenes, layers, visual, resolution, args.captions,
                args.caption_layer, args.caption_position, args.font,
            )
            title_rows = []
        elif blender_project:
            if args.captions != "none":
                raise ValueError(
                    "3D caption composition is not yet integrated. Use --captions none "
                    "or render captions with the source-video workflow."
                )
            _render_3d(blender_project, visual, duration, resolution)
            title_rows = []
        else:
            if not source_video or not source_video.is_file():
                raise FileNotFoundError(f"Source video not found: {source_video}")
            source_duration = probe_duration(source_video)
            if source_duration + 1 / FPS < duration:
                raise ValueError(
                    "Source video is shorter than the original voice-over. Add enough "
                    "user-provided footage; footage is not silently repeated."
                )
            visual = source_video
            title_rows = [
                [
                    scene.start, scene.end, args.caption_position,
                    *_script_caption(scene, args.captions)[2:],
                ]
                for scene in scenes
                if args.captions != "none"
            ]

        bgm = _select_bgm(args.bgm, asset_root, args.no_bgm)
        config = {
            "video": str(visual),
            "voice": str(voice),
            "bgm": str(bgm) if bgm else None,
            "gain": args.bgm_gain,
            "size": f"{resolution[0]}x{resolution[1]}",
            "fit": "preserve",
            "font": args.font,
            "source_audio": False,
            "effects": bool(cues),
            "whoosh": str(fx_paths["whoosh"]),
            "hit": str(fx_paths["hit"]),
            "fx_cues": cues,
            "duration": duration,
            "titles": title_rows,
            "output": str(output),
        }
        rendered = Path(render(config))
    _verify_export(rendered, duration, resolution)
    manifest = output.with_suffix(".timeline.json")
    manifest.write_text(
        json.dumps(
            {
                "language": args.language,
                "mode": mode,
                "voice_over": str(voice),
                "voice_duration": duration,
                "timing": "supplied SRT cues" if Path(args.script).suffix.lower() == ".srt"
                else "script word-count estimate; review against the recording",
                "scenes": scene_manifest(scenes),
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )
    return rendered


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="visq_produce.py",
        description="Local VISQ production using an original human-recorded voice-over.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    produce_parser = subparsers.add_parser(
        "produce", help="Create a voice-synchronized MP4 from scenes, footage or Blender."
    )
    produce_parser.add_argument("--script", required=True, help="UTF-8 script or timed SRT file.")
    produce_parser.add_argument("--voice", required=True, help="Original human-recorded audio file.")
    visuals = produce_parser.add_mutually_exclusive_group(required=True)
    visuals.add_argument("--assets", help="Folder containing explicit scene images/layers.")
    visuals.add_argument("--source-video", help="Existing edited/user-provided video.")
    visuals.add_argument("--blender-project", help="Existing Blender .blend scene for genuine 3D.")
    produce_parser.add_argument("--language", choices=sorted(LANGUAGES), default="auto")
    produce_parser.add_argument("--resolution", type=_resolution, default=(1080, 1920))
    produce_parser.add_argument("--mode", choices=("2.5d", "3d"), default="2.5d")
    produce_parser.add_argument("--captions", choices=("keywords", "full", "none"), default="keywords")
    produce_parser.add_argument("--caption-layer", choices=("front", "behind"), default="front")
    produce_parser.add_argument("--caption-position", choices=("top", "middle", "bottom"), default="bottom")
    produce_parser.add_argument("--font", default="SreeKrushnadevaraya")
    music = produce_parser.add_mutually_exclusive_group()
    music.add_argument("--bgm", help="Optional user-provided licensed instrumental track.")
    music.add_argument("--no-bgm", action="store_true", help="Disable background music.")
    produce_parser.add_argument("--bgm-gain", type=float, default=-20)
    produce_parser.add_argument("--whoosh-frequency", choices=("none", "opening", "scene"), default="scene")
    produce_parser.add_argument("--output", help="Final MP4 path; local to this machine.")
    produce_parser.set_defaults(handler=produce_parser)

    index_parser = subparsers.add_parser(
        "index-assets", help="Build a local inventory with formats, hashes and license metadata."
    )
    index_parser.add_argument("folder")
    index_parser.add_argument("--output", default="asset-index.json")
    index_parser.set_defaults(handler="index")

    search_parser = subparsers.add_parser(
        "search-assets", help="Search a saved local asset inventory."
    )
    search_parser.add_argument("index")
    search_parser.add_argument("query")
    search_parser.set_defaults(handler="search")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.handler == "index":
            index = index_assets(args.folder)
            Path(args.output).write_text(
                json.dumps(index, ensure_ascii=False, indent=2), encoding="utf-8"
            )
            print(f"Indexed {index['indexed_count']} local assets: {args.output}")
        elif args.handler == "search":
            index = json.loads(Path(args.index).read_text(encoding="utf-8"))
            print(json.dumps(search_assets(index, args.query), ensure_ascii=False, indent=2))
        else:
            os.chdir(ROOT)
            result = produce(args)
            print(result)
    except (FileNotFoundError, RuntimeError, ValueError, subprocess.CalledProcessError) as error:
        print(f"VISQ production failed: {error}", file=sys.stderr)
        return 1
    return 0
