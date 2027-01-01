# Local production notes

START.bat works with an existing edited video. Use the CLI for custom hit and whoosh paths. Copy example.json to media/job.json, change the demo path to your own file, supply voice, bgm, whoosh and hit as optional file paths and edit titles. Paths are relative to project root. Use forward slashes. Run .venv/Scripts/python.exe render.py media/job.json. Keep JSON jobs local. Output matches the input duration. Voice replaces original sound. Short narration leaves the remainder for music. Effects occur at each title entrance. Gain is fixed, so preview the mix.

PHOTO.bat runs an optional Blender 4.3 background photo montage. Put numbered JPG/PNG files and optional voice.wav inside media. With no photos it creates a VISQ logo. Use the resulting vertical MP4 in START.bat. The photo stage uses simple zooms, no depth extraction.

For a rig with a jawOpen shape key, run on a trusted copy with Blender on PATH
blender -b actor.blend --python-exit-code 1 -P jaw.py -- Face media/voice.wav talking.blend

Replace Face with the mesh name. This bakes amplitude-based jaw keys starting at scene start into a new blend. Existing jaw animation may be affected in the copy. It does not add sound or generate a face. Render the animation in Blender and choose the same voice in the editor. For phoneme-level lip sync supply timed visemes and a compatible facial rig using an external tool.

Full 3D environments, camera paths, animation, depth passes, actors, generative voices, automatic translation, asset acquisition, music generation, haptics and live MCP control are outside this build. Render native widescreen and portrait cameras separately for best results. For regional text add licensed .ttf files to assets when needed. Check every language with a fluent reviewer.

Fonts from Google Fonts github.com/google/fonts/tree/main/ofl (lowercase family names) and Debian fonts-noto-core, licenses in assets. Sound effects and instrumental sample generated for this project. No reference footage in the archive.
