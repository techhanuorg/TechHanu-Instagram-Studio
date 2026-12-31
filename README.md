# TechHanu Instagram Studio (`@techhanu.io`)

Zero-server automated **Vaibhav Sisinty / GrowthSchool-style Instagram Reels (9:16)** & **Editorial Carousels (4:5)** pipeline for **TechHanu** (AI, WhatsApp Automation & Smart POS for Indian local businesses), running 100% on **GitHub Actions** (free tier, zero local server/Docker).

---

## End-to-End Pipeline Architecture

1. **Autonomous Topic Selection & Scripting (`pipeline.py`)**
   - Tracks daily progress in `state.json` across a curated 365-topic catalog (`catalog_365.json`).
   - Alternates daily between **9:16 Reels** and **4:5 Editorial Carousels** (`1080×1350`).
   - Uses `GEMINI_API_KEY` (`gemini-3.5-flash-lite`) to write crisp Hinglish hooks, voiceover scripts, 5-beat pacing cues, custom B-roll mock data, carousel slides, captions, and hashtags.

2. **Clone-First Voice + Avatar + SFX Layer (`prepare_media.py`)**
   - **Voiceover:** Uses **ElevenLabs** (`ELEVENLABS_API_KEY` + `ELEVENLABS_VOICE_ID`) with word-level timestamps when configured; falls back automatically to free **`edge-tts`** (`en-IN-PrabhatNeural` / `hi-IN-MadhurNeural`).
   - **Talking-Head Lip-Sync:** Sends the generated voiceover MP3 to **HeyGen** (`HEYGEN_API_KEY` + `HEYGEN_AVATAR_ID`) when configured; falls back gracefully to a polished Remotion + Blender 2.5D founder badge using `assets/video_1.mp4` and `assets/founder.jpg`.
   - **SFX:** Generates clean UI click, transition whoosh, and WhatsApp notification chimes in `output/sfx/`.

3. **Pro Video & Carousel Rendering (`remotion/` & `renderers/`)**
   - **Reels (`remotion/`):** 1080×1920 @ 30fps with punch-in zooms every 3s, word-by-word kinetic Hinglish captions, animated WhatsApp AI chat bubbles, POS billing screens, thermal receipt flow, ROI bar charts, synced SFX, and `"Comment or DM 'DEMO'"` outro.
   - **Carousels (`renderers/playwright/render_carousel.mjs`):** 1080×1350 editorial slides with founder branding.

4. **GitHub Releases + Instagram Graph API Publisher (`publisher.py`)**
   - Uploads rendered MP4/PNG assets to GitHub Releases for public HTTPS URLs (zero external hosting needed).
   - Publishes Reels, single images, or multi-slide Carousels via Instagram Graph API (`INSTAGRAM_ACCESS_TOKEN` + `IG_USER_ID` / `INSTAGRAM_ACCOUNT_ID`) with full `--dry-run` support.

---

## GitHub Secrets Setup

Go to **Repository → Settings → Secrets and variables → Actions** and add:

| Secret | Required? | Purpose |
| --- | --- | --- |
| `GEMINI_API_KEY` | Yes | Hinglish script, B-roll data & caption generation |
| `INSTAGRAM_ACCESS_TOKEN` | Yes | Meta / Instagram Graph API access token |
| `IG_USER_ID` (or `INSTAGRAM_ACCOUNT_ID`) | Yes | `@techhanu.io` Instagram Business Account ID |
| `ELEVENLABS_API_KEY` | Optional | Cloned founder voiceover (falls back to `edge-tts`) |
| `ELEVENLABS_VOICE_ID` | Optional | Cloned voice ID from `assets/voice-preview.mp3` |
| `HEYGEN_API_KEY` | Optional | Lip-synced talking head (falls back to 2.5D founder badge) |
| `HEYGEN_AVATAR_ID` | Optional | HeyGen avatar ID created from `assets/video_1.mp4` |

---

## Running a `dry_run` Preview

- **Via GitHub Actions Tab:**  
  Open **Actions → TechHanu Daily Reels & Posts → Run workflow**, keep **`dry_run: true`**, pick `auto` / `reel` / `carousel`, and click **Run workflow**. Download the rendered preview from the run's **`techhanu-daily-preview`** artifact.
- **Via GitHub CLI:**
  ```bash
  gh workflow run daily_techhanu.yml -R techhanuorg/TechHanu-Instagram-Studio --ref main -f dry_run=true -f format=reel
  ```
- **Locally:**
  ```bash
  python pipeline.py --format reel --dry-run
  python publisher.py --dry-run
  ```
