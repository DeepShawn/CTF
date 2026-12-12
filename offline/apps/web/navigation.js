// Keep list state in this tab only. Script text, file names and tool inputs never enter history.
const positions = new Map();
let current;
let actionScroll;
const filter = '#book-query, #enum-query, [data-filter-text]';
const group = '[data-filter-group]';

export function rememberView(view) {
  if (!current) return;
  const scroll = document.scrollingElement.scrollTop;
  const listing = /^#\/(book|kali|scripts|learn|courses|resources)(\/|$)/.test(current);
  const state = {scroll};
  if (listing) {
    state.query = view.querySelector(filter)?.value;
    state.group = view.querySelector(group)?.value;
    state.chapter = view.querySelector('[data-chapter][aria-pressed=true]')?.dataset.chapter;
    state.expanded = [...view.querySelectorAll('details')].map(node => node.open);
  }
  positions.set(current, state);
}

export function restoreView(view) {
  const next = location.hash || '#/';
  const state = positions.get(next);
  if (state?.chapter != null) {
    const button = view.querySelector('[data-chapter="' + state.chapter + '"]');
    if (button?.getAttribute('aria-pressed') !== 'true') button?.click();
  }
  function restore(selector, value, type) {
    const input = view.querySelector(selector);
    if (!input || value == null || input.value === value) return;
    input.value = value;
    input.dispatchEvent(new Event(type, {bubbles: true}));
  }
  restore(group, state?.group, 'change');
  restore(filter, state?.query, 'input');
  if (state?.expanded) view.querySelectorAll('details').forEach((node, i) => {
    if (state.expanded[i] !== undefined) node.open = state.expanded[i];
  });

  // A new destination has its own reading position. Running another example in
  // the current view should not move the viewport or focus its first input.
  if (current && current !== next) {
    const y = actionScroll ?? state?.scroll ?? 0;
    if (document.scrollingElement.scrollTop !== y) document.scrollingElement.scrollTop = y;
    view.focus({preventScroll: true});
  }
  current = next;
  actionScroll = undefined;
}

export function setupNavigation() {
  history.scrollRestoration = 'manual';
  const menu = document.querySelector('#mobile-menu');
  const more = document.querySelector('#mobile-more');
  more.onclick = () => menu.showModal();
  menu.onclose = () => more.setAttribute('aria-expanded', 'false');
  more.addEventListener('click', () => more.setAttribute('aria-expanded', 'true'));
  menu.addEventListener('click', e => {
    if (e.target === menu || e.target.closest('a,button')) menu.close();
  });
  document.addEventListener('click', e => {
    if (e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return;
    const link = e.target.closest('a[href^="#/"]');
    if (link && link.hash === (location.hash || '#/')) e.preventDefault();
    const button = e.target.closest('button');
    if (!button || button.id === 'back' || !e.isTrusted) return;
    if (current !== (location.hash || '#/')) actionScroll = window.scrollY;
  });
  // WebKit keeps fixed bars at the layout viewport when the keyboard appears.
  const syncKeyboard = () => {
    const vp = window.visualViewport;
    const editing = document.activeElement?.matches('input, textarea, [contenteditable=true]');
    document.documentElement.toggleAttribute('data-keyboard', !!(editing && vp && window.innerHeight - vp.height > 100));
  };
  window.visualViewport?.addEventListener('resize', syncKeyboard);
  document.addEventListener('focusout', () => requestAnimationFrame(syncKeyboard));
}
