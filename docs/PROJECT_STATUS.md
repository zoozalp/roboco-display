# Project status

**2026-12-24**

> **Recap**
>
> We made a pitch for roboco-display: a 56-second narrated English video in landscape, a cover, five feature cards, a closing card in `docs/pitch/out/`, and post text in `docs/pitch/post-en.md`. Along the way we fixed a bug in the pitch-my-idea skill that made narration-timed animations start at once; that fix, and a skill update that builds in docs/pitch with a rebuild README, are merged into claude-skills (PR #32).
>
> The pitch is merged (PR #3); the display frame is now a black bezel without the glow, in a follow-up pull request.
>
> Next you'll merge that follow-up and check how the voice says "Roboco".

## Done
- The display cycles five views (cards, gauges, graphs, clock, face); README shows a GIF of each.
- Pitch material in `docs/pitch/`: scenes, storyboard, `make_sprites.py` (draws each view from `screens.py`), `make_visuals.py`; output in `docs/pitch/out/`. `docs/pitch/README.md` covers the prerequisites and how to rebuild; `render_visuals.sh` renders the images.

## Known
- The busy face already sweats; at 80°C the sweating face takes over the screen. The pitch says it that way.
- The repo has no licence file, so the pitch doesn't call it open source.

## Open
- Merge the follow-up PR with the black bezel (branch pitch-video).

No open questions file yet.
