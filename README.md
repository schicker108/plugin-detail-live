# plugin-detail-live

**Die Konvention für lebendige Plugin-Detailseiten in DSH — einmal erklärt, einmal
vorführbar.** Details: [`docs/CONVENTION.md`](docs/CONVENTION.md).

Dieses Bundle ist beides: die Doku **und** das kleinste lauffähige Beispiel. Seine
eigene Detailseite (**Plugins → „Plugin detail live (example)"**) zeigt lebendige
Inhalte in allen drei Slots der Seite: ein **„host ok"**-Badge am Titel, einen
**„Ping host"**-Knopf im Seitenkopf und unter dem statischen Markdown eine
Live-Sektion „Last updated: <Serverzeit> · N host hits" mit **Refresh**-Knopf. Die
Datenroute sitzt hinter einem Per-Boot-**Token-Handschlag**. Alles läuft über genau
den Slot-Mechanismus, den auch `local-llm-bench` für seinen Benchmark-Knopf benutzt.

## So bekommst du in 10 Minuten eine Live-Sektion in dein Plugin

Annahme: dein Bundle existiert schon (Sonstiges: `dsh-doc`-Skill,
`templates/decoration/`). Du änderst/brauchst **5 Stellen** — diese Reihenfolge ist
der gemessene Praxistest-Pfad (2026-12-27, zweites Bundle „live-clock" von Hand
gebaut; die beiden typischen Stolperer stehen jetzt als Schritt 1 und 2 drin):

**1. `package.json` — Client-Hälfte deklarieren, eigene Version setzen** (2 Minuten):

```json
"type": "module",
"exports": { ".": "./index.js", "./client": "./client.js" },
"dsh": {
  "bundle": { "patch": "./cordis.patch.yml" },
  "client": { "platform": "web", "immediately": true,
              "inject": ["@deepseek-ai/dsh-client-ui-plugin-manager"] }
}
```

Beim Kopieren aus diesem Bundle: `version` auf dein `0.1.0` setzen (die Beispiel-
Version mitzunehmen ist harmlos, aber verwirrend) und `name` auf `@local/dein-bundle`.

**2. `locale/en.json` — eigener Titel, ehrliche `meta.detail`** (2 Minuten):
Die Plugins-Liste zeigt **nur Titel + Beschreibung, keinen Paketnamen** — wer den
Beispiel-Titel lässt, kann sein Bundle nicht mehr vom Beispiel unterscheiden.
`meta.detail` nur setzen, wenn die Datei wirklich im Paket liegt, sonst **weglassen**:
eine Zeiger-Insel auf eine fehlende Datei zeigt die Seite rot als
„The plugin declares an invalid details file." (console-seitig völlig still).
Selbsttest hier schon: Plugins-Liste öffnen — **der eigene Titel muss genau einmal
sichtbar sein**, sonst kollidiert er (die Liste zeigt keinen Paketnamen).

**3. `client.js` — kopieren und 3 Dinge anpassen** (3 Minuten):
kopiere [`client.js`](./client.js) und ersetze überall
`plugin-detail-live` → deinen Bundle-Id / `@local/dein-bundle`, sowie den
EN-Textblock. Script-Renames in PowerShell: mit `-Encoding UTF8` lesen/schreiben,
sonst zerlegst du dir Nicht-ASCII-Texte. Der Rest ist das Muster, das du nicht anfassen musst:

- `window.__ModuleLoader__.load({ id, factory(require) })` — React via `require('react')`,
  **keine** `@deepseek-ai/*`-Importe.
- `ownPage(subject)`-Gate — ohne das erscheint deine Sektion auf JEDEM Plugin.
- `ctx.slots.inject('plugins.detail.section', () => ctx.slots.register({name, id, order, label}, Comp))`
  in `ctx.effect` — für den Knopf im Seitenkopf und das Badge am Titel dieselbe
  Zeile mit `plugins.detail.actions` bzw. `plugins.detail.badge` (dieses Bundle
  spielt alle drei durch).
- `fetchPing()` mit Token-Handschlag: Token einmal holen, in Closure-Memory cachen,
  bei 401 genau einmal nachholen und erneut versuchen.

**4. Host-Route, falls die Sektion Daten vom Rechner braucht** (2 Minuten):
kopiere [`index.js`](./index.js). Zwei Routen: `/token` (Per-Boot-Token, weist
cross-site ab) und die Datenroute, die nur mit Token-Header antwortet. Wichtig:
`resource` = GET nur; POST braucht die Rohform `handler(req, res)`. Client-seitig
genügt `fetch()` + Header — selbe Origin, kein Cookie-Trick. Ein `icon.svg` ist
optional; ohne zeigt die Liste den Platzhalter und der Installer meldet keine Warnung.

**5. Version bumpen, neu laden, prüfen** (1 Minute):
`client.js`-Änderungen sind version-gekeyt — `version` erhöhen, GUI hart neu laden
(Ctrl+Shift+R), Detailseite öffnen. Gegenprobe: eine **andere** Plugin-Detailseite
öffnen — dort darf nichts von dir erscheinen.

## Was dieses Bundle beweist (und was nicht)

Bewiesen am laufenden GUI (2026-12-27, v0.2.0; Screenshots und Messprotokolle in
`STATE.md` bzw. `.verify\`): alle drei Slots — Badge, Kopf-Knopf (zeigt nach Klick
den Hit-Zähler), Live-Sektion — rendern **nur auf der eigenen Seite** (Gegen-Screenshot
auf einer anderen Bundle-Seite: nichts sichtbar), die Markdown-Detailseite lädt samt
`detail-file`-Bild, beide Knöpfe ändern nachweislich Werte, und die Console bleibt
frei von Fehlern dieses Bundles. Der Token-Handschlag ist HTTP-seitig abgeklopft:
ohne/falscher Token 401, gültiger Token 200, gefälschtes `sec-fetch-site: cross-site`
403. Einziger Console-Lärm in allen Runs war das unrelated 502-Polling des
`/openai-credits/status`-Widgets (identifiziert, nicht unser Code).

Nicht bewiesen: macOS/Linux-Run. Bewiesen dagegen die Multi-Bundle-Konkurrenz:
Drei Bundles mit `order` 10/60/90 auf derselben Seite landen in genau dieser
DOM-Reihenfolge in allen drei Slots, unabhängig von der Install-Reihenfolge
(`.praxis-test/order-test/`, `results-order*.json`). Die Locale deckt alle acht
First-Party-Sprachen ab (Set am installierten
`dsh-client-ui-plugin-manager` gemessen: de en es fr ja pt ru zh); erwiesen ist der
Run in GUI-Sprache — die anderen Dictionaries laufen über `ctx.locale`-Auswahl mit
EN als Fallback.

## Dateien

| Datei | Zweck |
|---|---|
| `docs/CONVENTION.md` | die Konvention — Slot-Vertrag, Registrierung, Live-Daten, Fallstricke |
| `client.js` | das Kopiervorbild: Gate + Registrierungen für alle drei Slots + Token-Fetch |
| `index.js` | Minimal-Host: GET-`resource`-Routen mit Per-Boot-Token-Handschlag |
| `cordis.patch.yml` | Loader-Zeile (insert, `config: {}`) |
| `locale/en.json` | `meta.title/description/detail` — speist die statische Seite |
| `docs/DETAIL.md` + `docs/preview.svg` | das eine Bild, das `meta.detail` verlangen darf |
| `STATE.md` | Recherche-Belege (Quellenpfade) und Verifikations-Log |

Lizenz: MIT. Abhängigkeiten: keine (Host: node built-ins; Client: `require('react')`).
