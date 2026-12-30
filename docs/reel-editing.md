# Reel editing

Both renderers use the voiceover duration and shared scene timing. The first
scene gets a short hook. Speech word boundaries drive the center-safe captions.
The Playwright path remains the workflow default.

Run `node scripts/render_reel.js --engine playwright` after generating content
and voiceover. For Remotion, use `--engine remotion`. The wrapper installs the
Remotion package on first use if needed. FFmpeg with the subtitles filter is
required for Playwright rendering.

Optional audio can be supplied at `assets/audio/bed.ogg` or
`assets/audio/bed.mp3`. Use only music you have permission to publish.
The bed is mixed quietly under narration with fades. No music is downloaded.
The short interface tick is generated locally. A founder portrait at
`assets/founder.jpg` is used in the Remotion opener when present.

For a quicker Playwright preview, set `REEL_PREVIEW_SCALE=0.25`. Leave it unset
for the production 1080x1920 render. The cover remains 1080x1350.
Run timing checks with `node --test tests/creative.test.js`.
