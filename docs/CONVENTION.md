# Konvention: Live-Sektionen auf Plugin-Detailseiten

Stand: 2026-12-27 (v0.2), verifiziert gegen das installierte DSH (0.2.x-Zweig dieser
Maschine) und bewiesen am Beispiel-Bundle `@local/plugin-detail-live` in diesem Ordner —
inzwischen über **alle drei** Detail-Slots (Badge „host ok", Kopf-Knopf „Ping host",
Live-Karte) inklusive Token-Handschlag der Datenroute.
Jeder Punkt ist entweder zitiert aus DSH-Doku/Quelle (Pfad genannt) oder am Beispiel
verifiziert. Alles andere steht nicht drin.

## 1. Was die Detailseite heute ist

Eine Detailseite (**Plugins → Bundle öffnen**) zeigt:

1. Titel, Version, Tags, Ein-/Ausschalter, Deinstallation — vom Host gezeichnet.
2. **Statisches Markdown**: `readBundleDetail()` (`@deepseek-ai/dsh-plugin-manager`
   README, „Bundle detail documents") wählt zuerst `meta.detail` aus der
   Locale-Sprachkette, sonst das Paket-`README.md`; ohne beides: nichts
   (`{status:'none'}`). Kein Caching — ein reinstalliertes Bundle zeigt sofort sein
   Dokument. Frontmatter wird entfernt.
3. **Bilder** neben dem Markdown bedient `GET /api/plugin-manager/detail-file?bundle=&document=&path=`
   — ausschließlich PNG/JPEG/GIF/WebP/AVIF/SVG aus dem Paket, mit `CSP: sandbox`,
   `nosniff`, `no-store`, nur für authentifizierte Owner-Verbindungen.
   **Dieser Kanal kann kein Lebendiges transportieren.**

Alles Interaktive läuft deshalb über drei Client-Slots (Slot-Vertrag:
`@deepseek-ai/dsh-cordis-client-runner/lib/client.js`, Quelle
`packages/client/ui-plugin-manager/src/client/slot-contract.ts`):

| Slot | Ort | Konventions-Use |
|---|---|---|
| `plugins.detail.actions` | Seitenkopf, vor Schalter/Deinstallation | Aktionsknopf („Jetzt ausführen") |
| `plugins.detail.badge` | Tags neben dem Titel | Status-Chip („läuft", „v2 verfügbar") |
| `plugins.detail.section` | unter dem Eigeninhalt (Bundle-Seite: nach der Quelle) | **eigentliche Live-Sektion** |

Alle drei: `kind: list`, `scope: root`, deklariert vom `main`-Eintrag von
client-ui-plugin-manager — existieren, solange die Plugins-UI montiert ist
(d. h. immer auf einer Detailseite). **Alle drei sind an diesem Bundle durchgespielt
und per Screenshot bewiesen** (Badge/Action: `shot-c-head.png`, Sektion:
`shot-c-section.png`, Fremd-Seite frei davon: `shot-c-foreign.png`).

## 2. Welche Dateien ein Plugin braucht

```
mein-plugin/
  package.json        ← dsh.bundle.patch + dsh.client (platform/inject) + exports "./client"
  cordis.patch.yml    ← eine - insert: Zeile (id + name + config: {})
  index.js            ← Host-Hälfte: export function apply(ctx) { … }   (no-op erlaubt)
  client.js           ← Client-Hälfte: window.__ModuleLoader__.load({id, factory})
  locale/en.json      ← meta.title / meta.description / meta.detail
  docs/DETAIL.md      ← genau eine Bildzeile (if meta.detail deklariert)
  icon.svg
  LICENSE
```

`package.json` — der entscheidende Teil (Muster: `local-llm-bench/package.json`):

```json
{
  "type": "module",
  "exports": { ".": "./index.js", "./client": "./client.js", "./icon": "./icon.svg" },
  "dsh": {
    "bundle": { "patch": "./cordis.patch.yml" },
    "client": {
      "platform": "web",
      "immediately": true,
      "inject": ["@deepseek-ai/dsh-client-ui-plugin-manager"]
    }
  }
}
```

`dsh.client.inject` auf `@deepseek-ai/dsh-client-ui-plugin-manager` stellt sicher, dass
die Slots der Detailseite existieren, bevor unser `apply` läuft. Das ist **kein
Import** — Bundles dürfen weiterhin keine `@deepseek-ai/*`-Pakete importieren
(ERR_MODULE_NOT_FOUND, publishable-tools.md §Publishing notes). `React` kommt aus der
Browser-Modultabelle via `require('react')`.

## 3. Die Registrierung (das Herzstück, 15 Zeilen)

```js
window.__ModuleLoader__.load({
  id: '@local/plugin-detail-live',
  factory(require) {
    const React = require('react');
    const h = React.createElement;
    let translate = (k) => k;

    // GATE: Die Slots füttern JEDEN Eintrag mit dem subject der offenen Seite.
    // Ohne Gate erscheint die Sektion auf JEDEM Plugin (verifizierter Unfall,
    // local-llm-bench v1.0.1). subject-Shapes:
    //   {kind:'item', id} | {kind:'bundle', pkg} | {kind:'row', pkg, row}
    const ownPage = (subject) => {
      if (!subject) return false;
      if (subject.kind === 'item') return subject.id === 'plugin-detail-live';
      const pkgName = subject.pkg && subject.pkg.name;
      if (pkgName) return pkgName === '@local/plugin-detail-live';
      return !!(subject.row && subject.row.rowId === 'plugin-detail-live');
    };

    function LiveSection() { /* React-Komponente, s. Beispiel */ }
    const Scoped = (props) => (ownPage(props && props.subject) ? LiveSection() : null);

    return {
      inject: ['slots', 'locale'],
      apply(ctx) {
        ctx.effect(() => ctx.locale.register(NS, { en: EN }), 'mein-plugin: dictionaries');
        translate = ctx.locale.bind(NS);
        ctx.effect(() => ctx.slots.inject('plugins.detail.section', () => ctx.slots.register({
          name: 'plugins.detail.section',
          id: 'mein-plugin',          // eigener Zellschlüssel; niemals ausgelieferte ids recyceln
          order: 60,                  // aufsteigend, Default 0; über Bundle-Grenzen
                                      //   gemessen: 10/60/90 dreier Bundles landen in
                                      //   genau dieser DOM-Reihenfolge, unabhängig von
                                      //   der Install-Reihenfolge (order-test 2026-12-28)
          label: () => translate('sectionTitle'), // Thunk folgt der Locale ohne Re-Registrierung
        }, Scoped)), 'mein-plugin: detail section');
      },
    };
  },
});
```

Regeln, die der Slot-Vertrag vorgibt:

- **Eigenes `id`** wählen; ein frisches id erscheint neben den ausgelieferten Einträgen,
  ein ausgeliefertes id **ersetzt** diesen Eintrag.
- Für fremde Subjects **`null` rendern** (Contract-Text: „an entry renders null for a
  subject it has nothing for") — deshalb das Gate, nicht Weg-Registrieren.
- `plugins.detail.section`: **die Section-Hülle (Überschrift, Rand, Abstand) gehört dem
  Eintrag**, der Owner liefert sie nicht.
- registration nur innerhalb `ctx.effect` — der Loader verwaltet die Lebensdauer;
  eigene Ressourcen (Timer, Listener) ebenfalls in `ctx.effect`/`ctx.on` mit
  Cleanup-Rückgabe. Die Factory selbst bleibt seitefektfrei (`dsh-doc/ui-plugin.md`).

Zwei Entwurfsregeln, die dieses Bundle vertritt (bewusst entschieden, nicht Zufall):

- **Ein Eintrag zeigt nur, was er selbst geholt hat.** Kein geteilter Anzeige-State
  zwischen Slot-Einträgen — die Lebensdauern der Slots unterscheiden sich, und ein
  geteilter Modul-Cache überlebt Remounts und Host-Neustarts als falsche Faktizität.
  Der Kopf-Knopf bleibt nach einem Reload darum stumm, bis er geklickt wird; Badge
  und Sektion holen ihre Werte ohnehin beim Mount. (Geteilt werden darf
  Infrastruktur wie der Token-Cache — das ist keine Anzeige, das ist Leitung.)
- **Sichtbarer Fehler statt Silent Failure.** Der Badge verschwindet bei
  Host-Ausfall nicht, er sagt „host down" (grauer Punkt, nicht rot — rot gehört
  den Inline-Fehlern der Sektion). Ein Health-Signal, das Ausfall versteckt,
  lügt; und „null nur für fremde Subjects" heißt nicht „null bei Problemen".

## 4. Was sich wie aktualisieren darf (Live-Daten)

- **Zustand** ist gewöhnlicher React-State (`useState`/`useEffect`) im Slot-Eintrag —
  der SlotMechanismus re-rendert, der Host weiß davon nichts.
- **Daten vom Host** holt ein eigene Route über den Webserver-Dienst (optionales
  Service-Inject, Muster `local-llm-bench/index.js:679-747`):

  ```js
  export function apply(ctx) {
    ctx.inject(['webServer'], (wctx) => wctx.effect(() => wctx.webServer.register({
      kind: 'exact',
      path: '/mein-plugin/ping',
      resource: async (request) => {                    // resource-Form: NUR GET/HEAD!
        if (request.headers.get('sec-fetch-site') === 'cross-site')
          return new Response('forbidden', { status: 403 });
        return new Response(JSON.stringify({ serverTime: new Date().toISOString() }),
          { headers: { 'content-type': 'application/json', 'cache-control': 'no-store' } });
      },
    })));
  }
  ```

- Client-seitig genügt **plain same-origin `fetch('/mein-plugin/ping')`** — die GUI
  selbst ist die authentifizierte Origin; kein Token handzuhaben.
- **POST/PUT … nicht mit `resource`** — diese Form antwortet GET/HEAD und sonst 405
  (verifizierter Unfall, local-llm-bench v1 turn 4). Für POST die Rohform
  `handler: async (req, res) => { … }` mit eigenem Body-Parsing und `405 + allow`
  für falsche Methoden.
- Always-on-Polling nur, solange sichtbar; sonst button-getrieben. Kein
  `localStorage`-Zwang — wer Zustand über Reloads halten will, nimmt Host-Seite
  (In-Memory reicht für ein Boot) oder eine Config-Service-Sektion.
- **Selfcheck beim Mount:** jeder Live-Eintrag holt beim Mount einmal seine eigene
  Route (im Beispiel tun das Badge und Sektion beide; die Zähler des Beispiels
  springen ohne jeden Klick). Das ist kein Datenwahn, sondern der einzige
  Fehlerkanal, den man selbst besitzt: Die Detailseite selbst ist fehlerleise —
  eine kaputte `meta.detail` wie eine fehlende Route erzeugen **nichts im
  Console-Log** (§5.8, gemessen). Nur der eigenen Fetch merkt Host- oder
  Routenprobleme früh genug, um sie sichtbar zu melden („host down").
- Zeitbudget realistisch halten: Beim Seitenaufbau teilt sich der eigene Fetch den
  Verbindungs-Pool mit dem Rest des GUI — im order-Test brauchte ein Token-Fetch
  **14 s** bei sonst sofortiger Route (curl: Sofortantwort). Genau dafür ist der
  Badge bis zum Ergebnis stumm und die Sektion zeigt „not yet" statt Spinner oder
  Zeitlimit — kein Timeout-Code nötig, die Bauform absorbiert das.

### Token-Handschlag (wenn `sec-fetch-site` allein nicht genügt)

Für read-only-harmlose Daten (Serveruhr, Uptime) genügt der Cross-site-Guard.
**Alles, was Zustand verändert oder personenbezogene Daten, Dateipfade oder
Systemkenntnisse nach außen trägt, bekommt einen Per-Boot-Token** — das Muster, das
`_plugins\plugin-rpc-bridge\` etabliert hat, in Miniatur (beides in [`index.js`](../index.js)):

- Host: `randomBytes` im Module-Scope; Route `GET /dein-plugin/token` (403 bei
  cross-site, sonst 200); die Datenroute antwortet nur mit korrektem Header
  (hier `x-plugin-detail-live-token`), sonst 401 mit JSON-Fehlerbody.
- Client: Token einmal holen, in **Closure-Memory** cachen (nie localStorage),
  bei **401 genau einmal** nachholen und erneut versuchen — damit ist auch die
  Token-Rotation nach Host-Hot-Reload abgefangen (Muster aus dem Bridge-README).
- HTTP-seitig an diesem Bundle bewiesen: ohne Token 401, falscher Token 401,
  validierter Token 200, gefälschtes `sec-fetch-site: cross-site` 403
  (curl-Protokoll in STATE.md). Der Token ist eine **Same-Origin-Fähigkeit der
  GUI-Seite**, kein Geheimnis gegen lokale Prozesse — lokale Prozesse sind
  bereits vertrauenswürdig (sie können ohnehin den Host kontrollieren).

## 5. Fallstricke (jeder hier schon real passiert)

1. **Gate fehlt** → Sektion/Button auf *jeder* Detailseite. (local-llm-bench v1.0.1)
2. **Client-Cache ist version-gekeyt** → jede Änderung an `client.js` braucht einen
   `version`-Bump in `package.json` **und** harten Reload (Ctrl+Shift+R) der GUI.
3. **POST auf `resource`-Route** → 405; `handler`-Form nehmen. (§4)
4. **Host-Code ändert sich, Route reagiert nicht** → Host-Modul eventuell nicht neu
   geladen; `plugin_manager set_bundle` (disable→enable) erzwingt den Neuladen.
5. **`@deepseek-ai/*`-Importe** im Bundle → ERR_MODULE_NOT_FOUND beim Installieren.
   Null Abhängigkeiten, nur node built-ins (Host) + `require('react')` (Client).
6. **Sichtbarer Text hart verdrahtet** → über `ctx.locale.register(NS, {en})` +
   `ctx.locale.bind(NS)`; `label` als Thunk, damit Sprachwechsel ohne
   Re-Registrierung folgt.
7. **Fremdes Styling kopiert** → Theme-Colors sind CSS-Variablen
   (`var(--dsw-alias-label-primary)`, `--dsw-alias-border-l1`,
   `--dsw-alias-state-error-primary`, …); damit bleibt die Sektion in Light und Dark
   lesbar. Keine App-Root-Anpassungen, kein `document.body`-Anhängen.
8. **Markdown-Seite kaputt** → `meta.detail` muss auf eine existierende `.md` im Paket
   zeigen; fehlt die Datei, zeigt die Seite die rote In-Page-Zeile **„The plugin
   declares an invalid details file." mit Retry-Knopf — im Console-Log kommt dazu
   nichts**, und die Live-Sektionen darunter funktionieren weiter (gemessen im
   Praxistest, `.praxis-test/`). README-Fallback gilt nur, wenn `meta.detail`
   *gar nicht* gesetzt ist (dsh-doc/plugin-details.md).
9. **Stale Token nach Host-Reload** → der Per-Boot-Token wird beim Neuladen neu
   erzeugt; der Client muss mit „einmal 401 → Token nachholen → Retry" antworten
   (§4), sonst bleibt die Sektion still auf „host down" stehen.
10. **Beweis-Screenshots mit Privatem** → Screenshots auf den Inhaltsbereich
    beschneiden (Clipping links der Seitenleiste mit Workspace-Namen und
    Abrechnungsdaten) und spät lädende Markdown-Bilder einplanen: sie verschieben
    das Layout, vor dem Shot das Ziel-Element zurück `scroll_into_view` holen.

## 6. Verifizieren (Kopier-Checkliste)

1. `plugin_manager install_bundle` auf den absoluten Pfad → Ergebnis `applied`,
   keine Warnings.
2. GUI hart neu laden, **Plugins → dein Bundle** öffnen. Vorher der
   Zwei-Sekunden-Selbsttest in der Liste: **der eigene Titel erscheint genau
   einmal** — Doppelzeile = Titelkollision = im Zweifel nicht mehr unterscheidbar
   (Liste zeigt keinen Paketnamen; Praxistest-Fund).
3. Prüfen: Markdown-Dokument lädt (Titel + Bild), die Live-Artefakte (Badge,
   Kopf-Knopf, Sektion) erscheinen **nur** auf der eigenen Seite (zum Gegencheck
   eine andere Bundle-Seite öffnen), Buttons aktualisieren Werte, und die Console
   bleibt frei von Fehlern des eigenen Bundles (fremdes Rauschen wie das
   502-Polling eines Credits-Widgets dokumentieren, statt es zu übersehen).
4. Token-Handschlag HTTP-seitig abklopfen (`curl.exe -s -o - -w " [%{http_code}]"`):
   `/dein-plugin/token` → 200; Datenroute ohne Token → 401, falscher Token → 401,
   gültiger Token → 200, gefälschtes `sec-fetch-site: cross-site` → 403.
