# TechHanu Autonomous Instagram Growth Engine (`@techhanu.io`)

Serverless 24/7 Instagram growth, creative production, and publishing engine for **TechHanu** (WhatsApp Automation & AI Bots, Custom CRM & ERP, Restaurant/Cafe POS + KDS + QR + Thermal Printing, Hospital/Clinic Automation, Digital Marketing & Review Funnels), powered by **OpenMontage** (`https://github.com/OpenMontageInc/OpenMontage.git`) and **10 Autonomous Gemini Sub-Agents** on GitHub Actions.

---

## 10-Agent Sequential Architecture (`orchestrator.py`)

1. **Market Trend Researcher** (`agents/agent_01_trend_researcher.py`) — India B2B, hospitality, healthcare, and local SMB automation trends.
2. **Instagram Algorithm & Reach Strategist** (`agents/agent_02_algorithm_strategist.py`) — Pattern-interrupt hooks, 15s+ retention beats, and IST peak timing.
3. **Pain-Point & Service Mapper** (`agents/agent_03_service_mapper.py`) — Strictly maps content to TechHanu's 5 core services.
4. **Zero-Repetition Guard** (`agents/agent_04_zero_repetition_guard.py`) — Audits `content_registry.json` to block duplicate topics, hooks, scripts, shots, or B-roll URLs.
5. **15-Second Retention Scriptwriter** (`agents/agent_05_retention_scriptwriter.py`) — Conversational Hindi/Hinglish scripts engineered past the 15s mark.
6. **Real-World Cinematography Director** (`agents/agent_06_cinematography_director.py`) — 35mm/50mm/85mm lenses, handheld micro-shake, natural practical lighting in Indian cafes, restaurants, clinics, and offices.
7. **3D & Real-World Asset Sourcer** (`agents/agent_07_asset_sourcer.py`) — Sources real footage via OpenMontage (`tools/video/stock_sources`) + sleek motion-tracked product UI showcases.
8. **Senior Film Editor & Sound Designer** (`agents/agent_08_film_editor_sound.py`) — 1.2s–2.0s dynamic cuts, J/L-cuts, speed ramps, authentic Foley (`audio/foley_engine.py`: thermal printer, kitchen clatter, phone notification, typing), and natural cadence voiceover (`edge-tts` / `gTTS` fallback).
9. **High-CTR Thumbnail Designer** (`agents/agent_09_thumbnail_designer.py`) — Bold 0.5s mobile-readable cover generation (`1080×1920` & `1080×1350`).
10. **Strict Quality Assurance (Anti-AI Gatekeeper)** (`agents/agent_10_qa_gatekeeper.py`) — Rejects robotic clichés, neon/sci-fi AI aesthetics, slow cuts, or off-brand topics and forces automatic revision before rendering.

---

## 24/7 Autonomous IST Schedule

| Deliverable | IST Schedule | UTC Cron | Workflow |
| --- | --- | --- | --- |
| **Feed Post (4:5 Carousel)** | 12:30 PM IST (1x/day) | `0 7 * * *` | `.github/workflows/daily_feed_post.yml` |
| **Stories** | 2:30 PM & 7:30 PM IST (2x/day) | `0 9,14 * * *` | `.github/workflows/daily_stories.yml` |
| **Cinema Reel (9:16 + Thumbnail)** | 7:00 PM IST (1x/day) | `30 13 * * *` | `.github/workflows/daily_reel.yml` |

---

## Required GitHub Secrets (`Settings → Secrets and variables → Actions`)

- `INSTAGRAM_ACCESS_TOKEN` — Meta / Instagram Graph API access token
- `INSTAGRAM_BUSINESS_ACCOUNT_ID` — `@techhanu.io` Instagram Business Account ID (`17841430324944737`)
- `GEMINI_API_KEY` — Google Gemini API key

*(Optional: `PEXELS_API_KEY`, `PIXABAY_API_KEY` for extra stock B-roll beyond OpenMontage's free Mixkit & Coverr adapters.)*

---

## Running a Local Dry-Run

```bash
python scripts/bootstrap_openmontage.py --skip-npm
python orchestrator.py --format reel --dry-run --sample-frames
python publisher.py --dry-run
```
