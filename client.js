/**
 * Client half of @local/plugin-detail-live v0.2 — the copyable core of the
 * "live detail content" convention (docs/CONVENTION.md §3/§4).
 *
 * One subject gate feeds THREE slots of the same page:
 *   plugins.detail.badge    — a "host ok / host down" chip next to the title
 *   plugins.detail.actions  — a "Ping host" button in the page head
 *   plugins.detail.section  — the live card below the markdown
 * Data comes from the bundle's own GET route, protected by a per-boot token
 * handshake (token route + header; refetch once on 401 = rotated boot).
 */
window.__ModuleLoader__.load({
  id: '@local/plugin-detail-live',
  factory(require) {
    const React = require('react');
    const h = React.createElement;

    const NS = 'plugins.plugin-detail-live';
    const EN = {
      sectionTitle: 'Live section',
      subtitle: 'Drawn by a plugins.detail.section entry — the markdown above stays static.',
      lastUpdated: 'Last updated',
      never: 'not yet',
      hits: 'host hits',
      refresh: 'Refresh',
      refreshing: 'Refreshing…',
      failed: 'Failed',
      badgeOk: 'host ok',
      badgeDown: 'host down',
      pingAction: 'Ping host',
    };
    // Same keys in the other seven first-party languages (locale set measured
    // on dsh-client-ui-plugin-manager: de en es fr ja pt ru zh). The GUI picks
    // the dictionary matching its own language; EN is the fallback.
    const DE = { sectionTitle: 'Live-Sektion', subtitle: 'Von einem plugins.detail.section-Eintrag gezeichnet — das Markdown oben bleibt statisch.', lastUpdated: 'Zuletzt aktualisiert', never: 'noch nicht', hits: 'Host-Aufrufe', refresh: 'Aktualisieren', refreshing: 'Aktualisiere…', failed: 'Fehlgeschlagen', badgeOk: 'host ok', badgeDown: 'host offline', pingAction: 'Host anpingen' };
    const ES = { sectionTitle: 'Sección en vivo', subtitle: 'Dibujada por una entrada plugins.detail.section — el markdown de arriba queda estático.', lastUpdated: 'Última actualización', never: 'todavía no', hits: 'hits del host', refresh: 'Actualizar', refreshing: 'Actualizando…', failed: 'Falló', badgeOk: 'host ok', badgeDown: 'host caído', pingAction: 'Ping al host' };
    const FR = { sectionTitle: 'Section en direct', subtitle: 'Dessinée par une entrée plugins.detail.section — le markdown du haut reste statique.', lastUpdated: 'Dernière mise à jour', never: 'pas encore', hits: 'hits de l’hôte', refresh: 'Actualiser', refreshing: 'Actualisation…', failed: 'Échec', badgeOk: 'hôte ok', badgeDown: 'hôte hors ligne', pingAction: 'Pinger l’hôte' };
    const JA = { sectionTitle: 'ライブセクション', subtitle: 'plugins.detail.section エントリが描画 — 上のマークダウンは静的なまま。', lastUpdated: '最終更新', never: 'まだ未取得', hits: 'ホストヒット', refresh: '更新', refreshing: '更新中…', failed: '失敗', badgeOk: 'ホスト OK', badgeDown: 'ホスト応答なし', pingAction: 'ホストに ping' };
    const PT = { sectionTitle: 'Seção ao vivo', subtitle: 'Desenhada por uma entrada plugins.detail.section — o markdown acima permanece estático.', lastUpdated: 'Última atualização', never: 'ainda não', hits: 'hits do host', refresh: 'Atualizar', refreshing: 'Atualizando…', failed: 'Falhou', badgeOk: 'host ok', badgeDown: 'host offline', pingAction: 'Ping no host' };
    const RU = { sectionTitle: 'Живая секция', subtitle: 'Рисует запись plugins.detail.section — markdown выше остаётся статичным.', lastUpdated: 'Обновлено', never: 'ещё не было', hits: 'хитов хоста', refresh: 'Обновить', refreshing: 'Обновление…', failed: 'Ошибка', badgeOk: 'хост ok', badgeDown: 'хост недоступен', pingAction: 'Пинг хоста' };
    const ZH = { sectionTitle: '实时区块', subtitle: '由 plugins.detail.section 条目绘制 — 上方的 markdown 保持静态。', lastUpdated: '最近更新', never: '尚未获取', hits: '次 host 命中', refresh: '刷新', refreshing: '刷新中…', failed: '失败', badgeOk: 'host 正常', badgeDown: 'host 离线', pingAction: 'Ping host' };
    // Theme via CSS variables so light and dark both stay readable (§5.7).
    const INK = 'var(--dsw-alias-label-primary)';
    const TERTIARY = 'var(--dsw-alias-label-secondary)';
    const BORDER = 'var(--dsw-alias-border-l1)';
    const ERROR = 'var(--dsw-alias-state-error-primary)';
    // No theme token for "ok" green was found in the installed theme — the
    // dot counts as artwork and may keep its own color (ui-plugin.md).
    const OK_GREEN = '#34c759';
    const DOT_GRAY = '#c7c7cc';

    // Header name is part of the wire contract — index.js keeps it in sync.
    const TOKEN_HEADER = 'x-plugin-detail-live-token';

    let translate = (key) => key;

    /**
     * The slots render EVERY entry with the open page's subject. Without this
     * gate every artifact would show on EVERY plugin's page (real-world
     * incident, fixed as local-llm-bench v1.0.1). subject shapes:
     *   {kind:'item', id} | {kind:'bundle', pkg} | {kind:'row', pkg, row}
     */
    function ownPage(subject) {
      if (!subject) return false;
      if (subject.kind === 'item') return subject.id === 'plugin-detail-live';
      const pkgName = subject.pkg && subject.pkg.name;
      if (pkgName) return pkgName === '@local/plugin-detail-live';
      return !!(subject.row && subject.row.rowId === 'plugin-detail-live');
    }

    // --- token handshake (§4): fetch once, cache in closure memory, and on
    // a 401 refetch once + retry — the host hot-reloaded and rotated it. ---
    let tokenPromise = null;
    function fetchToken() {
      if (!tokenPromise) {
        tokenPromise = fetch('/plugin-detail-live/token')
          .then((res) => {
            if (!res.ok) throw new Error(`token HTTP ${res.status}`);
            return res.json();
          })
          .then((data) => data.token)
          .catch((error) => { tokenPromise = null; throw error; });
      }
      return tokenPromise;
    }

    async function fetchPing() {
      const call = (token) => fetch('/plugin-detail-live/ping', {
        headers: { [TOKEN_HEADER]: token }, // same-origin GUI = the only real client
      });
      let res = await call(await fetchToken());
      if (res.status === 401) {
        tokenPromise = null;
        res = await call(await fetchToken());
      }
      let data = null;
      try { data = await res.json(); } catch { /* keep null */ }
      if (!res.ok) throw new Error((data && data.error) || `HTTP ${res.status}`);
      return data;
    }

    // --- plugins.detail.badge: a chip next to the title (§1). Silent while
    // unknown — a badge must not flicker through "down" on every mount. ---
    function HostBadge(props) {
      if (!ownPage(props && props.subject)) return null;
      const [ok, setOk] = React.useState(null);
      React.useEffect(() => {
        let cancelled = false;
        fetchPing()
          .then(() => { if (!cancelled) setOk(true); })
          .catch(() => { if (!cancelled) setOk(false); });
        return () => { cancelled = true; };
      }, []);
      if (ok === null) return null;
      return h('span', {
        style: {
          display: 'inline-flex', alignItems: 'center', gap: 5, padding: '2px 8px',
          border: `1px solid ${BORDER}`, borderRadius: 999, fontSize: 11, color: TERTIARY,
        },
      },
      h('span', {
        style: { width: 7, height: 7, borderRadius: '50%', background: ok ? OK_GREEN : DOT_GRAY },
      }),
      translate(ok ? 'badgeOk' : 'badgeDown'));
    }

    // --- plugins.detail.actions: a button in the page head, before the
    // page's own switch — the local-llm-bench pattern, self-contained. ---
    function PingAction(props) {
      if (!ownPage(props && props.subject)) return null;
      const [state, setState] = React.useState({ phase: 'idle' });
      const busy = state.phase === 'busy';
      const ping = async () => {
        setState({ phase: 'busy', hits: state.hits });
        try {
          setState({ phase: 'done', hits: (await fetchPing()).hits });
        } catch (error) {
          setState({ phase: 'error', message: String(error && error.message || error) });
        }
      };
      return h('button', {
        type: 'button',
        disabled: busy,
        onClick: ping,
        title: state.phase === 'error' ? state.message : undefined,
        style: {
          color: state.phase === 'error' ? ERROR : 'currentColor', background: 'transparent',
          border: `1px solid currentColor`, borderRadius: 6, padding: '4px 10px', fontSize: 12,
          lineHeight: '16px', whiteSpace: 'nowrap', cursor: busy ? 'wait' : 'pointer',
          opacity: busy ? 0.7 : 1,
        },
      }, busy ? '…' : state.hits === undefined || state.hits === null
        ? translate('pingAction')
        : `${translate('pingAction')} · ${state.hits}`);
    }

    // --- plugins.detail.section: the live card. The entry owns its chrome. ---
    function LiveSection() {
      const [state, setState] = React.useState({ phase: 'idle' });
      const busy = state.phase === 'busy';

      const refresh = React.useCallback(async () => {
        setState({ phase: 'busy', data: state.data });
        try {
          setState({ phase: 'done', data: await fetchPing() });
        } catch (error) {
          setState({ phase: 'error', message: String(error && error.message || error), data: state.data });
        }
      }, [state.data]);

      // First read on mount; the cancelled flag is the cleanup (§3 rule).
      React.useEffect(() => {
        let cancelled = false;
        fetchPing()
          .then((data) => { if (!cancelled) setState({ phase: 'done', data }); })
          .catch((error) => { if (!cancelled) setState({ phase: 'error', message: String(error && error.message || error) }); });
        return () => { cancelled = true; };
      }, []);

      const time = state.data
        ? new Date(state.data.serverTime).toLocaleTimeString() + ' · ' + state.data.hits + ' ' + translate('hits')
        : translate('never');

      return h('section', {
        style: {
          marginTop: 16, padding: '12px 14px', border: `1px solid ${BORDER}`,
          borderRadius: 10, display: 'flex', flexDirection: 'column', gap: 6,
        },
      },
      h('h3', { style: { margin: 0, fontSize: 14, fontWeight: 600, color: INK } },
        translate('sectionTitle')),
      h('div', { style: { fontSize: 12, color: TERTIARY } }, translate('subtitle')),
      h('div', { style: { display: 'flex', alignItems: 'center', gap: 10, marginTop: 2 } },
        h('span', { style: { fontSize: 12, color: INK } },
          `${translate('lastUpdated')}: ${time}`),
        h('button', {
          type: 'button',
          disabled: busy,
          onClick: refresh,
          style: {
            color: 'currentColor', background: 'transparent', border: `1px solid ${INK}`,
            borderRadius: 6, padding: '3px 10px', fontSize: 12, cursor: busy ? 'wait' : 'pointer',
            opacity: busy ? 0.6 : 1, whiteSpace: 'nowrap',
          },
        }, busy ? translate('refreshing') : translate('refresh'))),
      state.phase === 'error'
        ? h('div', { style: { fontSize: 12, color: ERROR } }, `${translate('failed')}: ${state.message}`)
        : null);
    }

    const ScopedSection = (props) => (ownPage(props && props.subject) ? LiveSection() : null);

    return {
      inject: ['slots', 'locale'],
      apply(ctx) {
        ctx.effect(() => ctx.locale.register(NS, { en: EN, de: DE, es: ES, fr: FR, ja: JA, pt: PT, ru: RU, zh: ZH }),
          'plugin-detail-live: dictionaries');
        translate = ctx.locale.bind(NS);
        ctx.effect(() => ctx.slots.inject('plugins.detail.badge', () => ctx.slots.register({
          name: 'plugins.detail.badge',
          id: 'plugin-detail-live',
          order: 60,
          label: () => translate('badgeOk'),
        }, HostBadge)), 'plugin-detail-live: detail badge');
        ctx.effect(() => ctx.slots.inject('plugins.detail.actions', () => ctx.slots.register({
          name: 'plugins.detail.actions',
          id: 'plugin-detail-live',
          order: 60,
          label: () => translate('pingAction'),
        }, PingAction)), 'plugin-detail-live: detail action');
        ctx.effect(() => ctx.slots.inject('plugins.detail.section', () => ctx.slots.register({
          name: 'plugins.detail.section',
          id: 'plugin-detail-live',
          order: 60,
          label: () => translate('sectionTitle'),
        }, ScopedSection)), 'plugin-detail-live: detail section');
      },
    };
  },
});
