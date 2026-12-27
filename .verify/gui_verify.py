"""Live-GUI-Verifikation fuer @local/plugin-detail-live.

Usage: python gui_verify.py <port>
Beweist (Screenshots + results.json im Ordner dieser Datei):
  1. fremde Detailseite: KEINE Live-Sektion (subject-Gate wirkt)
  2. eigene Detailseite: Markdown-Detail laedt (img ueber /api/plugin-manager/detail-file)
     und Live-Sektion zeigt Serverzeit + Host-Hits
  3. Klick auf "Refresh" aendert den Wert (Hits-Zaehler steigt)
  4. Console: Liste der JS-Fehler (soll leer sein bzw. ohne plugin-detail-live)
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

TITLE = "Plugin detail live (example)"
SECTION_MARK = "Live section"
LOG_ROWS = []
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

    def to_list(marker):
        page.goto(BASE + "/", wait_until="domcontentloaded")
        page.wait_for_timeout(6000)
        page.get_by_role("button", name="Plugins").first.click()
        page.wait_for_function(f"document.body.innerText.includes({marker!r})", timeout=30_000)

    # --- 1. Gegenprobe: lokale-llm-bench-Seite darf UNSERE Sektion nicht zeigen ---
    to_list("Plugin RPC bridge")
    page.locator("text='Plugin RPC bridge'").first.click()
    page.wait_for_timeout(3500)
    txt = page.evaluate("document.body.innerText")
    LOG_ROWS.append({"page": "foreign (Plugin RPC bridge)",
                     "our_section_present": SECTION_MARK in txt})
    page.screenshot(path=str(HERE / "shot-0-foreign-detail.png"), clip=CLIP)

    # --- 2. eigene Detailseite: Markdown + Bild + Live-Sektion ---
    to_list(TITLE)
    clicked = False
    for label in (TITLE, "@local/plugin-detail-live", "plugin-detail-live"):
        if page.locator(f"text='{label}'").count() > 0:
            page.locator(f"text='{label}'").first.click(); clicked = True; break
    # auf Sektion warten (Mount-Fetch) und auf das Detail-Bild
    try:
        page.wait_for_function(
            f"document.body.innerText.includes({SECTION_MARK!r})", timeout=20_000)
        section_ok = True
    except Exception:
        section_ok = False
    try:
        page.wait_for_function(
            "!!document.querySelector('img[src*=\"detail-file\"]')", timeout=15_000)
        img_ok = True
    except Exception:
        img_ok = False
    page.wait_for_timeout(1500)
    txt2 = page.evaluate("document.body.innerText")
    m = re.search(r"Last updated: (.+?) \u00b7 (\d+) host hits", txt2)
    before = {"section_present": section_ok, "detail_image_loaded": img_ok,
              "clicked_row": clicked,
              "last_updated": m.group(1) if m else None,
              "hits": int(m.group(2)) if m else None}
    page.screenshot(path=str(HERE / "shot-1-detail-live.png"), clip=CLIP)

    # --- 3. Refresh-Knopf: Wert muss sich aendern (Hits steigt) ---
    after = {}
    if clicked and section_ok:
        page.get_by_role("button", name="Refresh").first.click()
        page.wait_for_timeout(2500)
        txt3 = page.evaluate("document.body.innerText")
        m2 = re.search(r"Last updated: (.+?) \u00b7 (\d+) host hits", txt3)
        after = {"last_updated": m2.group(1) if m2 else None,
                 "hits": int(m2.group(2)) if m2 else None,
                 "changed": bool(m and m2 and (m.group(1) != m2.group(1)
                                               or int(m2.group(2)) > int(m.group(2))))}
        page.screenshot(path=str(HERE / "shot-2-after-refresh.png"), clip=CLIP)
    b.close()

own = [e for e in ERRORS if "plugin-detail-live" in e]
out = {"port": PORT, "foreign_page": LOG_ROWS[0], "own_detail": before,
       "after_refresh": after, "console_errors_total": len(ERRORS),
       "console_errors_mentioning_bundle": own, "console_errors_all": ERRORS[:20],
       "failed_responses": BAD_RESPONSES[:30]}
(HERE / "results.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
