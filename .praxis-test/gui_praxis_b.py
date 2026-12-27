"""Phase B: nach den zwei Guide-Korrekturen (eigener Titel, meta.detail weg).
Erwartung: eigener Titel in der Liste, keine invalid-details-Zeile, alle Artefakte."""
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
        page.wait_for_function("document.body.innerText.includes('Live clock (praxis test)')", timeout=30_000)
        page.wait_for_timeout(2000)

    to_list()
    txt = page.evaluate("document.body.innerText")
    out["list"] = {"eigener_titel": txt.count("Live clock (praxis test)"),
                   "fremder_titel_noch_einmal": txt.count("Plugin detail live (example)")}
    page.screenshot(path=str(HERE / "shot-p-b1-list.png"), clip=CLIP)

    page.locator("text='Live clock (praxis test)'").first.click()
    page.wait_for_timeout(4000)
    dtxt = page.evaluate("document.body.innerText")
    out["own_detail_phaseB"] = {
        "artifacts": {m: (m in dtxt) for m in ["Live section", "Ping host", "host ok"]},
        "invalid_details_row_weg": "invalid details file" not in dtxt.lower(),
        "source_pfad": "live-clock" in dtxt,
        "badge_und_section_zugleich": ("host ok" in dtxt and "Last updated" in dtxt),
    }
    page.screenshot(path=str(HERE / "shot-p-b2-ownpage.png"), clip=CLIP)
    out["ping"] = page.evaluate("""async () => {
      const t = await (await fetch('/live-clock/token')).json();
      const r = await fetch('/live-clock/ping', { headers: { 'x-live-clock-token': t.token } });
      return { status: r.status, body: await r.json() };
    }""")

    to_list()
    page.locator("text='Plugin detail live (example)'").first.click()
    page.wait_for_timeout(4000)
    etxt = page.evaluate("document.body.innerText")
    out["example_page_unberuehrt"] = {"artifacts_ok": all(m in etxt for m in ["Live section", "Ping host", "host ok"]),
                                       "kein_live_clock": "live-clock" not in etxt and "Live clock" not in etxt}
    b.close()

out["console_errors_noncredits"] = [e for e in ERRORS if "openai-credits" not in e][:10]
out["failed_responses"] = BAD[:20]
(HERE / "results-praxis-b.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2, ensure_ascii=False))
