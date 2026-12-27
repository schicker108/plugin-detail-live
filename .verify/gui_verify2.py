"""v0.2-Beweis: badge + head-action + live section, alle drei Slots, ohne Seitenleiste.

Usage: python gui_verify2.py <port>
Prueft:
  1. fremde Detailseite: keins unserer drei Artefakte sichtbar
  2. eigene Seite: Badge 'host ok', Action 'Ping host', Sektion mit Werten
  3. Klick auf 'Ping host' haengt den Hit-Zaehler an ('Ping host . N')
  4. Sektion-Refresh aendert Zeit/Hits
  5. Console + fehlgeschlagene Antworten werden protokolliert
"""
import base64, hashlib, hmac, json, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54068
AUTHORITY = f"127.0.0.1:{PORT}"; BASE = f"http://{AUTHORITY}"
HERE = Path(__file__).parent
CLIP = {"x": 272, "y": 0, "width": 1168, "height": 840}  # ohne Seitenleiste + ohne Toast-Zone
MARKS = ["Live section", "Ping host", "host ok", "host down"]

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
BAD_RESPONSES = []
out = {"port": PORT}

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_cookies([{"name": name, "value": value, "domain": "127.0.0.1", "path": "/",
                      "httpOnly": True, "secure": False, "sameSite": "Strict",
                      "expires": (now + 3_600_000) / 1000}])
    page = ctx.new_page()
    page.on("console", lambda m: ERRORS.append(f"[console.{m.type}] {m.text}") if m.type == "error" else None)
    page.on("pageerror", lambda e: ERRORS.append(f"[pageerror] {e}"))
    page.on("response", lambda r: BAD_RESPONSES.append(f"{r.status} {r.request.method} {r.url}") if r.status >= 400 else None)

    def to_list():
        page.goto(BASE + "/", wait_until="domcontentloaded")
        page.wait_for_timeout(6000)
        page.get_by_role("button", name="Plugins").first.click()
        page.wait_for_function("document.body.innerText.includes('Plugin RPC bridge')", timeout=30_000)

    # --- 1. Gegenprobe auf fremder Seite ---
    to_list()
    page.locator("text='Plugin RPC bridge'").first.click()
    page.wait_for_timeout(4000)
    txt = page.evaluate("document.body.innerText")
    out["foreign_page_marks"] = {m: (m in txt) for m in MARKS}
    page.screenshot(path=str(HERE / "shot-c-foreign.png"), clip=CLIP)

    # --- 2. eigene Seite: alle drei Artefakte ---
    to_list()
    page.locator("text='Plugin detail live (example)'").first.click()
    try:
        page.wait_for_function(
            "['Live section','Ping host','host ok'].every(t => document.body.innerText.includes(t))",
            timeout=25_000)
        out["own_page_all_three"] = True
    except Exception:
        out["own_page_all_three"] = False
    page.wait_for_timeout(1200)
    page.evaluate("document.scrollingElement.scrollTop = 0")
    page.wait_for_timeout(600)
    txt2 = page.evaluate("document.body.innerText")
    out["own_page_marks"] = {m: (m in txt2) for m in MARKS}
    page.screenshot(path=str(HERE / "shot-c-head.png"), clip=CLIP)

    # --- 3. Ping-host-Action: Klick haengt Hits an ---
    page.get_by_role("button", name=re.compile("^Ping host")).first.click()
    page.wait_for_timeout(2000)
    txt3 = page.evaluate("document.body.innerText")
    m = re.search(r"Ping host \u00b7 (\d+)", txt3)
    out["action_after_click"] = {"hits_shown": int(m.group(1)) if m else None}
    page.screenshot(path=str(HERE / "shot-c-head-pinged.png"), clip=CLIP)

    # --- 4. Sektion-Refresh aendert Werte ---
    section = page.locator("section").filter(has_text="Live section").last
    section.scroll_into_view_if_needed()
    page.wait_for_timeout(400)
    before = re.search(r"Last updated: (.+?) \u00b7 (\d+) host hits", txt3)
    page.get_by_role("button", name="Refresh").first.click()
    page.wait_for_timeout(2500)
    txt4 = page.evaluate("document.body.innerText")
    after = re.search(r"Last updated: (.+?) \u00b7 (\d+) host hits", txt4)
    out["section_refresh"] = {
        "before": before.groups() if before else None,
        "after": after.groups() if after else None,
        "changed": bool(before and after and before.groups() != after.groups()),
    }
    page.screenshot(path=str(HERE / "shot-c-section.png"), clip=CLIP)
    b.close()

own = [e for e in ERRORS if "plugin-detail-live" in e]
out["console_errors_total"] = len(ERRORS)
out["console_errors_mentioning_bundle"] = own
out["failed_responses"] = BAD_RESPONSES[:30]
(HERE / "results-v2.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
