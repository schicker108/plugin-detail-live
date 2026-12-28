# plugin-detail-live — Status

Zweck: Die Konvention für **Live-Sektionen auf Plugin-Detailseiten** in DSH — einmal
dokumentiert (`docs/CONVENTION.md`) plus ein minimales, lauffähiges Beispiel-Bundle
(`@local/plugin-detail-live`), das jede Autorin kopieren kann. Gefördert aus
`publishable-tools.md` Punkt „Plugin detail pages are static markdown only" (2026-12-12).

Naming: Der vorgeschlagene Ordnername `plugin-detail-live` bleibt — er beschreibt den
Zweck (lebendige Detailseite) und kollidiert nicht mit bestehenden Bundles.

## 2026-12-27 — Recherche (Quellen am installierten DSH 0.2.x, belegt)

1. **Detailseite = statisches Markdown.**
   - `@deepseek-ai/dsh-plugin-detail` README (`…/node_modules/@deepseek-ai/dsh-plugin-detail/README.md`):
     Dokumentreihenfolge = locale `meta.detail` (Sprachkette) → Paket-README; Frontmatter
     wird entfernt; Bilder nur PNG/JPEG/GIF/WebP/AVIF/SVG, relativ zum Dokument.
   - `@deepseek-ai/dsh-plugin-manager` README Zeile 112: `readBundleDetail(name, language)`
     liest installiert aus dem Paketverzeichnis, un gecacht; Fehlersätze
     `unknown-bundle` / `invalid-language` / `detail-unavailable`.
   - `GET /api/plugin-manager/detail-file?bundle=&document=&path=` dient **nur** Bilder
     neben dem Dokument (CSP `sandbox`, `nosniff`, `no-store`, authentifizierte
     Owner-Verbindung). → Für interaktive Inhalte existiert über den Markdown-Kanal nichts.
2. **Die drei Live-Slots** (Slot-Vertrag im installierten
   `@deepseek-ai/dsh-cordis-client-runner/lib/client.js` Zeilen 1395–1437,
   Quelle `packages/client/ui-plugin-manager/src/client/slot-contract.ts:159–185`):
   - `plugins.detail.actions` — Controls am Seitenkopf, vor Schalter/Deinstallation.
   - `plugins.detail.badge` — Tags neben dem Titel, nach Version/Beta/Problem-Tags.
   - `plugins.detail.section` — Abschnitte unter dem Eigeninhalt (Bundle-Seite: nach der
     Quelle); **Eintrag zeichnet eigene Section-Hülle selbst**.
   - Alle drei: `kind: list`, `scope: root`, deklariert von `main`
     (client-ui-plugin-manager), also vorhanden, solange dieser Eintrag montiert ist.
   - Owner-Props für alle drei: `PluginDetailProps { readonly subject: PluginsSubject }`
     — „an entry renders null for a subject it has nothing for".
   - Registrierungsoptionen: `id` (Pflicht, eigener Zellschlüssel), `order`
     (aufsteigend, Default 0), `label` (string | Thunk; Thunk folgt der Locale ohne
     Re-Registrierung). Standard-Props vorhanden: `useResource`, `useRemoteAccess`,
     `useContextMenu`, Session-/Workspace-Hooks.
   - `PluginsSubject`-Shapes (praxisverifiziert in local-llm-bench v1.0.1):
     `{kind:'item', id}` | `{kind:'bundle', pkg}` | `{kind:'row', pkg, row}`.
3. **Der Anker** `_plugins\local-llm-bench\`:
   - Registrierung: `client.js:746-751` (`ctx.effect(() => ctx.slots.inject(slot, () =>
     ctx.slots.register({name,id,order,label}, Comp)), 'tag')`).
   - Subject-Gating: `client.js:738-745` (`benchOwns`); Fallstrick „Button auf JEDER
     Detailseite" = v1.0.1-Lektion (STATE.md:281-291).
   - Host-Route: `index.js:679-747` — `ctx.inject(['webServer'], wctx => wctx.effect(() =>
     wctx.webServer.register({kind:'exact', path, resource|handler})))`;
     `resource`-Form antwortet GET/HEAD nur (POST → 405, v1 Turn-4-Lektion), `handler`
     (raw req/res) für POST; `sec-fetch-site: cross-site` → 403.
   - Client-Fetch: plain same-origin `fetch('/route')` (`client.js:686`), Live-Zustand =
     React-Hooks (`useState`/Polling), Theme via `var(--dsw-alias-*)`-CSS-Variablen
     (`client.js:64-70`), Labels über `ctx.locale.register(NS, {en})` + `ctx.locale.bind(NS)`.
   - Modulformat: `window.__ModuleLoader__.load({id, factory(require)})`,
     `require('react')` aus der Browser-Modultabelle; `package.json` →
     `dsh.client = {platform:'web', immediately:true, inject:['@deepseek-ai/dsh-client-ui-plugin-manager', …]}`.
   - Client-Cache ist version-gekeyt (v1.0.1-Lektion) → client.js-Änderung erfordert
     Versions-Bump + harten Reload.
   - Loader-Patch: eine `- insert:`-Zeile (`id` + `name` + `config: {}`).
4. **Doku-Referenzen** (`dsh-doc`-Skill): `plugin-details.md` (meta.detail genau ein Bild,
   README-Fallback), `ui-plugin.md` (Modulformat, `ctx.effect`/`ctx.on` für Ressourcen,
   Factory seitefektfrei, Theme erben).

## Stand

- [x] Recherche dokumentiert (oben, alle Punkte quellbelegt)
- [x] `docs/CONVENTION.md`
- [x] Beispiel-Bundle `@local/plugin-detail-live` v0.1.0
- [x] Install + Browser-Verifikation (Screenshots)
- [x] Statuszeile in `publishable-tools.md`

## 2026-12-27 — Bau + Live-Verifikation

**Installation:** `plugin_manager install_bundle D:\DeepseekHarness\_plugins\plugin-detail-live`
→ `application: applied`, `enabled: true`, `warnings: []`, Dev-Link
`link:D:/DeepseekHarness/_plugins/plugin-detail-live`. (Der pnpm-Hinweis
„5 peer dependencies have issues" betrifft ausgelieferte Pakete, nicht uns — das Bundle
importiert nil extern.)

**Verifikation (headless Chromium, authentifiziert mit v1-Session-Cookie aus dem
Credential-Store; Skripte `.verify\gui_verify.py`, `.verify\gui_refresh_shot.py`,
Ports jeweils 54068):**

| Prüfung | Beweis |
|---|---|
| Subject-Gate: Sektion NICHT auf fremder Bundle-Seite | `results.json foreign_page.our_section_present=false`; `shot-0-foreign-detail.png` |
| Markdown-Detailseite lädt (`meta.detail` + Bild über detail-file-API) | `results.json own_detail.detail_image_loaded=true` (`img[src*="detail-file"]`); Seitenkopf + Skizze in `shot-2-after-refresh.png`/`shot-3-section-after.png` |
| Live-Sektion rendert mit Host-Werten | `shot-1-detail-live.png` („Last updated: 3:27:42 PM · 1 host hits") |
| Refresh-Knopf ändert den Wert | Runs: 1→2 (`results.json`) und 3→4 (`results-refresh.json`), Zeitstempel je +2 s; danach „8 host hits" in `shot-3-section-after.png` |
| Keine JS-Fehler von unserem Bundle | Console-Fänge beider Runs: 0 Meldungen mit `plugin-detail-live`; nur je 1–2 generische `502 Bad Gateway`-Ressourcenfehler ohne Bundle-Bezug (App-Rauschen, auch ohne unsere Seite) |

**Beobachtung am Rande (kein Fehler):** das Markdown-Bild läd nach dem ersten Sichten
und verschiebt das Layout — Vollseiten-Screenshots nach Interaktion daher erst
`scroll_into_view` auf die Sektion (so korrigiert in `gui_refresh_shot.py`).

## 2026-12-27 — v0.2.0: Zweitbeispiele (badge + action) und Token-Handschlag

Auf Nutzerwunsch nachgelegt; alle drei Punkte erledigt und gemessen:

1. **Zweitbeispiele:** [`client.js`](client.js) speist nun alle drei Slots über
   dasselbe `ownPage`-Gate — `plugins.detail.badge` (Chip „host ok", bleibt unbekannt
   `null`, flackert nicht), `plugins.detail.actions` (Knopf „Ping host", nach Klick
   „Ping host · N" im Label), `plugins.detail.section` (wie bisher). GUI-Beweis
   (`gui_verify2.py` → `results-v2.json`): auf fremder Seite keins der vier Marker
   („Live section", „Ping host", „host ok", „host down") sichtbar; auf der eigenen
   Seite alle drei da; Action-Klick zeigt `Ping host · 4`; Sektions-Refresh 3→5 Hits.
   Screenshots (ohne Seitenleiste): `shot-c-foreign/head/head-pinged/section.png`.
2. **Token-Handschlag:** Host erzeugt Per-Boot-Token (`randomBytes`, Module-Scope),
   `/plugin-detail-live/token` (403 bei cross-site) + `/ping` nur mit Header
   `x-plugin-detail-live-token` (sonst 401 mit JSON-Body); Client cacht den Token in
   Closure-Memory und retryt bei 401 genau einmal (Hot-Reload-Rotation).
   curl-Beweis: ohne Token 401 · falscher Token 401 · gültiger Token 200
   (`{"serverTime":…,"hits":1}`) · gefälschtes `sec-fetch-site: cross-site` 403.
   Der erste pwsh-`Invoke-WebRequest`-Probe-401 trug unseren JSON-Fehlerbody —
   die Route wird also direkt erreicht, kein Gateway-Zwischenschritt.
3. **502-Lärm aufgeklärt:** sämtliche fehlgeschlagenen Antworten in allen Runs sind
   `GET /openai-credits/status?refresh=1` → 502 — das Sidebar-Widget „OpenAI Credits"
   pollt ohne hinterlegten Billing-Key. Nicht unser Code; Beleg: `failed_responses`
   in `results.json` / `results-v2.json`.

Zusätzlich auf Nutzerwunsch: alle Beweis-Screenshots werden auf den Inhaltsbereich
beschnitten (`CLIP` x=272, Höhe 840 unterhalb der Toast-Zone in allen drei Skripten) —
keine Workspace-Namen, Credits oder Kosten mehr in den Belegen. Version 0.2.0
(Client-Cache ist version-gekeyt) + `set_bundle` disable→enable-Bounce für den
Host-Neuladen (Fallstrick §5.4).

## 2026-12-27 — 10-Minuten-Praxistest: Zweit-Bundle „live-clock"

Die Anleitung wurde **ohne Nachhilfe** an einem echten Zweit-Bundle getestet
(Ordner `.praxis-test\live-clock\`, bleibt installiert und ist im GUI unter
„Live clock (praxis test)" anschaubar; Ein-Klick-Deinstall möglich). Protokoll:

**Phase A — exakt die vier Guide-Schritte (copy + global rename):**
Scaffold in Sekunden (Copy von 6 Dateien, ein `.Replace()`-Durchlauf),
`install_bundle` → `applied`, `warnings: []`, pnpm „Done in 2.1s". Die Sektion
lief damit sofort. Aber die Liste zeigte **zwei Zeilen „Plugin detail live
(example)"** — gefunden: `gui_list_probe.py` → die Plugins-Liste rendert nur
Titel+Beschreibung, **keinen Paketnamen**. Und die Detailseite trug die rote
Zeile „The plugin declares an invalid details file." (kopierte `meta.detail` →
nicht existente Datei) — **console-seitig völlig still**, alle drei Slots
funktionierten trotzdem (`results-praxis-a.json`, `shot-p-a1-ownpage.png`).

**Falschalarm, korrigiert:** meine erste „Mojibake in der kopierten locale"
kam nur aus dem PS-5.1-Console-Output meiner Sonde; Bytes im File waren korrekt
UTF-8 (`E2 80 94`, nachgeprüft). Lesson: Encoding-Behauptungen nur nach
Byte-Check.

**Phase B — die zwei Korrekturen, die ein Autor nach der Fehlermeldung ohnehin macht:**
eigener Titel/Beschreibung in `locale/en.json`, `meta.detail` weggelassen,
Version 0.1.0. Ergebnis (`results-praxis-b.json`, `shot-p-b1-list.png`,
`shot-p-b2-ownpage.png`): eigener Titel genau einmal,invalid-details-Zeile weg,
Badge + Action + Sektion auf der eigenen Seite, Beispiel-Seite unberührt
(kein `live-clock`-String), Ping 200 mit eigenem Zähler.

**In die Anleitung eingearbeitet:** Schritt 1 nennt jetzt eigene Version, neuer
Schritt 2 deckt `locale/en.json` ab (Titel-Kollisions-Falle, `meta.detail`-Regel),
Schritt 3 die UTF8-Rename-Falle, Schritt 4 die Icon-Optionalität.
CONVENTION §5.8 auf die gemessene Fehlerzeile geschärft.

**Ehrliche Zeitrechnung:** Mechanik (scaffold→install→laufende Sektion) unter
5 Minuten; die gemessene Gesamtstrecke bis zum sauberen GUI-Beweis lag deutlich
darüber, weil Messtechnik (Sonden-Skripte) dabei war — die ein Autor durch zwei
Blicke ins GUI ersetzt. Unter Autorblick-Bedingungen: ~10 Minuten plausibel,
die beiden Guide-Lücken kosten ohne die jetzt eingearbeiteten Hinweise am meisten.

## 2026-12-27 — v0.3.0: Acht Sprachen, Veröffentlichung

- **Locales vollständig:** First-Party-Set am installierten `dsh-client-ui-plugin-manager`
  abgelesen (nicht auf die Doku verlassen): **de en es fr ja pt ru zh** — gemessen,
  nicht geraten. `locale/*.json` (meta) + alle acht Dictionaries in `client.js`
  registriert (EN ist Fallback). Dieses GUI läuft englisch, der Beweis lief daher in
  EN; die Mechanik pro Sprache ist `ctx.locale`-Eigenleistung.
- **Re-Verifikation v0.3.0** (`gui_verify2`, neu geladen): Gate aus (alle Marker
  false), eigene Seite alle drei Artefakte, Action-Click hits=10, Sektion 9→11,
  keine Bundle-Console-Fehler — nur das bekannte Credits-502.
- **Praxistest-Bundle deinstalliert** (Auftrag: „wenn nicht mehr gebraucht, weg"):
  Erster `remove_bundle`-Lauf schlug fehl mit pnpm „Failed to save the manifest file:
  Access is denied (os error 5)" — ACL und Read-only waren sauber, der node_modules-Link
  war bereits weg; zweiter Lauf: `applied` in 91 ms.Transient, nicht reparaturbedürftig.
  Der Beweis-Ordner `.praxis-test\` bleibt auf der Platte und geht **mit ins Repo**.
- **Veröffentlicht:** `git init -b main` → Commit `6fbd5bd` → **github.com/schicker108/
  plugin-detail-live** (PUBLIC, Topics `dsh-plugin` + `dsh-bundle`, Stil der
  Schwester-Repos). Der Push aus der Sandbox heraus scheiterte an Git-Hilfsprozessen
  (sh.exe „couldn't create signal pipe, Win32 error 5") — mit Erweiterung gepusht,
  lokale und ferne SHA identisch geprüft.

Damit sind die beiden offenen Veröffentlichungspunkte (git remote, mehr Locales)
erledigt. Offen bleibt der macOS/Linux-Run und die Multi-Bundle-`order`-Konkurrenz
(stehen im README unter „Nicht bewiesen").

## 2026-12-28 — order-Konkurrenz gemessen; Linux-Run steht aus

- **Testdesign:** zwei Wegwerf-Bundles `@local/order-alpha` (order 10) und
  `@local/order-beta` (order 90), je drei Slot-Registrierungen, beide gated nur auf
  die Beispiel-Seite (order 60). Install-Reihenfolge war example → alpha → beta —
  bei blinder Insertions-Sortierung müsste example überall vorn stehen.
- **Ergebnis (alle drei Slots, `results-order.json` + `results-order-badge.json`):**
  badges x: A10 687 < host ok 766 < B90 840; actions x: A10 902 < Ping host 997 <
  B90 1085; sections y: 536 < 651 < 798. **`order` gewinnt über Bundle-Grenzen
  hinweg, Install-Reihenfolge irrelevant.** Fremde Seite (local-llm-bench) und die
  Werber-Eigenseiten bleiben marker-frei — Gate trägt auch dreifach.
- **Nebenbefund Fetch-Verzögerung:** der Mount-Fetch des Badges brauchte im ersten
  Messlauf >4 s („not yet", Badge null), Nachlauf: token-Antwort nach 14 s Wandzeit
  bei sonst sofortiger Route (curl-Messung). Erklärungsannahme: Verbindungs-Pool des
  Browsers unter Seitenlast. Die stumme Badge-Bauform hat es sang- und klanglos
  absorbiert — in §4 als Zeitbudget-Hinweis festgehalten; kein Timeout-Code.
- **Reinigung:** beide Werfer deinstalliert (applied, 912/399 ms), Beispiel-Seite
  danach regressionsfrei (`own_page_all_three`, Gate zu, keine Bundle-Fehler).
  Beweismaterial bleibt unter `.praxis-test/order-test/` im Repo.
- **macOS/Linux-Run:** bleibt offen. Diese Kiste hat weder WSL-Distribution noch
  Docker (`wsl -l` und `docker` jeweils verneint); ein echter Linux-Beweis braucht
  eine installierte Distro (z. B. `wsl --install -d Ubuntu`) — Zustimmung des
  Besitzers vorausgesetzt, dann: Bundle-Code unter echtem Linux-Node laden, Routen
  über echte Sockets prüfen. Behauptet wird bis dahin nichts.
