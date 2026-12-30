import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
export const ROOT_DIR = path.resolve(__dirname, '../..');

/**
 * Load variables from local .env without overriding already-set process.env values.
 */
export function loadDotEnv(envPath = path.join(ROOT_DIR, '.env')) {
  if (!fs.existsSync(envPath)) return;
  const lines = fs.readFileSync(envPath, 'utf8').split(/\r?\n/);
  for (const rawLine of lines) {
    const line = rawLine.trim();
    if (!line || line.startsWith('#')) continue;
    const eqIdx = line.indexOf('=');
    if (eqIdx <= 0) continue;
    const key = line.slice(0, eqIdx).trim();
    let val = line.slice(eqIdx + 1).trim();
    if (
      (val.startsWith('"') && val.endsWith('"')) ||
      (val.startsWith("'") && val.endsWith("'"))
    ) {
      val = val.slice(1, -1);
    }
    if (key && !(key in process.env)) {
      process.env[key] = val;
    }
  }
}

/**
 * Resolve the Instagram Graph API base URL from env or token prefix.
 * - EAA... tokens use Meta Graph API (graph.facebook.com)
 * - IGAA... / IGQ... tokens use Instagram Login API (graph.instagram.com)
 */
export function resolveGraphBaseUrl(accessToken = '') {
  const explicit = (process.env.INSTAGRAM_GRAPH_BASE_URL || '').trim().replace(/\/+$/, '');
  if (explicit) return explicit;

  const version = (process.env.INSTAGRAM_GRAPH_API_VERSION || 'v21.0').trim();
  const host = accessToken.startsWith('EAA') ? 'graph.facebook.com' : 'graph.instagram.com';
  return `https://${host}/${version}`;
}

export function requireEnv(name) {
  const value = (process.env[name] || '').trim();
  if (!value) {
    throw new Error(`Missing required environment variable: ${name}`);
  }
  return value;
}

export function maskSecret(secret = '') {
  if (!secret || secret.length <= 10) return '***';
  return `${secret.slice(0, 4)}...${secret.slice(-4)}`;
}
