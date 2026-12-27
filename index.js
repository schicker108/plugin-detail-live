/**
 * Host half of @local/plugin-detail-live v0.2: two tiny GET routes behind a
 * per-boot token handshake — the minimal auth pattern a live detail section
 * copies (see docs/CONVENTION.md §4).
 *
 * Convention points proven here:
 * - webServer is an OPTIONAL service: ctx.inject(['webServer'], …) so a shell
 *   without a web server simply gets no live data instead of a load failure.
 * - The `resource` form answers GET/HEAD only — perfect for a read-only feed.
 *   (A POST would need the raw `handler(req, res)` form; never mix them up.)
 * - Every route refuses `sec-fetch-site: cross-site` with 403. On top of that
 *   the ping requires the per-boot token: a same-origin capability the GUI
 *   page fetches once. Local processes fetch the token too — by design they
 *   are trusted territory (same rule as the plugin-rpc-bridge).
 * - The token is generated at module scope, so a Host hot-reload rotates it:
 *   the client answers a 401 by refetching the token once and retrying.
 */
import { randomBytes } from 'node:crypto';

const TOKEN_PATH = '/plugin-detail-live/token';
const PING_PATH = '/plugin-detail-live/ping';
// The client keeps this literal in sync (client.js) — client and host share
// no module system, so the header name is part of the wire contract.
const TOKEN_HEADER = 'x-plugin-detail-live-token';
const JSON_HEADERS = { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' };

let bootToken = randomBytes(16).toString('hex');
let hits = 0; // per-boot counter — the section is about freshness, not history

const refuseCrossSite = (request) => request.headers.get('sec-fetch-site') === 'cross-site'
  ? new Response('forbidden', { status: 403 }) : null;

export function apply(ctx) {
  ctx.inject(['webServer'], (wctx) => {
    // 1) The handshake: GUI pages fetch the token once and cache it in
    //    closure memory (never localStorage).
    wctx.effect(() => wctx.webServer.register({
      kind: 'exact',
      path: TOKEN_PATH,
      resource: async (request) => refuseCrossSite(request)
        || new Response(JSON.stringify({ token: bootToken }), { headers: JSON_HEADERS }),
    }));

    // 2) The data route: only answers when the token is presented.
    wctx.effect(() => wctx.webServer.register({
      kind: 'exact',
      path: PING_PATH,
      resource: async (request) => {
        const crossSite = refuseCrossSite(request);
        if (crossSite) return crossSite;
        if (request.headers.get(TOKEN_HEADER) !== bootToken) {
          return new Response(JSON.stringify({ error: 'missing or stale token' }),
            { status: 401, headers: JSON_HEADERS });
        }
        hits += 1;
        return new Response(JSON.stringify({ serverTime: new Date().toISOString(), hits }), {
          headers: JSON_HEADERS,
        });
      },
    }));
  });
}
