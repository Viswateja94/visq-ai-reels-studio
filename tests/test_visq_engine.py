import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from visq_engine.production import _verify_export
from visq_engine.assets import index_assets, search_assets
from visq_engine.production import _resolution, _select_bgm, build_parser
from visq_engine.rendering import find_scene_assets, render_2_5d, validate_srt_coverage
from visq_engine.timeline import keyword_caption, plan_scenes


class TimelineTests(unittest.TestCase):
    def test_plain_script_is_split_and_frame_aligned(self):
        with tempfile.TemporaryDirectory() as temporary:
            script = Path(temporary) / "story.txt"
            script.write_text("విజయం మనదే. The journey begins!", encoding="utf-8")
            scenes = plan_scenes(script, 6.0)

        self.assertEqual(len(scenes), 2)
        self.assertEqual(scenes[0].start, 0)
        self.assertEqual(round(scenes[-1].end * 30), 180)
        self.assertEqual(keyword_caption("దేవాలయంలో విజయ ఘంట"), "దేవాలయంలో · విజయ · ఘంట")

    def test_timed_srt_preserves_supplied_boundaries(self):
        with tempfile.TemporaryDirectory() as temporary:
            subtitle = Path(temporary) / "script.srt"
            subtitle.write_text(
                "1\n00:00:00,000 --> 00:00:02,000\nFirst line\n\n"
                "2\n00:00:02,000 --> 00:00:04,000\nSecond line\n",
                encoding="utf-8",
            )
            scenes = plan_scenes(subtitle, 4.0)

        self.assertEqual([(scene.start, scene.end) for scene in scenes], [(0, 2), (2, 4)])
        validate_srt_coverage(scenes, 4.0)

    def test_timed_srt_rejects_overlap_and_out_of_range_cues(self):
        with tempfile.TemporaryDirectory() as temporary:
            subtitle = Path(temporary) / "overlap.srt"
            subtitle.write_text(
                "1\n00:00:00,000 --> 00:00:03,000\nOne\n\n"
                "2\n00:00:02,000 --> 00:00:04,000\nTwo\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "non-overlapping"):
                plan_scenes(subtitle, 4.0)


class AssetTests(unittest.TestCase):
    def test_index_tracks_license_duplicate_and_search(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / "Temple-Bell.wav").write_bytes(b"licensed-audio")
            (root / "copy.wav").write_bytes(b"licensed-audio")
            (root / "asset_manifest.json").write_text(
                json.dumps({
                    "assets": [{
                        "path": "Temple-Bell.wav",
                        "license": "CC-BY-4.0",
                        "source": "https://example.invalid/source",
                        "category": "sound-effects",
                    }]
                }),
                encoding="utf-8",
            )
            inventory = index_assets(root)

        self.assertEqual(inventory["indexed_count"], 2)
        by_path = {asset["path"]: asset for asset in inventory["assets"]}
        self.assertEqual(by_path["copy.wav"]["license"], "unspecified")
        licensed = by_path["Temple-Bell.wav"]
        self.assertEqual(licensed["license"], "CC-BY-4.0")
        self.assertTrue(any(asset["duplicate_of"] for asset in inventory["assets"]))
        self.assertEqual(search_assets(inventory, "temple-bell")[0]["path"], "Temple-Bell.wav")

    def test_scene_lookup_requires_explicit_per_scene_visuals(self):
        with tempfile.TemporaryDirectory() as temporary:
            folder = Path(temporary) / "scenes" / "scene-001"
            folder.mkdir(parents=True)
            (folder / "background.png").write_bytes(b"image")
            scenes = find_scene_assets(temporary, 1)
            self.assertEqual(scenes[0]["background"], folder / "background.png")
            with self.assertRaisesRegex(FileNotFoundError, "Missing scene 2"):
                find_scene_assets(temporary, 2)

    def test_default_music_prefers_manifest_tagged_indian_track(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            music = root / "music"
            music.mkdir()
            track = music / "theme.wav"
            track.write_bytes(b"provided-audio")
            (root / "asset_manifest.json").write_text(
                json.dumps({
                    "assets": [{
                        "path": "music/theme.wav",
                        "category": "audio-music",
                        "tags": ["indian-cinematic", "flute"],
                        "license": "owner-provided",
                    }]
                }),
                encoding="utf-8",
            )
            self.assertEqual(_select_bgm(None, root, False), track.resolve())


class CliTests(unittest.TestCase):
    def test_default_is_cinematic_2_5d_and_1080_portrait(self):
        args = build_parser().parse_args([
            "produce", "--script", "story.txt", "--voice", "voice.wav",
            "--assets", "assets",
        ])
        self.assertEqual(args.mode, "2.5d")
        self.assertEqual(args.resolution, (1080, 1920))
        self.assertEqual(args.captions, "keywords")

    def test_resolution_requires_even_h264_dimensions(self):
        self.assertEqual(_resolution("1920x1080"), (1920, 1080))
        with self.assertRaises(Exception):
            _resolution("1081x1920")


@unittest.skipUnless(
    shutil.which("ffmpeg") and shutil.which("ffprobe"),
    "FFmpeg is required for media integration checks.",
)
class MediaIntegrationTests(unittest.TestCase):
    def test_layered_2_5d_voice_mix_and_mp4_validation(self):
        try:
            from PIL import Image, ImageDraw, features
            if not features.check("raqm"):
                self.skipTest("Pillow RAQM is required for caption shaping.")
        except ImportError:
            self.skipTest("Pillow is required for caption rendering.")

        from render import run
        from visq_engine.timeline import Scene

        with tempfile.TemporaryDirectory(prefix="visq-media-test-") as temporary:
            folder = Path(temporary)
            background = folder / "background.png"
            foreground = folder / "foreground.png"
            Image.new("RGB", (320, 240), (28, 45, 76)).save(background)
            actor = Image.new("RGBA", (320, 240), (0, 0, 0, 0))
            ImageDraw.Draw(actor).ellipse((130, 45, 190, 110), fill=(210, 160, 110, 255))
            actor.save(foreground)

            visual = render_2_5d(
                [Scene(1, "విజయం మనదే", 0.0, 1.0)],
                [{"background": background, "midground": None, "foreground": foreground}],
                folder / "visual.mp4",
                (360, 640),
                "keywords",
                "behind",
                "bottom",
                "SreeKrushnadevaraya",
            )
            test_tone = folder / "test-tone.wav"
            subprocess.run(
                [
                    "ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000:duration=1",
                    str(test_tone),
                ],
                check=True,
            )
            output = folder / "final.mp4"
            result = run({
                "video": str(visual),
                "voice": str(test_tone),
                "duration": 1.0,
                "bgm": str(Path("assets/bgm.wav").resolve()),
                "gain": -20,
                "size": "360x640",
                "fit": "preserve",
                "font": "SreeKrushnadevaraya",
                "source_audio": False,
                "effects": True,
                "whoosh": str(Path("assets/whoosh.wav").resolve()),
                "hit": str(Path("assets/hit.wav").resolve()),
                "fx_cues": [{"effect": "whoosh", "time": 0.04, "gain_db": -10}],
                "titles": [],
                "output": str(output),
            })
            _verify_export(result, 1.0, (360, 640))


if __name__ == "__main__":
    unittest.main()
