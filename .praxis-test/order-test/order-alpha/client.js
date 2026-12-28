/**
 * @local/order-alpha — multi-bundle order-competition probe (throwaway test).
 * Registers badge/actions/section entries ALL at order 10 (plugin-detail-live's
 * own entries use 60) and targets ONLY that page, to measure how the slots
 * order foreign entries. Marker tokens 'A10'/'B90' make DOM positions measurable.
 */
window.__ModuleLoader__.load({
  id: '@local/order-alpha',
  factory(require) {
    const React = require('react');
    const h = React.createElement;

    const NS = 'plugins.order-alpha';
    const EN = { badge: 'A10 badge', action: 'A10 action', section: 'A10 section', note: 'competitor at order 10' };
    let translate = (key) => key;

    const INK = 'var(--dsw-alias-label-primary)';
    const TERTIARY = 'var(--dsw-alias-label-secondary)';
    const BORDER = 'var(--dsw-alias-border-l1)';
    const CHIP = {
      display: 'inline-flex', alignItems: 'center', padding: '2px 8px',
      border: `1px solid ${BORDER}`, borderRadius: 999, fontSize: 11, color: TERTIARY,
    };
    const BTN = {
      color: 'currentColor', background: 'transparent', border: `1px solid ${INK}`,
      borderRadius: 6, padding: '3px 10px', fontSize: 12, cursor: 'pointer', whiteSpace: 'nowrap',
    };

    function ownPage(subject) {
      if (!subject) return false;
      if (subject.kind === 'item') return subject.id === 'plugin-detail-live';
      const pkgName = subject.pkg && subject.pkg.name;
      if (pkgName) return pkgName === '@local/plugin-detail-live';
      return !!(subject.row && subject.row.rowId === 'plugin-detail-live');
    }

    const Badge = (props) => ownPage(props && props.subject)
      ? h('span', { style: CHIP }, translate('badge')) : null;
    const Action = (props) => ownPage(props && props.subject)
      ? h('button', { type: 'button', style: BTN }, translate('action')) : null;
    const Section = (props) => ownPage(props && props.subject)
      ? h('section', {
        style: {
          marginTop: 16, padding: '12px 14px', border: `1px solid ${BORDER}`,
          borderRadius: 10, display: 'flex', flexDirection: 'column', gap: 6,
        },
      },
      h('h3', { style: { margin: 0, fontSize: 14, fontWeight: 600, color: INK } }, translate('section')),
      h('div', { style: { fontSize: 12, color: TERTIARY } }, translate('note')))
      : null;

    return {
      inject: ['slots', 'locale'],
      apply(ctx) {
        ctx.effect(() => ctx.locale.register(NS, { en: EN }), 'order-alpha: dictionaries');
        translate = ctx.locale.bind(NS);
        ctx.effect(() => ctx.slots.inject('plugins.detail.badge', () => ctx.slots.register({
          name: 'plugins.detail.badge', id: 'order-alpha', order: 10,
          label: () => translate('badge'),
        }, Badge)), 'order-alpha: detail badge');
        ctx.effect(() => ctx.slots.inject('plugins.detail.actions', () => ctx.slots.register({
          name: 'plugins.detail.actions', id: 'order-alpha', order: 10,
          label: () => translate('action'),
        }, Action)), 'order-alpha: detail action');
        ctx.effect(() => ctx.slots.inject('plugins.detail.section', () => ctx.slots.register({
          name: 'plugins.detail.section', id: 'order-alpha', order: 10,
          label: () => translate('section'),
        }, Section)), 'order-alpha: detail section');
      },
    };
  },
});
