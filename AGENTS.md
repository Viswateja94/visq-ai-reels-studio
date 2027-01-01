# VISQ Production Rules

These rules apply to every project created from this repository.

## Voice, media privacy and synchronization

- Use only the user's original human-recorded voice-over. Never synthesize, clone,
  imitate, replace or silently alter speech.
- Keep voice recordings, footage, references and credentials local. Never commit or
  upload them to GitHub Actions, artifacts, releases or external services.
- Preserve source voice timing, pitch and delivery. Rhubarb Lip Sync and the Blender
  jaw workflow analyze supplied recordings; they do not generate speech.
- Plain scripts receive frame-aligned, word-count-estimated scene timing. For
  authoritative timing, provide a contiguous SRT aligned to the supplied recording.
  Do not describe estimates as forced alignment or speech recognition.

## Visual production and assets

- Cinematic layered 2.5D is the default. Use genuine 3D only with a real Blender
  scene and describe it accurately; never label parallax as 3D.
- Prioritize supplied assets and preserve identity. Do not silently substitute,
  fabricate, stretch or invent unlicensed assets, identities, maps or facts.
- The reusable 2.5D pipeline consumes one explicit scene image per script scene.
  Optional transparent `midground.png` and `foreground.png` layers move separately;
  text-behind-subject requires a real transparent foreground supplied by the user.
  Do not claim automatic segmentation or depth estimation.
- Blender, character rigs, existing geometry and asset-downloader tools remain
  available. Check source licenses and attribution before publication.
- The local asset registry indexes formats, hashes, duplicates, categories and
  optional license/source metadata. It does not download, upload or license assets.

## Sound, captions and export

- Use the original voice as the mix anchor. Keep background music and sound effects
  lower, with voice-keyed music ducking. Never repeat transition effects excessively.
- Prefer licensed or user-provided Indian cinematic music. The bundled instrumental
  is a project sample, not a claim that every requested Indian instrument or mood is
  represented.
- Keep captions in the supplied script language; no automatic translation is
  implied. Use available Unicode fonts and safe placement. Review shaping and timing.
- The production CLI validates MP4 video/audio streams, dimensions and duration.
  Do not claim unsupported analysis, effects, asset coverage or render quality.
- Do not generate basic demo videos when regression tests or a project render suffice.

## Development and delivery

- Preserve working non-TTS features, including Blender, FFmpeg, Rhubarb, assets,
  indexing, rendering, captions, SFX, startup scripts and useful workflows.
- Make local, focused changes and run `python -m unittest discover -s tests`.
- Use a feature branch and pull request. Never merge to `main` without approval.
