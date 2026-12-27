"""Phase A (fort): die live-clock-Detailseite oeffnen und die kaputte meta.detail
observeiren. Zeile erkennbar an der kaputten Description (Mojibake), Sicherheit
ueber den Source-Pfad auf der Detailseite."""
import base64, hashlib, hmac, json, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 54068
AUTHORITY = f"127.0.0.1:{PORT}"; BASE = f"http://{AUTHORITY}"
HERE = Path(__file__).parent
CLIP = {"x": 272, "y": 0, "width": 1168, "height": 840}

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

ERRORS, BAD = [], []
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
    page.on("response", lambda r: BAD.append(f"{r.status} {r.request.method} {r.url}") if r.status >= 400 else None)

    def to_list():
        page.goto(BASE + "/", wait_until="domcontentloaded")
        page.wait_for_timeout(5000)
        page.get_by_role("button", name="Plugins").first.click()
        page.wait_for_function("document.body.innerText.includes('Plugin detail live')", timeout=30_000)
        page.wait_for_timeout(2000)

    def open_title_row(nth):
        to_list()
        page.locator("text='Plugin detail live (example)'").nth(nth).click()
        page.wait_for_timeout(4000)
        return page.evaluate("document.body.innerText")

    # Welche der beiden Titel-Zeilen ist die live-clock? Source-Pfad verrat es.
    for nth in (0, 1):
        txt = open_title_row(nth)
        if "live-clock" in txt:
            out["zeile_getroffen"] = {"nth": nth}
            break
    else:
        out["zeile_getroffen"] = None

    if out["zeile_getroffen"]:
        out["own_detail_phaseA"] = {
            "artifacts": {m: (m in txt) for m in ["Live section", "Ping host", "host ok", "host down"]},
            "source_pfad": bool(re.search(r"link:[^\\]*live-clock", txt)),
            "detail_fehler_sichtbar": ("not found" in txt.lower() or "missing" in txt.lower()
                                        or "failed" in txt.lower() and "Failed: HTTP" in txt),
            "markdown_oder_fehler_ausschnitt": (lambda t: t[t.lower().find("not found") - 60:t.lower().find("not found") + 80]
                                                 if "not found" in t.lower() else None)(txt),
        }
        page.screenshot(path=str(HERE / "shot-p-a1-ownpage.png"), clip=CLIP)
        out["ping_own_routes"] = page.evaluate("""async () => {
          const tr = await fetch('/live-clock/token');
          const t = await tr.json().catch(() => null);
          const pr = await fetch('/live-clock/ping', { headers: { 'x-live-clock-token': (t && t.token) || '' } });
          return { token_status: tr.status, ping_status: pr.status, ping_body: await pr.json().catch(() => null) };
        }""")
    b.close()

out["console_errors_noncredits"] = [e for e in ERRORS if "openai-credits" not in e][:10]
out["failed_responses"] = BAD[:20]
(HERE / "results-praxis-a.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2, ensure_ascii=False))
