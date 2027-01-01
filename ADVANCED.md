# Local production notes

START.bat works with an existing edited video. Use the CLI for custom hit and whoosh paths. Copy example.json to media/job.json, change the demo path to your own file, supply voice, bgm, whoosh and hit as optional file paths and edit titles. Paths are relative to project root. Use forward slashes. Run .venv/Scripts/python.exe render.py media/job.json. Keep JSON jobs local. Output matches the input duration. Voice replaces original sound. Short narration leaves the remainder for music. Effects occur at each title entrance. Gain is fixed, so preview the mix.

PHOTO.bat runs an optional Blender 4.3 background photo montage. Put numbered JPG/PNG files and optional voice.wav inside media. With no photos it creates a VISQ logo. Use the resulting vertical MP4 in START.bat. The photo stage uses simple zooms, no depth extraction.

For a rig with a jawOpen shape key, run on a trusted copy with Blender on PATH
blender -b actor.blend --python-exit-code 1 -P jaw.py -- Face media/voice.wav talking.blend

Replace Face with the mesh name. This bakes amplitude-based jaw keys starting at scene start into a new blend. Existing jaw animation may be affected in the copy. It does not add sound or generate a face. Render the animation in Blender and choose the same voice in the editor. For phoneme-level lip sync supply timed visemes and a compatible facial rig using an external tool.

The universal CLI uses a supplied original voice recording and defaults to layered 2.5D animation. Use `python visq_produce.py produce --help` for its source-video, scene-asset and optional Blender modes. Plain script timing is estimated by word count; an SRT file supplies explicit cue times. Rhubarb Lip Sync remains available in VISQ-World for phoneme/viseme cues. No speech synthesis or voice cloning is part of the production tools.

For the layered 2.5D renderer, provide numbered scene backgrounds and optional transparent midground/foreground layers as documented in README.md. It does not automatically segment subjects or infer depth. Text-behind-subject works only when a real transparent foreground layer is supplied. The optional 3D mode renders an existing Blender scene; it does not build characters or environments from a script.

Automatic speech recognition/forced alignment, translation, generated assets, automatic asset acquisition, music generation, haptics and live MCP control are not implemented. Prefer licensed/user-provided Indian cinematic music via `--bgm`; the bundled instrumental is a project sample and is not represented as a complete Indian music library. Render native widescreen and portrait cameras separately when composition requires it. For regional text add licensed .ttf files to assets when needed and check every language with a fluent reviewer.

Fonts from Google Fonts github.com/google/fonts/tree/main/ofl (lowercase family names) and Debian fonts-noto-core, licenses in assets. Sound effects and instrumental sample generated for this project. No reference footage in the archive.
