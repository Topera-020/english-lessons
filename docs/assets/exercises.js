/* Exercícios interativos: responder na tela, verificar, limpar e guardar as respostas no navegador.
   As respostas certas vêm do atributo data-check gerado pelo build.py (as mesmas do gabarito).
   Os controles são só de tela: na impressão a folha continua em branco. */
(function () {
  'use strict';

  const LESSON = location.pathname.split('/').pop().replace(/\.html$/, '');
  const STORE = 'el-answers:' + LESSON;
  let saved = {};
  try { saved = JSON.parse(localStorage.getItem(STORE)) || {}; } catch (e) { saved = {}; }
  const persist = () => { try { localStorage.setItem(STORE, JSON.stringify(saved)); } catch (e) { /* modo privado */ } };

  // ------------------------------------------------------------ comparação de respostas
  // Contrações sem ambiguidade são expandidas; 's e 'd geram as duas leituras possíveis.
  const CONTRACTIONS = [
    [/\bcan't\b/g, 'can not'], [/\bcannot\b/g, 'can not'], [/\bwon't\b/g, 'will not'],
    [/\bshan't\b/g, 'shall not'], [/\bain't\b/g, 'am not'], [/n't\b/g, ' not'],
    [/'m\b/g, ' am'], [/'re\b/g, ' are'], [/'ve\b/g, ' have'], [/'ll\b/g, ' will'],
  ];
  const AMBIGUOUS = [[/'s\b/g, [' is', ' has', "'s"]], [/'d\b/g, [' would', ' had']]];

  function basic(s) {
    return String(s).toLowerCase()
      .replace(/[’‘`´]/g, "'").replace(/[“”]/g, '"')
      .normalize('NFD').replace(/\p{M}/gu, '');
  }
  function tidy(s) {
    return s.replace(/[.,!?;:"()\[\]…–—]/g, ' ').replace(/\s-\s/g, ' ').replace(/\s+/g, ' ').trim();
  }
  // todas as formas normalizadas de um texto
  function forms(s) {
    let x = basic(s);
    CONTRACTIONS.forEach(([re, r]) => { x = x.replace(re, r); });
    let out = [x];
    AMBIGUOUS.forEach(([re, subs]) => {
      const next = [];
      out.forEach((v) => {
        if (v.search(re) === -1) next.push(v);
        else subs.forEach((r) => next.push(v.replace(re, r)));
      });
      out = next.slice(0, 32);
    });
    return out.map(tidy);
  }
  // alternativas escritas na resposta: "a / b", "if/whether", "(that/which)" opcional
  function expand(ans) {
    let list = [ans.replace(/^\(exemplo\)\s*/i, '')];
    // grupos entre parênteses: opcionais, com as opções separadas por "/"
    for (let guard = 0; guard < 4; guard++) {
      if (!list.some((s) => /\([^)]*\)/.test(s))) break;
      const next = [];
      list.forEach((s) => {
        const m = s.match(/\(([^)]*)\)/);
        if (!m) { next.push(s); return; }
        ['', ...m[1].split('/')].forEach((o) => next.push(s.slice(0, m.index) + o + s.slice(m.index + m[0].length)));
      });
      list = next.slice(0, 64);
    }
    // palavras com barra: might/may/could
    for (let guard = 0; guard < 4; guard++) {
      if (!list.some((s) => /\S\/\S/.test(s))) break;
      const next = [];
      list.forEach((s) => {
        const m = s.match(/[^\s/]+(?:\/[^\s/]+)+/);
        if (!m) { next.push(s); return; }
        m[0].split('/').forEach((o) => next.push(s.slice(0, m.index) + o + s.slice(m.index + m[0].length)));
      });
      list = next.slice(0, 64);
    }
    const all = new Set();
    list.forEach((s) => forms(s).forEach((f) => all.add(f)));
    return all;
  }
  function matches(value, alternatives) {
    const typed = forms(value);
    return alternatives.some((alt) => {
      const ok = expand(alt);
      return typed.some((t) => ok.has(t));
    });
  }
  const STRESS_MARKS = /[a-z][A-Z]{2,}|\b[A-Z]{2,}[a-z]/; // ex.: "QUARter" (exercício de acento)
  const isOpenEnded = (ans) => /^\(exemplo\)|…|\.\.\.$/i.test(ans) || STRESS_MARKS.test(ans);
  const words = (s) => s.split(/\s+/).filter(Boolean).length;

  // ------------------------------------------------------------ elementos
  function el(tag, cls, text) {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function hide(node) { if (node) node.classList.add('int-hide'); }
  function textInput(expected, label) {
    const longest = Math.max(4, ...expected.map((a) => a.length));
    const i = el('input', 'int-input no-print');
    i.type = 'text';
    i.lang = 'en';
    i.autocomplete = 'off';
    i.spellcheck = false;
    i.setAttribute('autocapitalize', 'off');
    i.setAttribute('aria-label', label);
    i.style.width = Math.min(30, longest + 3) + 'ch';
    return i;
  }
  function textArea(rows, label) {
    const t = el('textarea', 'int-text no-print');
    t.rows = rows;
    t.lang = 'en';
    t.spellcheck = false;
    t.setAttribute('aria-label', label);
    return t;
  }
  function select(values, label) {
    const s = el('select', 'int-select no-print');
    s.setAttribute('aria-label', label);
    s.appendChild(el('option', '', '—')).value = '';
    values.forEach((v) => { const o = el('option', '', v); o.value = v; s.appendChild(o); });
    return s;
  }
  const optText = (opt) => { const c = opt.cloneNode(true); c.querySelector('.circle')?.remove(); return c.textContent.trim(); };

  // Cada "unidade" é uma resposta: { get, set, grade -> 'ok'|'bad'|'check'|'empty'|null, mark, expected }
  function makeChoice(container, options, onChange) {
    let value = null;
    container.setAttribute('role', 'radiogroup');
    options.forEach((o, i) => {
      o.classList.add('int-choice');
      o.setAttribute('role', 'radio');
      o.setAttribute('aria-checked', 'false');
      o.tabIndex = 0;
      const pick = () => { set(value === i ? null : i); onChange(); };
      o.addEventListener('click', pick);
      o.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); pick(); } });
    });
    function set(v) {
      value = v == null ? null : Number(v);
      options.forEach((o, i) => { o.classList.toggle('sel', i === value); o.setAttribute('aria-checked', String(i === value)); });
    }
    return { get: () => value, set };
  }

  // ------------------------------------------------------------ montagem por tipo
  function build(section, data, type, idx) {
    const units = [];
    const changed = (u) => () => { clearUnit(u); save(); };
    const save = () => { saved[idx] = units.map((u) => u.get()); persist(); };
    const answers = data.answers || [];

    if (type === 'mc') {
      const lis = section.querySelectorAll('ol.items-mc > li');
      lis.forEach((li, i) => {
        const opts = [...li.querySelectorAll('.opt')];
        if (!opts.length || answers[i] == null) return;
        const u = { li, host: li, opts };
        const c = makeChoice(li.querySelector('.opts'), opts, () => changed(u)());
        Object.assign(u, c, {
          grade: () => (c.get() == null ? 'empty' : c.get() === answers[i] ? 'ok' : 'bad'),
          expected: () => optText(opts[answers[i]]),
          mark: (g) => { if (g === 'bad' || g === 'empty') opts[answers[i]].classList.add('right'); },
        });
        units.push(u);
      });
    } else if (type === 'tf') {
      section.querySelectorAll('ol.items-tf > li').forEach((li, i) => {
        const [right, note] = answers[i] || [];
        const opts = [...li.querySelectorAll('.tf > span')];
        if (!right || opts.length !== 2) return;
        const u = { li, host: li, opts };
        const c = makeChoice(li.querySelector('.tf'), opts, () => changed(u)());
        const want = right === 'T' ? 0 : 1;
        Object.assign(u, c, {
          grade: () => (c.get() == null ? 'empty' : c.get() === want ? 'ok' : 'bad'),
          expected: () => (right === 'T' ? 'True' : 'False') + (note ? ' — ' + note : ''),
          mark: (g) => { if (g !== 'ok') opts[want].classList.add('right'); },
          showNote: !!note,
        });
        units.push(u);
      });
    } else if (type === 'gap') {
      const blanks = [...section.querySelectorAll('.reading .blank, ol.items-gap .blank')];
      if (blanks.length !== answers.length) { console.warn('gap: lacunas ≠ respostas', section.id); return null; }
      blanks.forEach((b, i) => {
        const alts = answers[i];
        const input = textInput(alts, 'Lacuna ' + (i + 1));
        b.after(input);
        hide(b);
        const lenient = alts.some((a) => words(a) > 3 || isOpenEnded(a));
        const u = { li: input, host: input, inline: true };
        input.addEventListener('input', changed(u));
        Object.assign(u, {
          get: () => input.value,
          set: (v) => { input.value = v || ''; },
          grade: () => (!input.value.trim() ? 'empty' : matches(input.value, alts) ? 'ok' : lenient ? 'check' : 'bad'),
          expected: () => alts.join(' / '),
        });
        units.push(u);
      });
    } else if (type === 'match') {
      const letters = 'abcdefghijklmnopqrstuvwxyz'.slice(0, data.n).split('');
      section.querySelectorAll('ol.match-left > li').forEach((li, i) => {
        const s = select(letters, 'Item ' + (i + 1));
        const box = li.querySelector('.match-box');
        if (box) { box.after(s); hide(box); } else li.appendChild(s);
        const u = { li, host: li };
        s.addEventListener('change', changed(u));
        Object.assign(u, {
          get: () => s.value,
          set: (v) => { s.value = v || ''; },
          grade: () => (!s.value ? 'empty' : s.value === answers[i] ? 'ok' : 'bad'),
          expected: () => answers[i],
        });
        units.push(u);
      });
    } else if (type === 'sequence') {
      const lis = section.querySelectorAll('ol.items-sequence > li');
      const nums = [...lis].map((_, k) => String(k + 1));
      lis.forEach((li, i) => {
        const s = select(nums, 'Posição da fala ' + 'abcdefghijklmnopqrstuvwxyz'[i]);
        const box = li.querySelector('.match-box');
        if (box) { box.after(s); hide(box); } else li.prepend(s);
        const u = { li, host: li };
        s.addEventListener('change', changed(u));
        Object.assign(u, {
          get: () => s.value,
          set: (v) => { s.value = v || ''; },
          grade: () => (!s.value ? 'empty' : Number(s.value) === answers[i] ? 'ok' : 'bad'),
          expected: () => answers[i] + 'º',
        });
        units.push(u);
      });
    } else if (type === 'sort') {
      const wrap = section.querySelector('.sort-table')?.closest('.table-wrap');
      if (!wrap) return null;
      const list = el('ol', 'int-sort no-print');
      list.lang = 'en';
      data.words.forEach(([word, col], i) => {
        const li = el('li');
        li.appendChild(el('span', 'int-word', word));
        const s = select(data.cols, word);
        li.appendChild(s);
        list.appendChild(li);
        const u = { li, host: li };
        s.addEventListener('change', changed(u));
        Object.assign(u, {
          get: () => s.value,
          set: (v) => { s.value = v || ''; },
          grade: () => (!s.value ? 'empty' : s.value === col ? 'ok' : 'bad'),
          expected: () => col,
        });
        units.push(u);
      });
      wrap.after(list);
      hide(wrap);
      hide(section.querySelector('p.bank'));
    } else if (type === 'order' || type === 'rewrite' || type === 'open') {
      section.querySelectorAll(`ol.items-${type} > li`).forEach((li, i) => {
        const ans = answers[i] || '';
        const lines = li.querySelector('.write-lines');
        const n = lines ? lines.children.length : 1;
        const field = n > 1 || type === 'open' ? textArea(Math.max(2, n), 'Resposta ' + (i + 1)) : textInput([ans || 'x'.repeat(40)], 'Resposta ' + (i + 1));
        if (field.tagName === 'INPUT') field.style.width = '100%';
        if (lines) { lines.after(field); hide(lines); } else li.appendChild(field);
        const alts = type === 'order' ? [ans] : ans.split(' / ');
        const lenient = type !== 'order' || isOpenEnded(ans);
        const personal = !ans || /^respostas? pesso/i.test(ans);
        const u = { li, host: li };
        field.addEventListener('input', changed(u));
        Object.assign(u, {
          get: () => field.value,
          set: (v) => { field.value = v || ''; },
          grade: () => {
            if (personal) return null;
            if (!field.value.trim()) return 'empty';
            if (!STRESS_MARKS.test(ans) && matches(field.value, alts)) return 'ok';
            return lenient ? 'check' : 'bad';
          },
          expected: () => ans,
        });
        units.push(u);
      });
    } else if (type === 'write') {
      const lines = section.querySelector('.write-lines');
      if (!lines) return null;
      const t = textArea(Math.min(12, Math.max(4, lines.children.length)), 'Seu texto');
      const counter = el('span', 'int-count no-print', '0 palavras');
      lines.after(t);
      t.after(counter);
      hide(lines);
      const u = { li: t, host: t, write: true };
      const count = () => { const n = words(t.value); counter.textContent = n + (n === 1 ? ' palavra' : ' palavras'); };
      t.addEventListener('input', () => { count(); changed(u)(); });
      Object.assign(u, {
        get: () => t.value,
        set: (v) => { t.value = v || ''; count(); },
        grade: () => null,
      });
      units.push(u);
    }
    return units.length ? { units, save } : null;
  }

  // ------------------------------------------------------------ feedback
  function clearUnit(u) {
    u.host.classList.remove('int-ok', 'int-bad', 'int-check', 'int-empty');
    (u.opts || []).forEach((o) => o.classList.remove('right'));
    if (u.fb) { u.fb.remove(); u.fb = null; }
  }
  function feedback(u, g) {
    clearUnit(u);
    if (!g) return;
    u.host.classList.add('int-' + g);
    if (u.mark) u.mark(g);
    const exp = u.expected ? u.expected() : '';
    let msg = '';
    if (g === 'bad' || g === 'empty') msg = (u.inline ? '→ ' : 'Resposta: ') + exp;
    else if (g === 'check') msg = 'Compare com: ' + exp;
    else if (g === 'ok' && u.showNote) msg = exp;
    if (!msg) return;
    u.fb = el('span', 'int-fb no-print ' + g + (u.inline ? ' inline' : ''), msg);
    u.fb.lang = 'en';
    if (u.inline) u.host.after(u.fb); else u.host.appendChild(u.fb);
  }

  const ICON_CHECK = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 6 9 17l-5-5"/></svg>';
  const ICON_UNDO = '<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 7v6h6"/><path d="M21 17a9 9 0 0 0-15-6.7L3 13"/></svg>';

  // ------------------------------------------------------------ início
  let count = 0;
  document.querySelectorAll('section.exercise[data-check]').forEach((section) => {
    let data;
    try { data = JSON.parse(section.dataset.check); } catch (e) { return; }
    const type = (section.className.match(/\bex-(\w+)/) || [])[1];
    const idx = section.id || String(count);
    const built = build(section, data, type, idx);
    if (!built) return;
    count++;
    const { units, save } = built;
    (saved[idx] || []).forEach((v, i) => { if (units[i]) units[i].set(v); });

    const bar = el('div', 'int-actions no-print');
    const bCheck = el('button', 'btn btn-primary btn-sm');
    bCheck.type = 'button';
    bCheck.innerHTML = ICON_CHECK + '<span>' + (type === 'write' ? 'Ver modelo' : 'Verificar') + '</span>';
    const bClear = el('button', 'btn btn-ghost btn-sm');
    bClear.type = 'button';
    bClear.innerHTML = ICON_UNDO + '<span>Limpar</span>';
    const score = el('span', 'int-score');
    score.setAttribute('aria-live', 'polite');
    bar.append(bCheck, bClear, score);
    section.appendChild(bar);
    let model = null;

    bCheck.addEventListener('click', () => {
      let ok = 0, total = 0, check = 0;
      units.forEach((u) => {
        const g = u.grade();
        feedback(u, g);
        if (g == null) return;
        total++;
        if (g === 'ok') ok++;
        if (g === 'check') check++;
      });
      if (data.model && !model) {
        model = el('div', 'int-model no-print');
        model.appendChild(el('strong', '', 'Modelo de resposta: '));
        model.appendChild(el('span', '', data.model)).lang = 'en';
        bar.before(model);
      }
      if (!total) { score.textContent = data.model ? '' : 'Resposta pessoal: confira com o professor.'; return; }
      score.textContent = ok + ' de ' + total + (ok === 1 ? ' correta' : ' corretas') +
        (check ? ' · ' + check + ' para comparar com o gabarito' : '');
      score.className = 'int-score ' + (ok === total ? 'all' : '');
    });
    bClear.addEventListener('click', () => {
      units.forEach((u) => { u.set(null); clearUnit(u); });
      if (model) { model.remove(); model = null; }
      score.textContent = '';
      delete saved[idx];
      persist();
    });
  });

  if (count) {
    document.body.classList.add('interactive');
    const first = document.querySelector('section.exercise');
    const hint = el('p', 'int-hint no-print',
      'Responda na tela e clique em “Verificar” em cada exercício. Suas respostas ficam salvas neste navegador. ' +
      'Ao imprimir, a folha sai em branco.');
    first.before(hint);
  }
})();
