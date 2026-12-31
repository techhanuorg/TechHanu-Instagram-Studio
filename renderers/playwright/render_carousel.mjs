import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT_DIR = path.resolve(__dirname, '../..');
const OUTPUT_DIR = path.join(ROOT_DIR, 'output');
const CONTENT_PATH = path.join(OUTPUT_DIR, 'content.json');
const FOUNDER_IMG = path.join(ROOT_DIR, 'assets', 'founder.jpg');

function escapeHtml(value = '') {
  return String(value)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#39;');
}

function getFounderDataUri() {
  if (!fs.existsSync(FOUNDER_IMG)) return '';
  const b64 = fs.readFileSync(FOUNDER_IMG).toString('base64');
  return `data:image/jpeg;base64,${b64}`;
}

function buildSlideHtml({ slide, idx, total, content, founderUri }) {
  const accents = ['#facc15', '#38bdf8', '#22c55e'];
  const accent = accents[idx % accents.length];
  const isCover = idx === 0;
  const isLast = idx === total - 1;

  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1080px;
    height: 1350px;
    overflow: hidden;
    font-family: 'Inter', 'Segoe UI', system-ui, sans-serif;
    background: radial-gradient(circle at 15% 15%, rgba(56,189,248,0.18), transparent 45%),
                radial-gradient(circle at 85% 85%, rgba(34,197,94,0.16), transparent 45%),
                #060a14;
    color: #f8fafc;
    padding: 64px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .grid {
    position: fixed;
    inset: 0;
    background-image:
      linear-gradient(rgba(148,163,184,0.06) 1px, transparent 1px),
      linear-gradient(90deg, rgba(148,163,184,0.06) 1px, transparent 1px);
    background-size: 46px 46px;
    pointer-events: none;
  }
  .top {
    position: relative;
    z-index: 2;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 14px;
    background: rgba(15,23,42,0.9);
    border: 1px solid rgba(148,163,184,0.3);
    padding: 14px 26px;
    border-radius: 999px;
    font-size: 26px;
    font-weight: 800;
  }
  .avatar-mini {
    width: 44px;
    height: 44px;
    border-radius: 50%;
    object-fit: cover;
    border: 2px solid ${accent};
  }
  .pill {
    font-size: 22px;
    font-weight: 800;
    color: #020617;
    background: ${accent};
    padding: 10px 22px;
    border-radius: 999px;
    letter-spacing: 1px;
  }
  .card {
    position: relative;
    z-index: 2;
    background: rgba(15,23,42,0.9);
    border: 2px solid rgba(148,163,184,0.24);
    border-radius: 36px;
    padding: 58px 52px;
    box-shadow: 0 32px 80px rgba(0,0,0,0.55);
    display: flex;
    flex-direction: column;
    gap: 28px;
  }
  .eyebrow {
    font-size: 24px;
    font-weight: 800;
    color: ${accent};
    text-transform: uppercase;
    letter-spacing: 2px;
  }
  h1 {
    font-size: ${isCover ? '66px' : '58px'};
    line-height: 1.08;
    font-weight: 900;
    letter-spacing: -1px;
  }
  .body-text {
    font-size: 34px;
    line-height: 1.42;
    color: #cbd5e1;
    font-weight: 500;
  }
  .stat-box {
    margin-top: 8px;
    background: #020617;
    border-left: 8px solid ${accent};
    border-radius: 20px;
    padding: 26px 30px;
    font-size: 30px;
    font-weight: 700;
    color: #f8fafc;
  }
  .founder-hero {
    display: flex;
    align-items: center;
    gap: 24px;
    margin-top: 8px;
  }
  .founder-hero img {
    width: 120px;
    height: 120px;
    border-radius: 28px;
    object-fit: cover;
    border: 3px solid ${accent};
  }
  .footer {
    position: relative;
    z-index: 2;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 24px;
    color: #94a3b8;
    font-weight: 700;
  }
</style>
</head>
<body>
  <div class="grid"></div>
  <div class="top">
    <div class="brand">
      ${founderUri ? `<img class="avatar-mini" src="${founderUri}" />` : ''}
      <span>@techhanu.io</span>
    </div>
    <div class="pill">SLIDE ${idx + 1}/${total}</div>
  </div>

  <div class="card">
    <div class="eyebrow">${escapeHtml(slide.eyebrow || content.vertical || 'TECHHANU PLAYBOOK')}</div>
    <h1>${escapeHtml(slide.headline || content.topic)}</h1>
    <p class="body-text">${escapeHtml(slide.body || content.hook)}</p>
    ${slide.highlight_box ? `<div class="stat-box">${escapeHtml(slide.highlight_box)}</div>` : ''}
    ${
      isLast && founderUri
        ? `<div class="founder-hero">
             <img src="${founderUri}" />
             <div>
               <div style="font-size:28px;font-weight:800;color:#fff;">Comment or DM "DEMO"</div>
               <div style="font-size:22px;color:#94a3b8;margin-top:4px;">24-Hour Setup • Made for Indian Businesses</div>
             </div>
           </div>`
        : ''
    }
  </div>

  <div class="footer">
    <span>AI • WhatsApp Bots • Smart POS</span>
    <span style="color:${accent};">${isLast ? 'SAVE & SHARE 🔖' : 'SWIPE →'}</span>
  </div>
</body>
</html>`;
}

async function main() {
  if (!fs.existsSync(CONTENT_PATH)) {
    throw new Error(`Missing ${CONTENT_PATH}. Run pipeline.py first.`);
  }
  const content = JSON.parse(fs.readFileSync(CONTENT_PATH, 'utf8'));
  const slides =
    Array.isArray(content.carousel_slides) && content.carousel_slides.length > 0
      ? content.carousel_slides
      : [
          {
            eyebrow: content.vertical || 'LOCAL BUSINESS AI',
            headline: content.topic || 'Automate Your Business',
            body: content.hook || 'Stop losing orders manually during rush hours.',
            highlight_box: '⚡ Save ₹25,000+/month in leakage',
          },
          {
            eyebrow: 'HOW IT WORKS',
            headline: 'WhatsApp AI + 3-Tap POS',
            body: 'Customers order on WhatsApp in Hinglish, KOT prints automatically, and UPI bill syncs live.',
            highlight_box: '✅ 1.2s AI Reply • Zero Commission',
          },
          {
            eyebrow: 'GET STARTED',
            headline: 'Want This For Your Shop?',
            body: 'Live in 24 hours for Cafes, Restaurants, Clinics, Gyms & Retail Stores.',
            highlight_box: '💬 Comment or DM "DEMO"',
          },
        ];

  const founderUri = getFounderDataUri();
  fs.mkdirSync(OUTPUT_DIR, { recursive: true });

  const browser = await chromium.launch({ headless: true });
  const generatedPaths = [];
  try {
    const page = await browser.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
    for (let i = 0; i < slides.length; i += 1) {
      const html = buildSlideHtml({
        slide: slides[i],
        idx: i,
        total: slides.length,
        content,
        founderUri,
      });
      await page.setContent(html, { waitUntil: 'load' });
      const slidePath = path.join(OUTPUT_DIR, `carousel_${i + 1}.png`);
      await page.screenshot({ path: slidePath });
      generatedPaths.push(slidePath);
      if (i === 0) {
        fs.copyFileSync(slidePath, path.join(OUTPUT_DIR, 'post.png'));
      }
    }
  } finally {
    await browser.close();
  }

  console.log(`[ok] Rendered ${generatedPaths.length} editorial 4:5 (1080x1350) slides.`);
}

main().catch((err) => {
  console.error(`[error] ${err.message}`);
  process.exit(1);
});
