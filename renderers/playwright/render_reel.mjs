import fs from 'node:fs';
import path from 'node:path';
import { execFileSync, spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '../..');
const OUTPUT_DIR = path.join(ROOT_DIR, 'output');
const CONTENT_PATH = path.join(OUTPUT_DIR, 'content.json');
const AUDIO_PATH = path.join(OUTPUT_DIR, 'voiceover.mp3');
const REEL_PATH = path.join(OUTPUT_DIR, 'reel.mp4');
const POST_PATH = path.join(OUTPUT_DIR, 'post.png');

function escapeHtml(value = '') {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function probeAudioDuration(audioPath) {
  if (!fs.existsSync(audioPath)) return null;
  try {
    const out = execFileSync(
      'ffprobe',
      ['-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', audioPath],
      { encoding: 'utf8' }
    ).trim();
    const parsed = Number.parseFloat(out);
    return Number.isFinite(parsed) && parsed > 0 ? parsed : null;
  } catch {
    return null;
  }
}

function buildSceneHtml({ content, scene, index, total, width, height }) {
  const accentColors = ['#38bdf8', '#a855f7', '#22c55e', '#f97316'];
  const accent = accentColors[index % accentColors.length];
  const codeBlock = scene.code
    ? `<div class="terminal">
         <div class="terminal-bar">
           <span class="dot red"></span><span class="dot yellow"></span><span class="dot green"></span>
           <span class="term-title">techhanu-terminal — zsh</span>
         </div>
         <pre><code>$ ${escapeHtml(scene.code)}</code></pre>
       </div>`
    : '';

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: ${width}px;
    height: ${height}px;
    overflow: hidden;
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
    background: radial-gradient(circle at 20% 15%, rgba(56, 189, 248, 0.22), transparent 45%),
                radial-gradient(circle at 80% 85%, rgba(168, 85, 247, 0.22), transparent 45%),
                #090d16;
    color: #f8fafc;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    padding: 88px 64px 120px;
  }
  .grid-bg {
    position: fixed;
    inset: 0;
    background-image:
      linear-gradient(rgba(148, 163, 184, 0.06) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148, 163, 184, 0.06) 1px, transparent 1px);
    background-size: 48px 48px;
    pointer-events: none;
  }
  .header {
    position: relative;
    z-index: 2;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 18px;
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.25);
    padding: 16px 28px;
    border-radius: 999px;
    font-size: 30px;
    font-weight: 700;
    letter-spacing: 0.3px;
  }
  .brand-dot {
    width: 18px;
    height: 18px;
    border-radius: 50%;
    background: ${accent};
    box-shadow: 0 0 20px ${accent};
  }
  .step-pill {
    font-size: 26px;
    font-weight: 700;
    color: ${accent};
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid ${accent};
    padding: 14px 26px;
    border-radius: 999px;
    letter-spacing: 1.5px;
  }
  .card {
    position: relative;
    z-index: 2;
    background: rgba(15, 23, 42, 0.86);
    border: 2px solid rgba(148, 163, 184, 0.22);
    border-radius: 36px;
    padding: 64px 56px;
    box-shadow: 0 32px 80px rgba(0, 0, 0, 0.55);
    display: flex;
    flex-direction: column;
    gap: 32px;
  }
  .topic-tag {
    font-size: 28px;
    font-weight: 600;
    color: ${accent};
    text-transform: uppercase;
    letter-spacing: 2px;
  }
  h1 {
    font-size: 74px;
    line-height: 1.08;
    font-weight: 800;
    letter-spacing: -1.5px;
    color: #ffffff;
  }
  .subtext {
    font-size: 38px;
    line-height: 1.4;
    color: #cbd5e1;
    font-weight: 500;
  }
  .terminal {
    margin-top: 16px;
    background: #020617;
    border: 1px solid rgba(148, 163, 184, 0.25);
    border-radius: 24px;
    overflow: hidden;
  }
  .terminal-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 18px 24px;
    background: rgba(30, 41, 59, 0.7);
    border-bottom: 1px solid rgba(148, 163, 184, 0.15);
  }
  .dot { width: 14px; height: 14px; border-radius: 50%; display: inline-block; }
  .red { background: #ef4444; }
  .yellow { background: #eab308; }
  .green { background: #22c55e; }
  .term-title { margin-left: 10px; font-size: 22px; color: #94a3b8; font-family: monospace; }
  pre {
    padding: 32px 28px;
    font-family: 'JetBrains Mono', 'Fira Code', monospace;
    font-size: 32px;
    color: #38bdf8;
    white-space: pre-wrap;
    word-break: break-word;
  }
  .footer {
    position: relative;
    z-index: 2;
    display: flex;
    flex-direction: column;
    gap: 24px;
  }
  .hook-bar {
    background: rgba(15, 23, 42, 0.9);
    border-left: 8px solid ${accent};
    padding: 26px 32px;
    border-radius: 18px;
    font-size: 32px;
    font-weight: 600;
    color: #f1f5f9;
  }
  .progress {
    display: flex;
    gap: 14px;
  }
  .progress-seg {
    flex: 1;
    height: 10px;
    border-radius: 999px;
    background: rgba(148, 163, 184, 0.25);
  }
  .progress-seg.active {
    background: ${accent};
    box-shadow: 0 0 16px ${accent};
  }
</style>
</head>
<body>
  <div class="grid-bg"></div>
  <div class="header">
    <div class="brand"><span class="brand-dot"></span>@techhanu.io</div>
    <div class="step-pill">${escapeHtml(scene.label || `STEP ${index + 1}`)}</div>
  </div>
  <div class="card">
    <div class="topic-tag">${escapeHtml(content.repo_name || content.topic || 'TECH DROP')}</div>
    <h1>${escapeHtml(scene.headline || content.topic)}</h1>
    <p class="subtext">${escapeHtml(scene.subtext || content.hook)}</p>
    ${codeBlock}
  </div>
  <div class="footer">
    <div class="hook-bar">${escapeHtml(content.hook || 'Daily GitHub & AI Drops')}</div>
    <div class="progress">
      ${Array.from({ length: total })
        .map((_, idx) => `<div class="progress-seg ${idx <= index ? 'active' : ''}"></div>`)
        .join('')}
    </div>
  </div>
</body>
</html>`;
}

async function main() {
  if (!fs.existsSync(CONTENT_PATH)) {
    throw new Error(`Missing ${CONTENT_PATH}. Run scripts/generate_content.py first.`);
  }

  const content = JSON.parse(fs.readFileSync(CONTENT_PATH, 'utf8'));
  const scenes = Array.isArray(content.scenes) && content.scenes.length > 0
    ? content.scenes
    : [{ label: 'TECH DROP', headline: content.topic, subtext: content.hook, duration_sec: 8 }];

  const framesDir = path.join(OUTPUT_DIR, 'frames');
  fs.mkdirSync(framesDir, { recursive: true });

  const browser = await chromium.launch({ headless: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
    for (let i = 0; i < scenes.length; i += 1) {
      const html = buildSceneHtml({
        content,
        scene: scenes[i],
        index: i,
        total: scenes.length,
        width: 1080,
        height: 1920,
      });
      await page.setContent(html, { waitUntil: 'load' });
      await page.screenshot({ path: path.join(framesDir, `scene_${i}.png`) });
    }

    // Also render a 1080x1350 static Instagram Post cover image (output/post.png)
    await page.setViewportSize({ width: 1080, height: 1350 });
    const postHtml = buildSceneHtml({
      content,
      scene: {
        label: 'DAILY DROP',
        headline: content.topic,
        subtext: content.hook,
        code: scenes[0]?.code || `gh repo view ${content.repo_name || ''}`,
      },
      index: 0,
      total: 1,
      width: 1080,
      height: 1350,
    });
    await page.setContent(postHtml, { waitUntil: 'load' });
    await page.screenshot({ path: POST_PATH });
  } finally {
    await browser.close();
  }

  // Scale scene durations to match voiceover audio duration when present
  const audioDuration = probeAudioDuration(AUDIO_PATH);
  const rawTotal = scenes.reduce((sum, s) => sum + (Number(s.duration_sec) || 5), 0);
  const targetTotal = audioDuration ? Math.max(audioDuration + 0.8, 8) : rawTotal;
  const scale = targetTotal / rawTotal;

  const concatManifestPath = path.join(framesDir, 'concat.txt');
  const lines = [];
  for (let i = 0; i < scenes.length; i += 1) {
    const dur = Math.max(2, (Number(scenes[i].duration_sec) || 5) * scale).toFixed(2);
    const imgPath = path.join(framesDir, `scene_${i}.png`).replace(/\\/g, '/');
    lines.push(`file '${imgPath}'`);
    lines.push(`duration ${dur}`);
  }
  const lastImg = path.join(framesDir, `scene_${scenes.length - 1}.png`).replace(/\\/g, '/');
  lines.push(`file '${lastImg}'`);
  fs.writeFileSync(concatManifestPath, lines.join('\n'), 'utf8');

  const ffmpegArgs = [
    '-y',
    '-f', 'concat',
    '-safe', '0',
    '-i', concatManifestPath,
  ];

  if (fs.existsSync(AUDIO_PATH)) {
    ffmpegArgs.push('-i', AUDIO_PATH, '-c:a', 'aac', '-b:a', '192k', '-shortest');
  }

  ffmpegArgs.push(
    '-vf', 'fps=30,format=yuv420p',
    '-c:v', 'libx264',
    '-preset', 'medium',
    '-crf', '20',
    '-movflags', '+faststart',
    REEL_PATH
  );

  console.log('[playwright+ffmpeg] Encoding 1080x1920 vertical Reel MP4...');
  const ff = spawnSync('ffmpeg', ffmpegArgs, { stdio: 'inherit' });
  if (ff.status !== 0) {
    throw new Error(`ffmpeg failed with exit code ${ff.status ?? 'unknown'}. Ensure ffmpeg is installed.`);
  }

  console.log(`[ok] Rendered Reel: ${path.relative(ROOT_DIR, REEL_PATH)}`);
  console.log(`[ok] Rendered Image Post: ${path.relative(ROOT_DIR, POST_PATH)}`);
}

main().catch((err) => {
  console.error(`[error] ${err.message}`);
  process.exit(1);
});
