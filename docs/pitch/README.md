# Pitch video and images

A 56-second narrated pitch video for roboco-display, plus still images and post text,
built with the `pitch-my-idea` skill from
[claude-skills](https://github.com/zoozalp/claude-skills). The stats shown are made up.

| Output (in `out/`) | What it is |
|---|---|
| `pitch-en.mp4` | The video, 1920×1080, narrated by American Siri Voice 3, captions on screen |
| `pitch-en.srt` | The captions as a file, for LinkedIn and YouTube |
| `00-cover-en.png` … `06-end-en.png` | Cover, five feature cards and a closing card, 1920×1080 |

The post text for LinkedIn and Instagram is in `post-en.md`. The output and the render
cache (`build-en/`) aren't in git; rebuild them as below.

## Prerequisites

The narration uses macOS voices, so this builds on **macOS only**.

1. **Xcode command line tools** (for `swift`, which speaks the narration):
   ```
   xcode-select --install
   ```
2. **Node.js, ffmpeg and the IBM 3270 font** (the scenes' monospaced font; without it
   they fall back to Menlo and look different):
   ```
   brew install node ffmpeg
   brew install --cask font-3270
   ```
3. **Google Chrome, Chromium or Microsoft Edge**, used to render the scenes. Without
   one of them, run `npx playwright install chromium` once.
4. **The pitch-my-idea skill.** Get claude-skills, which installs it to
   `~/.claude/skills/zekai/skills/pitch-my-idea`, then install its renderer:
   ```
   npm install --prefix ~/.claude/skills/zekai/skills/pitch-my-idea/scripts
   ```
   If the skill is somewhere else, set `PITCH_SKILL` to its folder.
5. **American Siri Voice 3.** Choose it once in System Settings, under Siri's voice
   settings, so it is downloaded. Check that it is there:
   ```
   swift ~/.claude/skills/zekai/skills/pitch-my-idea/scripts/tts.swift --list en
   ```
   The list should include `Voice 3 | en-US`.

## Rebuild

From the project folder:

```
node ~/.claude/skills/zekai/skills/pitch-my-idea/scripts/make-video.mjs docs/pitch/storyboard.en.json
docs/pitch/render_visuals.sh
```

The video takes about a minute. Speech and rendered scenes are cached in `build-en/`,
so a second run only redoes the scenes whose HTML changed. The cache doesn't notice
changes to `assets/` or `shots/`: after changing those, delete `build-en/` first.

A rebuild looks and sounds the same, but the files may not be byte-for-byte identical:
a macOS update can change the voice slightly.

## Change the pitch

| To change | Edit |
|---|---|
| The narration and transitions | `storyboard.en.json` (`say` is spoken; `caption`, if set, is shown instead) |
| A scene's layout and timing | `scenes/*.html` |
| The colours and fonts | `assets/brand.css` |
| The still images | `make_visuals.py`, then run `python3 docs/pitch/make_visuals.py` |

Scenes time their animations to the narration with `--lead` (when the voice starts) and
`--speech` (how long it speaks), so they still fit if the wording changes.

## Redraw the display views

`shots/*.png` are sprite sheets of each view at the display's own 128×64 pixels and
10 fps, drawn by `screens.py` with the made-up stats of `docs/make_gifs.py`, plus the
sweating face that takes over at 80°C. `assets/oled.js` plays them in the scenes.
Redraw them after changing `screens.py`:

```
python3 -m venv /tmp/pitch-venv
/tmp/pitch-venv/bin/pip install pillow==13.0.0 matplotlib
/tmp/pitch-venv/bin/python docs/pitch/make_sprites.py
```

On the Jetson, the project's own `.venv` works instead. Elsewhere, matplotlib is only
there for its copy of the DejaVu fonts the display uses. If the number of frames in a
view changes, update the frame counts at the top of `assets/oled.js` to match
`shots/sprites.json`.
