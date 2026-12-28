"""Multi-Bundle order-Konkurrenz: alpha(order 10) vs example(60) vs beta(90),
alle drei auf derselben Seite, alle drei Slots. Misst DOM-Reihenfolge (x für
Inline-Slots badge/actions, y für gestapelte sections) und unterscheidet
order-Sortierung von Registrierungsreihenfolge (Install-Reihenfolge war:
example, alpha, beta — bei Insertions-Sortierung stünde example ZUERST).
"""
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
JS = """(markers) => {
  const found = {};
  for (const m of markers) {
    const xp = `//*[contains(text(),'${m}')]`;
    const nodes = document.evaluate(xp, document, null, XPathResult.ORDERED_NODE_SNAPSHOT_TYPE, null);
    if (nodes.snapshotLength === 0) { found[m] = null; continue; }
    const el = nodes.snapshotItem(nodes.snapshotLength - 1);   // innermost hit
    const r = el.getBoundingClientRect();
    found[m] = { x: Math.round(r.left), y: Math.round(r.top + window.scrollY) };
  }
  return found;
}"""

def order_by(pos, keys, axis):
    got = [k for k in keys if pos.get(k)]
    return sorted(got, key=lambda k: pos[k][axis])

with sync_playwright() as p:
    b = p.chromium.launch(headless=True)
    ctx = b.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_cookies([{"name": name, "value": value, "domain": "127.0.0.1", "path": "/",
                      "httpOnly": True, "secure": False, "sameSite": "Strict",
                      "expires": (now + 3_600_000) / 1000}])
    page = ctx.new_page()
    page.on("console", lambda m: ERRORS.append(f"[{m.type}] {m.text}") if m.type == "error" else None)
    page.on("response", lambda r: BAD.append(f"{r.status} {r.url}") if r.status >= 400 else None)

    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(6000)
    page.get_by_role("button", name="Plugins").first.click()
    page.wait_for_function("document.body.innerText.includes('Plugin detail live (example)')", timeout=30_000)
    page.locator("text='Plugin detail live (example)'").first.click()
    page.wait_for_function("document.body.innerText.includes('B90 section')", timeout=30_000)
    page.wait_for_timeout(2500)

    head = page.evaluate(JS, ["A10 badge", "host ok", "B90 badge",
                              "A10 action", "Ping host", "B90 action"])
    out["head_rects"] = head
    out["badge_order_x"] = order_by(head, ["A10 badge", "host ok", "B90 badge"], "x")
    out["action_order_x"] = order_by(head, ["A10 action", "Ping host", "B90 action"], "x")
    page.screenshot(path=str(HERE / "shot-o1-head.png"), clip=CLIP)

    page.evaluate("document.querySelector('h3') && [...document.querySelectorAll('h3')].find(e=>e.textContent.includes('A10'))?.scrollIntoView({block:'start'})")
    page.wait_for_timeout(600)
    secs = page.evaluate(JS, ["A10 section", "Live section", "B90 section"])
    out["section_rects"] = secs
    out["section_order_y"] = order_by(secs, ["A10 section", "Live section", "B90 section"], "y")
    page.screenshot(path=str(HERE / "shot-o2-sections.png"), clip=CLIP)

    # Gegenprobe: fremde Seite — keiner der Werber darf erscheinen
    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    page.get_by_role("button", name="Plugins").first.click()
    page.wait_for_function("document.body.innerText.includes('Local LLM benchmark')", timeout=30_000)
    page.locator("text='Local LLM benchmark'").first.click()
    page.wait_for_timeout(3500)
    ftxt = page.evaluate("document.body.innerText")
    out["foreign_page_clean"] = not any(m in ftxt for m in ["A10", "B90"])

    # Und: die Werber-Seiten selbst sind sauber (kein Selbst-Dumping)
    page.goto(BASE + "/", wait_until="domcontentloaded")
    page.wait_for_timeout(4000)
    page.get_by_role("button", name="Plugins").first.click()
    page.wait_for_function("document.body.innerText.includes('Order test alpha')", timeout=30_000)
    page.locator("text=Order test alpha").first.click()
    page.wait_for_timeout(3000)
    atxt = page.evaluate("document.body.innerText")
    out["alpha_own_page_clean"] = not any(m in atxt for m in ["A10 badge", "A10 section", "B90"])

    b.close()

out["console_errors"] = [e for e in ERRORS if "openai-credits" not in e][:8]
out["failed_responses"] = [u for u in BAD if "openai-credits" not in u][:8]
(HERE / "results-order.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
print(json.dumps(out, indent=2))
