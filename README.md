# VISQ AI Reels Studio

VISQ is a local-first video editor and reusable production engine. The V3 command
uses an original human voice-over, an explicit set of licensed/user-provided scene
assets (or existing footage/Blender scene), multilingual captions, optional music
and transition effects, and exports an H.264/AAC MP4. Footage and voice files are
not uploaded by the production command.

## Requirements

- Python 3.12 or newer.
- FFmpeg and ffprobe on `PATH`.
- Pillow with RAQM shaping and fontTools for the existing caption renderer.
- Blender is optional; required only for genuine 3D renders and the VISQ-World rig
  workflow. Rhubarb Lip Sync is used by VISQ-World for audio-driven mouth cues.

On Windows, install Python and FFmpeg as described in [FIRST-STEPS.txt](FIRST-STEPS.txt),
then run `START.bat` for the desktop editor. The first run installs the existing
Pillow/fontTools requirements.

On Linux, install FFmpeg/ffprobe from the system package manager and install the
existing Python libraries with `python -m pip install Pillow fonttools`.

The 2.5D and FFmpeg stages are CPU-capable and need no GPU; larger resolutions and
many scene layers require more memory and render time. Genuine 3D uses the hardware
and render engine configured by the supplied Blender scene; Eevee on CPU is possible
but slower. The hosted asset-inventory action uses GitHub's public Releases API.
Local production has no paid API requirement; dependency installation and optional
public asset downloads require network access. License information is user-supplied
metadata and must be independently verified.

## Universal production command

Use an SRT file when captions already have human-verified timing. Plain script
sentences are distributed across the voice duration by word count and should be
reviewed against the recording; this is not forced alignment.

```bash
python visq_produce.py produce \
  --script media/story.txt \
  --voice media/original-voice.wav \
  --assets media/production-assets \
  --language te \
  --resolution 1080x1920 \
  --mode 2.5d \
  --captions keywords \
  --output output/story.mp4
```

For each script scene, provide `media/production-assets/scenes/scene-001/` with a
`background.png` (or `image.png`). Add optional `midground.png` and a real
transparent `foreground.png` for independent parallax and text-behind-subject.
Provide one numbered scene folder/image for every scene. No placeholder or unrelated
asset is silently selected.

Alternatives:

```bash
python visq_produce.py produce --script media/story.srt --voice media/voice.wav \
  --source-video media/edited-footage.mp4 --language te --output output/final.mp4

python visq_produce.py produce --script media/story.txt --voice media/voice.wav \
  --blender-project media/scene.blend --mode 3d --captions none --output output/3d.mp4

python visq_produce.py index-assets media/production-assets --output output/assets.json
python visq_produce.py search-assets output/assets.json temple
```

`--mode 2.5d` is the default and renders locally from the supplied layered images.
`--mode 3d` invokes Blender on an existing `.blend` scene. Source video can be
trimmed to the voice duration but is not looped when too short. Caption languages
include Telugu, Hindi, Malayalam, Odia, Tamil, Kannada, Bengali, Marathi, Gujarati,
Punjabi and English (`--language` codes: `te`, `hi`, `ml`, `or`, `ta`, `kn`, `bn`,
`mr`, `gu`, `pa`, `en`). The script must already be in the requested language.
These captions are rendered from supplied script text, not translated or generated
from speech recognition.

The CLI first looks for user-supplied audio in the asset folder tagged as Indian
cinematic/devotional/Carnatic/Hindustani or with a recognizably Indian instrument
in `asset_manifest.json`/its path. If none is tagged, it uses the bundled original
`assets/bgm.wav` project sample; that sample is not claimed to cover every Indian
style. Pass a licensed track using `--bgm path/to/track.wav`, or `--no-bgm` to
disable music. Music is ducked under the original voice. Use
`--whoosh-frequency opening` to limit whooshes or `none` to disable effects.

## Local asset library

Create an optional `asset_manifest.json` in an asset folder:

```json
{
  "assets": [
    {
      "path": "scenes/scene-001/background.png",
      "license": "CC-BY-4.0",
      "source": "https://example.org/asset",
      "attribution": "Creator",
      "category": "nature"
    }
  ]
}
```

The registry indexes image, video, audio, vector and 3D model formats; computes
SHA-256 hashes; flags duplicate files; and records optional license, source,
attribution and character identity. Indexing is local and does not download or
publish assets.

## Existing production tools

- `START.bat` and `app.py`: local footage editing, titles, original voice,
  background music, whoosh/hit and MP4 export.
- `VISQ-World/OPEN.bat`: character presets, animation, Blender scene creation,
  original WAV importing and Rhubarb phoneme/viseme cues.
- `PHOTO.bat`, `jaw.py`, Manim, Motion Canvas and browser animation examples remain
  optional specialist tools. Check their documented scope and licenses.
- GitHub Actions asset inventory remains hosted. Its render job uses a configured
  self-hosted runner and a local `VOICE_FILE` path; it does not upload voice or video
  artifacts.

## Development checks

```bash
python -m unittest discover -s tests
python -m compileall -q visq_engine visq_produce.py render.py VISQ-World
```

The available production stage does not claim automated speech recognition or
forced alignment, AI story understanding, automatic subject segmentation, universal
asset acquisition, comprehensive animal/character libraries, phoneme-driven facial
animation in the new 2.5D renderer, or automatic 3D asset construction. Existing
Blender rigs and Rhubarb workflows remain separate supported tools.
