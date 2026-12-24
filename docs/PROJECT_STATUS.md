# Project status

**2026-12-24**

> **Recap**
>
> We made a pitch for roboco-display: a 56-second narrated English video in landscape, a cover, five feature cards, a closing card in `docs/pitch/out/`, and post text in `docs/pitch/post-en.md`. Along the way we fixed a bug in the pitch-my-idea skill that made narration-timed animations start at once; that fix, and a skill update that builds in docs/pitch with a rebuild README, are merged into claude-skills (PR #32).
>
> Next you'll watch the video, check how the voice says "Roboco", and review the pull request (#3).

## Done
- The display cycles five views (cards, gauges, graphs, clock, face); README shows a GIF of each.
- Pitch material in `docs/pitch/`: scenes, storyboard, `make_sprites.py` (draws each view from `screens.py`), `make_visuals.py`; output in `docs/pitch/out/`. `docs/pitch/README.md` covers the prerequisites and how to rebuild; `render_visuals.sh` renders the images.

## Known
- The busy face already sweats; at 80°C the sweating face takes over the screen. The pitch says it that way.
- The repo has no licence file, so the pitch doesn't call it open source.

## Open
- Review and merge PR #3 (branch pitch-video).

No open questions file yet.
