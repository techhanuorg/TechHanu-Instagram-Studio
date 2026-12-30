import fs from 'node:fs';
import path from 'node:path';
import {
  ROOT_DIR,
  loadDotEnv,
  maskSecret,
  requireEnv,
  resolveGraphBaseUrl,
} from './lib/env.js';

loadDotEnv();

const OUTPUT_DIR = path.join(ROOT_DIR, 'output');
const CAPTION_FILE = path.join(OUTPUT_DIR, 'caption.txt');
const CONTENT_FILE = path.join(OUTPUT_DIR, 'content.json');

function parseArgs(argv) {
  const opts = {
    type: (process.env.POST_TYPE || 'reels').toLowerCase(),
    mediaUrl: (process.env.MEDIA_URL || process.env.VIDEO_URL || process.env.IMAGE_URL || '').trim(),
    caption: '',
    shareToFeed: (process.env.SHARE_TO_FEED || 'true').toLowerCase() !== 'false',
    pollIntervalMs: Number.parseInt(process.env.IG_POLL_INTERVAL_MS || '5000', 10),
    maxPolls: Number.parseInt(process.env.IG_MAX_POLLS || '36', 10),
    dryRun: false,
  };

  for (let i = 0; i < argv.length; i += 1) {
    const arg = argv[i];
    if (arg === '--dry-run') {
      opts.dryRun = true;
    } else if (arg === '--type' && argv[i + 1]) {
      opts.type = argv[++i].toLowerCase();
    } else if (arg === '--media-url' && argv[i + 1]) {
      opts.mediaUrl = argv[++i].trim();
    } else if (arg === '--caption' && argv[i + 1]) {
      opts.caption = argv[++i];
    } else if (arg === '--poll-interval' && argv[i + 1]) {
      opts.pollIntervalMs = Number.parseInt(argv[++i], 10);
    } else if (arg === '--max-polls' && argv[i + 1]) {
      opts.maxPolls = Number.parseInt(argv[++i], 10);
    } else if (arg === '--no-feed') {
      opts.shareToFeed = false;
    }
  }

  return opts;
}

function resolveCaption(cliCaption) {
  if (cliCaption.trim()) return cliCaption.trim();
  if (fs.existsSync(CAPTION_FILE)) {
    const txt = fs.readFileSync(CAPTION_FILE, 'utf8').trim();
    if (txt) return txt;
  }
  if (fs.existsSync(CONTENT_FILE)) {
    const data = JSON.parse(fs.readFileSync(CONTENT_FILE, 'utf8'));
    if (data.full_caption) return String(data.full_caption).trim();
    if (data.caption) return String(data.caption).trim();
  }
  return 'Daily Tech & GitHub Drops by @techhanu.io #techhanu #coding #github';
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function graphPost(url, params) {
  const body = new URLSearchParams();
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined && value !== null && value !== '') {
      body.set(key, String(value));
    }
  }

  const res = await fetch(url, {
    method: 'POST',
    headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
    body: body.toString(),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.error) {
    const errMsg = data?.error?.message || `HTTP ${res.status}`;
    const errCode = data?.error?.code ? ` (code ${data.error.code})` : '';
    throw new Error(`Instagram Graph API POST failed${errCode}: ${errMsg}`);
  }
  return data;
}

async function graphGet(url) {
  const res = await fetch(url);
  const data = await res.json().catch(() => ({}));
  if (!res.ok || data.error) {
    const errMsg = data?.error?.message || `HTTP ${res.status}`;
    throw new Error(`Instagram Graph API GET failed: ${errMsg}`);
  }
  return data;
}

async function pollContainerUntilFinished({ baseUrl, creationId, accessToken, pollIntervalMs, maxPolls }) {
  console.log(`[step 2/3] Polling container ${creationId} status...`);
  for (let attempt = 1; attempt <= maxPolls; attempt += 1) {
    const statusUrl = new URL(`${baseUrl}/${encodeURIComponent(creationId)}`);
    statusUrl.searchParams.set('fields', 'status_code,status');
    statusUrl.searchParams.set('access_token', accessToken);

    const statusData = await graphGet(statusUrl.toString());
    const statusCode = statusData.status_code || 'UNKNOWN';
    console.log(`[poll ${attempt}/${maxPolls}] status_code=${statusCode}`);

    if (statusCode === 'FINISHED') {
      return statusData;
    }
    if (statusCode === 'ERROR' || statusCode === 'EXPIRED') {
      throw new Error(`Media container processing failed: ${JSON.stringify(statusData)}`);
    }

    if (attempt < maxPolls) {
      await sleep(pollIntervalMs);
    }
  }

  throw new Error(`Timed out waiting for container ${creationId} to reach FINISHED status.`);
}

async function main() {
  const opts = parseArgs(process.argv.slice(2));
  if (!['reels', 'image'].includes(opts.type)) {
    throw new Error(`Invalid --type '${opts.type}'. Supported values: 'reels', 'image'.`);
  }

  const caption = resolveCaption(opts.caption);
  const accessToken = opts.dryRun
    ? (process.env.INSTAGRAM_ACCESS_TOKEN || 'DRY_RUN_TOKEN').trim()
    : requireEnv('INSTAGRAM_ACCESS_TOKEN');
  const igUserId = opts.dryRun
    ? (process.env.IG_USER_ID || 'DRY_RUN_IG_USER_ID').trim()
    : requireEnv('IG_USER_ID');

  const baseUrl = resolveGraphBaseUrl(accessToken);
  const mediaUrl = opts.mediaUrl || (opts.dryRun ? 'https://example.com/techhanu-reel-preview.mp4' : '');

  if (!mediaUrl) {
    throw new Error(
      'Missing public media URL. Pass --media-url https://... or set MEDIA_URL / VIDEO_URL / IMAGE_URL.'
    );
  }

  const containerEndpoint = `${baseUrl}/${encodeURIComponent(igUserId)}/media`;
  const containerPayload =
    opts.type === 'reels'
      ? {
          media_type: 'REELS',
          video_url: mediaUrl,
          caption,
          share_to_feed: opts.shareToFeed ? 'true' : 'false',
        }
      : {
          image_url: mediaUrl,
          caption,
        };

  console.log(`[config] Type: ${opts.type.toUpperCase()} | IG_USER_ID: ${igUserId} | Base: ${baseUrl}`);
  console.log(`[config] Token: ${maskSecret(accessToken)} | Media URL: ${mediaUrl}`);

  if (opts.dryRun) {
    console.log('\n[dry-run] Step 1/3 would POST to:', containerEndpoint);
    console.log('[dry-run] Container payload (token redacted):', JSON.stringify(containerPayload, null, 2));
    console.log(`[dry-run] Step 2/3 would poll: GET ${baseUrl}/<creation_id>?fields=status_code,status`);
    console.log(`[dry-run] Step 3/3 would POST to: ${baseUrl}/${igUserId}/media_publish`);
    console.log('\n[dry-run] Validation passed. No request was sent to Instagram.');
    return;
  }

  // Step 1: Create media container
  console.log(`[step 1/3] Creating ${opts.type.toUpperCase()} media container...`);
  const created = await graphPost(containerEndpoint, {
    ...containerPayload,
    access_token: accessToken,
  });
  const creationId = created.id;
  if (!creationId) {
    throw new Error(`Unexpected container response without id: ${JSON.stringify(created)}`);
  }
  console.log(`[ok] Created container id: ${creationId}`);

  // Step 2: Poll container status until FINISHED
  await pollContainerUntilFinished({
    baseUrl,
    creationId,
    accessToken,
    pollIntervalMs: opts.pollIntervalMs,
    maxPolls: opts.maxPolls,
  });

  // Step 3: Publish media
  console.log(`[step 3/3] Publishing container ${creationId}...`);
  const publishEndpoint = `${baseUrl}/${encodeURIComponent(igUserId)}/media_publish`;
  const published = await graphPost(publishEndpoint, {
    creation_id: creationId,
    access_token: accessToken,
  });

  console.log(`[ok] Successfully published to @techhanu.io! Media ID: ${published.id}`);

  // Optional permalink lookup
  try {
    const infoUrl = new URL(`${baseUrl}/${encodeURIComponent(published.id)}`);
    infoUrl.searchParams.set('fields', 'id,permalink');
    infoUrl.searchParams.set('access_token', accessToken);
    const info = await graphGet(infoUrl.toString());
    if (info.permalink) {
      console.log(`[ok] Live URL: ${info.permalink}`);
    }
  } catch {
    // Non-fatal if permalink field isn't immediately available
  }
}

main().catch((err) => {
  console.error(`[error] ${err.message}`);
  process.exit(1);
});
