"""List-Sondierung: was zeigt die Plugins-Liste, wenn zwei Bundles denselben Titel haben?"""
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

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_cookies([{"name": name, "value": value, "domain": "127.0.0.1", "path": "/",
                      "httpOnly": True, "secure": False, "sameSite": "Strict",
                      "expires": (now + 3_600_000) / 1000}])
    page = ctx.new_page()
    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    page.get_by_role("button", name="Plugins").first.click()
    page.wait_for_function("document.body.innerText.includes('Plugin detail live')", timeout=30_000)
    page.wait_for_timeout(2500)
    txt = page.evaluate("document.body.innerText")
    i = txt.find("Plugin detail live")
    print(json.dumps({
        "titel_zaehler": txt.count("Plugin detail live (example)"),
        "pkg_id_sichtbar": {"detail-live": "@local/plugin-detail-live" in txt,
                            "live-clock": "@local/live-clock" in txt},
        "umgebung": txt[max(0, i - 200): i + 400],
    }, ensure_ascii=False, indent=2))
    page.screenshot(path=str(HERE / "shot-p-a0-list.png"), clip=CLIP)
    b.close()
