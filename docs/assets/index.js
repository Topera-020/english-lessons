/* Índice: filtros por nível, foco, assunto e busca (estado na URL). */
(function () {
  'use strict';
  const cards = Array.from(document.querySelectorAll('.card'));
  const modules = Array.from(document.querySelectorAll('.module'));
  const levelBtns = Array.from(document.querySelectorAll('.chip[data-level]'));
  const focusBtns = Array.from(document.querySelectorAll('.chip[data-focus]'));
  const topicSel = document.getElementById('fTopic');
  const search = document.getElementById('fSearch');
  const count = document.getElementById('fCount');
  const empty = document.getElementById('fEmpty');
  const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '');

  const state = { level: new Set(), focus: new Set(), topic: '', q: '' };

  function readUrl() {
    const p = new URLSearchParams(location.search);
    (p.get('nivel') || '').split(',').filter(Boolean).forEach((v) => state.level.add(v));
    (p.get('foco') || '').split(',').filter(Boolean).forEach((v) => state.focus.add(v));
    state.topic = p.get('assunto') || '';
    state.q = p.get('q') || '';
  }
  function writeUrl() {
    const p = new URLSearchParams();
    if (state.level.size) p.set('nivel', [...state.level].join(','));
    if (state.focus.size) p.set('foco', [...state.focus].join(','));
    if (state.topic) p.set('assunto', state.topic);
    if (state.q) p.set('q', state.q);
    const qs = p.toString();
    history.replaceState(null, '', location.pathname + (qs ? '?' + qs : '') + location.hash);
  }
  function apply() {
    levelBtns.forEach((b) => b.setAttribute('aria-pressed', String(state.level.has(b.dataset.level))));
    focusBtns.forEach((b) => b.setAttribute('aria-pressed', String(state.focus.has(b.dataset.focus))));
    topicSel.value = state.topic;
    if (search.value !== state.q) search.value = state.q;
    const q = norm(state.q.trim());
    let shown = 0;
    cards.forEach((c) => {
      const focus = c.dataset.focus.split(' ');
      const ok = (!state.level.size || state.level.has(c.dataset.level)) &&
        (!state.focus.size || focus.some((f) => state.focus.has(f))) &&
        (!state.topic || c.dataset.topics.split('|').includes(state.topic)) &&
        (!q || norm(c.dataset.search).includes(q));
      c.hidden = !ok;
      if (ok) shown++;
    });
    modules.forEach((m) => { m.hidden = !m.querySelector('.card:not([hidden])'); });
    const filtered = state.level.size || state.focus.size || state.topic || q;
    count.textContent = filtered ? `${shown} de ${cards.length} aulas` : `${cards.length} aulas`;
    empty.hidden = shown > 0;
    writeUrl();
  }
  function toggle(set, v) { set.has(v) ? set.delete(v) : set.add(v); apply(); }

  levelBtns.forEach((b) => b.addEventListener('click', () => toggle(state.level, b.dataset.level)));
  focusBtns.forEach((b) => b.addEventListener('click', () => toggle(state.focus, b.dataset.focus)));
  topicSel.addEventListener('change', () => { state.topic = topicSel.value; apply(); });
  search.addEventListener('input', () => { state.q = search.value; apply(); });
  document.getElementById('fClear').addEventListener('click', () => {
    state.level.clear(); state.focus.clear(); state.topic = ''; state.q = ''; apply();
  });
  document.querySelectorAll('.topic[data-topic]').forEach((a) => a.addEventListener('click', (e) => {
    e.preventDefault(); state.topic = a.dataset.topic; apply();
    document.querySelector('.filters').scrollIntoView({ behavior: 'smooth' });
  }));

  readUrl();
  apply();
})();
