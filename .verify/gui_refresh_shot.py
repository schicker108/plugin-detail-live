"""Zweitbeweis: Live-Sektion VOR und NACH dem Refresh-Klick im Bild, Console-Log dazu.

Usage: python gui_refresh_shot.py <port>
"""
import base64, hashlib, hmac, json, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54068
AUTHORITY = f"127.0.0.1:{PORT}"; BASE = f"http://{AUTHORITY}"
HERE = Path(__file__).parent
# Screenshots zeigen nur den Inhaltsbereich rechts der Seitenleiste
# (Workspaces/Credits bleiben außerhalb — Nutzerwunsch, 2026-12-27).
CLIP = {"x": 272, "y": 0, "width": 1168, "height": 900}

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

ERRORS = []
with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_cookies([{"name": name, "value": value, "domain": "127.0.0.1", "path": "/",
                      "httpOnly": True, "secure": False, "sameSite": "Strict",
                      "expires": (now + 3_600_000) / 1000}])
    page = ctx.new_page()
    page.on("console", lambda m: ERRORS.append(f"[console.{m.type}] {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: ERRORS.append(f"[pageerror] {e}"))
    BAD_RESPONSES = []
    page.on("response", lambda r: BAD_RESPONSES.append(f"{r.status} {r.request.method} {r.url}") if r.status >= 400 else None)

    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    page.get_by_role("button", name="Plugins").first.click()
    page.wait_for_function("document.body.innerText.includes('Plugin detail live (example)')", timeout=30_000)
    page.locator("text='Plugin detail live (example)'").first.click()

    # innermost section = the one that CONTAINS the Refresh button (the page
    # itself is also a <section> containing the text — .last picks ours)
    section = page.locator("section").filter(has_text="Live section").last
    section.wait_for(timeout=20_000)
    section.scroll_into_view_if_needed()
    page.wait_for_timeout(2500)
    page.screenshot(path=str(HERE / "shot-2-section-before.png"), clip=CLIP)
    before = re.search(r"Last updated: (.+?) \u00b7 (\d+) host hits",
                       page.evaluate("document.body.innerText"))

    page.get_by_role("button", name="Refresh").first.click()
    page.wait_for_timeout(2500)
    section.scroll_into_view_if_needed()  # layout shift by the late-loading markdown image
    page.wait_for_timeout(400)
    after = re.search(r"Last updated: (.+?) \u00b7 (\d+) host hits",
                      page.evaluate("document.body.innerText"))
    page.screenshot(path=str(HERE / "shot-3-section-after.png"), clip=CLIP)
    section.screenshot(path=str(HERE / "shot-3b-section-element.png"))
    b.close()

own = [e for e in ERRORS if "plugin-detail-live" in e]
out = {"before": before.groups() if before else None,
       "after": after.groups() if after else None,
       "changed": bool(before and after and (before.groups() != after.groups())),
       "console_errors_total": len(ERRORS),
       "console_errors_mentioning_bundle": own,
       "console_errors_all": ERRORS[:10],
       "failed_responses": BAD_RESPONSES[:30]}
(HERE / "results-refresh.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
