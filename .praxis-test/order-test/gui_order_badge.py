"""Badge-Nachmessung: 'host ok' war beim Hauptlauf noch nicht gemountet.
Warte länger, erfasse Netzwerk-Timing der token/ping-Requests und die finale
Badge-Position relativ zu A10/B90."""
import base64, hashlib, hmac, json, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54068
AUTHORITY = f"127.0.0.1:{PORT}"; BASE = f"http://{AUTHORITY}"
HERE = Path(__file__).parent
CLIP = {"x": 272, "y": 0, "width": 1168, "height": 420}

def b64u(d): return base64.urlsafe_b64encode(d).decode().rstrip("=")
secret = next(re.match(r"\s*secret:\s*(\S+)", l).group(1)
              for l in Path(r"C:\Users\Schicker\.dsh\.credentials.yaml").read_text().splitlines()
              if re.match(r"\s*secret:\s*(\S+)", l))
key = base64.urlsafe_b64decode(secret + "=" * (-len(secret) % 4))
name = "dsh-auth-" + b64u(hashlib.sha256(AUTHORITY.encode()).digest())
now = int(time.time() * 1000)
body = b64u(json.dumps({"version": 1, "authority": AUTHORITY, "issuedAt": now,
                        "expiresAt": now + 3_600_000}, separators=(",", ":")).encode())
value = f"v1.{body}." + b64u(hmac.new(key, body.encode(), hashlib.sha256).digest())

TIMINGS = []
out = {}
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_cookies([{"name": name, "value": value, "domain": "127.0.0.1", "path": "/",
                      "httpOnly": True, "secure": False, "sameSite": "Strict",
                      "expires": (now + 3_600_000) / 1000}])
    page = ctx.new_page()
    t0 = time.time()
    page.on("requestfinished", lambda r: TIMINGS.append(
        {"url": r.url.replace(BASE, ""), "s": round(time.time() - t0, 2),
         "status": r.response().status if r.response() else None})
        if any(k in r.url for k in ("/token", "/ping")) else None)

    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    page.get_by_role("button", name="Plugins").first.click()
    page.wait_for_function("document.body.innerText.includes('Plugin detail live (example)')", timeout=30_000)
    page.locator("text='Plugin detail live (example)'").first.click()
    try:
        page.wait_for_function("document.body.innerText.includes('host ok') || document.body.innerText.includes('host down')", timeout=15_000)
        out["badge_seen_after_s"] = round(time.time() - t0, 2)
    except Exception:
        out["badge_seen_after_s"] = None
    page.wait_for_timeout(1500)
    pos = page.evaluate("""() => {
      const f = {};
      for (const m of ['A10 badge', 'host ok', 'host down', 'B90 badge']) {
        const nodes = document.evaluate(`//*[contains(text(),'${m}')]`, document, null,
                                        XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
        if (nodes.snapshotLength) { const r = nodes.snapshotItem(nodes.snapshotLength - 1).getBoundingClientRect();
                                    f[m] = { x: Math.round(r.left), y: Math.round(r.top) }; }
        else f[m] = null;
      }
      return f;
    }""")
    out["badges"] = pos
    xs = sorted([k for k in ('A10 badge', 'host ok', 'host down', 'B90 badge')
                 if pos.get(k) and pos[k]['y'] == min(pos[j]['y'] for j in pos if pos.get(j))],
                key=lambda k: pos[k]['x'])
    out["badge_order_x"] = xs
    out["ping_state"] = re.findall(r"Last updated: [^(|]*", page.evaluate("document.body.innerText"))[:1]
    page.evaluate("window.scrollTo(0, 0)")
    page.wait_for_timeout(400)
    page.screenshot(path=str(HERE / "shot-o3-badge.png"), clip=CLIP)
    b.close()

out["route_timings"] = TIMINGS
(HERE / "results-order-badge.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
