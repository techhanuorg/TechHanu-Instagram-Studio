import { loadDotEnv, maskSecret, requireEnv, resolveGraphBaseUrl } from './lib/env.js';

loadDotEnv();

async function fetchJson(url) {
  const res = await fetch(url);
  const data = await res.json().catch(() => ({}));
  return { ok: res.ok, status: res.status, data };
}

async function main() {
  const accessToken = requireEnv('INSTAGRAM_ACCESS_TOKEN');
  const igUserId = (
    process.env.INSTAGRAM_BUSINESS_ACCOUNT_ID ||
    process.env.INSTAGRAM_ACCOUNT_ID ||
    process.env.IG_USER_ID ||
    ''
  ).trim();
  const version = (process.env.INSTAGRAM_GRAPH_API_VERSION || 'v21.0').trim();
  const preferredBase = resolveGraphBaseUrl(accessToken);

  console.log('[test] Checking Instagram Graph API credentials...');
  console.log(`[test] Token: ${maskSecret(accessToken)} | Preferred base: ${preferredBase}`);

  // 1) Try graph.instagram.com/v21.0/me (Instagram Login tokens)
  const igMeUrl = new URL(`https://graph.instagram.com/${version}/me`);
  igMeUrl.searchParams.set('fields', 'id,username');
  igMeUrl.searchParams.set('access_token', accessToken);

  const igMe = await fetchJson(igMeUrl.toString());
  if (igMe.ok && igMe.data?.id) {
    console.log('[ok] graph.instagram.com /me succeeded:', {
      id: igMe.data.id,
      username: igMe.data.username || '(not returned)',
    });
  } else {
    console.log(
      `[info] graph.instagram.com /me returned HTTP ${igMe.status}: ${igMe.data?.error?.message || 'Not an Instagram-login token'}`
    );
  }

  // 2) Try graph.facebook.com/v21.0/{IG_USER_ID} (Meta Graph API tokens starting with EAA...)
  if (igUserId) {
    const fbUserUrl = new URL(`https://graph.facebook.com/${version}/${encodeURIComponent(igUserId)}`);
    fbUserUrl.searchParams.set('fields', 'id,username,name,followers_count,media_count');
    fbUserUrl.searchParams.set('access_token', accessToken);

    const fbUser = await fetchJson(fbUserUrl.toString());
    if (fbUser.ok && fbUser.data?.id) {
      console.log('[ok] graph.facebook.com /{IG_USER_ID} succeeded:', fbUser.data);

      // Check granted permissions for Meta Graph API tokens
      const permUrl = new URL(`https://graph.facebook.com/${version}/me/permissions`);
      permUrl.searchParams.set('access_token', accessToken);
      const permRes = await fetchJson(permUrl.toString());
      if (permRes.ok && Array.isArray(permRes.data?.data)) {
        const granted = permRes.data.data
          .filter((p) => p.status === 'granted')
          .map((p) => p.permission);
        console.log('[ok] Granted permissions:', granted.join(', '));
        const required = ['instagram_basic', 'instagram_content_publish'];
        const missing = required.filter((r) => !granted.includes(r));
        if (missing.length > 0) {
          console.warn(`[warn] Missing recommended publishing permissions: ${missing.join(', ')}`);
        }
      }
      return;
    }

    console.log(
      `[info] graph.facebook.com /{IG_USER_ID} returned HTTP ${fbUser.status}: ${fbUser.data?.error?.message || 'Request failed'}`
    );
  }

  if (!igMe.ok) {
    console.error('[error] Instagram API connection test failed on all endpoints.');
    process.exit(1);
  }
}

main().catch((err) => {
  console.error(`[error] ${err.message}`);
  process.exit(1);
});
