# TechHanu Instagram Studio (`@techhanu.io`)

A zero-server automated Instagram **Reels & Image Posts** publishing pipeline powered by **GitHub Actions**, **Gemini API**, **`edge-tts`**, **Playwright / Remotion / Blender**, and the **Instagram Graph API**.

---

## Architecture Overview

1. **Content Generation (`scripts/generate_content.py`)**  
   Fetches trending GitHub repositories and calls the Gemini API (`GEMINI_API_KEY`) to produce a crisp Hinglish script, visual scene cards, Instagram caption, and hashtags in `output/content.json`.
2. **Voiceover & Subtitles (`scripts/generate_voiceover.py`)**  
   Synthesizes Indian-English / Hinglish audio (`output/voiceover.mp3`) and subtitles (`output/subtitles.vtt`) using `edge-tts`.
3. **9:16 Vertical Rendering (`scripts/render_reel.js`)**  
   Supports three render engines:
   - **`playwright`** *(default in GitHub Actions)*: Fast headless Chromium + FFmpeg 1080×1920 H.264 MP4 (`output/reel.mp4`) and 1080×1350 cover post (`output/post.png`).
   - **`remotion`** (`remotion/`): React-based 1080×1920 composition (`TechReel`).
   - **`blender`** (`renderers/blender/render_scene.py`): Headless 3D 1080×1920 scene template.
4. **Instagram Graph API Publisher (`scripts/upload_to_instagram.js`)**  
   - **Step 1:** `POST /{IG_USER_ID}/media` (`media_type=REELS` with `video_url`, or `image_url` for Image posts)
   - **Step 2:** Poll container status until `status_code === "FINISHED"`
   - **Step 3:** `POST /{IG_USER_ID}/media_publish`
   - Includes `--dry-run` mode to validate payloads safely without publishing.

---

## Project Structure

```text
.
├── .github/workflows/daily-instagram-post.yml   # Scheduled + manual GitHub Actions pipeline
├── scripts/
│   ├── lib/env.js                               # .env loader & Graph API URL resolver
│   ├── generate_content.py                      # Trending repo picker + Gemini Hinglish script
│   ├── generate_voiceover.py                    # edge-tts MP3 + VTT generator
│   ├── render_reel.js                           # Unified 9:16 renderer entrypoint
│   ├── upload_to_instagram.js                   # 3-step Instagram Graph API publisher (--dry-run supported)
│   └── test_ig_connection.js                    # Quick token & permission verification script
├── renderers/
│   ├── playwright/render_reel.mjs               # Headless Chromium + FFmpeg 1080x1920 renderer
│   └── blender/render_scene.py                  # Blender bpy 9:16 3D studio scene template
├── remotion/                                    # Remotion 9:16 React video composition
├── .env.example                                 # Required environment variable names (no secrets)
├── .gitignore                                   # Excludes .env, node_modules, and output media
├── package.json
└── requirements.txt
```

---

## 1. Local Setup & Quick Verification

> **Security:** Never commit `.env` or hardcode tokens/API keys anywhere in the repository. `.env` is listed in `.gitignore`.

1. Copy `.env.example` to `.env` and fill in your credentials locally:
   ```bash
   cp .env.example .env
   ```
   Required variables:
   - `INSTAGRAM_ACCESS_TOKEN`
   - `IG_USER_ID`
   - `GEMINI_API_KEY`

2. Install dependencies:
   ```bash
   npm install
   npx playwright install chromium
   pip install -r requirements.txt
   ```
   *(Ensure `ffmpeg` is installed on your PATH for local video rendering.)*

3. Test your Instagram Graph API token and permissions:
   ```bash
   npm run test:ig
   ```

4. Run a full local dry-run (generates content, voiceover, 9:16 video, and validates the upload payload without posting):
   ```bash
   npm run pipeline:dry-run
   ```

---

## 2. Adding GitHub Secrets (Required for Zero-Server Automation)

Add your credentials as encrypted Repository Secrets on GitHub:

1. Open your repository **`techhanuorg/TechHanu-Instagram-Studio`** on GitHub.
2. Go to **Settings** → **Secrets and variables** → **Actions**.
3. Click **New repository secret** and add each of the following three secrets:
   - **`INSTAGRAM_ACCESS_TOKEN`** — Your Instagram/Meta Graph API access token.
   - **`IG_USER_ID`** — Your Instagram Business/Creator Account ID (e.g., `17841430324944737`).
   - **`GEMINI_API_KEY`** — Your Google Gemini API key.

---

## 3. Running a Manual Test from the GitHub Actions Tab

1. In your GitHub repository, click the **Actions** tab.
2. Select **Daily Instagram Auto-Post** in the left sidebar.
3. Click the **Run workflow** dropdown button on the right.
4. Configure your test run:
   - Set **`dry_run`** to **`true`** for a safe test (verifies IG connection, generates script + audio, renders the 9:16 video, uploads it to the run's **Artifacts**, and validates the Instagram upload payload without actually posting).
   - Optionally choose **`post_type`** (`reels` or `image`) and **`topic`**.
5. Click **Run workflow**.
6. Once completed, open the workflow run to inspect logs and download the **`techhanu-daily-media`** artifact (`reel.mp4`, `post.png`, `content.json`).
7. When you are ready to publish for real, run the workflow again with **`dry_run`** set to **`false`**.

> **How public `video_url` works without a server:** During live runs (`dry_run: false`), the workflow pushes the rendered file to an orphan `media-staging` branch so Instagram Graph API can fetch it directly via `https://raw.githubusercontent.com/<owner>/<repo>/media-staging/reel.mp4` (requires the repository to remain public, or set `PUBLIC_MEDIA_BASE_URL` if using external storage).
