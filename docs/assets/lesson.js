/* Aula: imprimir, gabarito e áudio por síntese de voz (Web Speech API). */
(function () {
  'use strict';
  const body = document.body;

  // ---- impressão e gabarito
  const PRINT_KEY = 'el-print-key';
  const chk = document.getElementById('printKey');
  if (chk) {
    chk.checked = localStorage.getItem(PRINT_KEY) !== '0';
    const apply = () => body.classList.toggle('no-key-print', !chk.checked);
    apply();
    chk.addEventListener('change', () => { localStorage.setItem(PRINT_KEY, chk.checked ? '1' : '0'); apply(); });
  }
  const btnPrint = document.getElementById('btnPrint');
  if (btnPrint) btnPrint.addEventListener('click', () => window.print());

  const btnKey = document.getElementById('btnKey');
  function setKey(on, scroll) {
    body.classList.toggle('show-key', on);
    if (!btnKey) return;
    btnKey.setAttribute('aria-pressed', String(on));
    btnKey.querySelector('span').textContent = on ? 'Ocultar gabarito' : 'Mostrar gabarito';
    if (on && scroll) document.getElementById('gabarito').scrollIntoView({ behavior: 'smooth' });
  }
  if (btnKey) btnKey.addEventListener('click', () => setKey(!body.classList.contains('show-key'), true));
  if (location.hash === '#gabarito') setKey(true, false);

  // ---- síntese de voz
  const synth = window.speechSynthesis;
  const listenBtns = document.querySelectorAll('.btn-listen');
  if (!synth || typeof SpeechSynthesisUtterance === 'undefined') {
    listenBtns.forEach((b) => {
      b.disabled = true;
      b.querySelector('span').textContent = 'Áudio indisponível neste navegador';
    });
    return;
  }
  let voices = [];
  function loadVoices() {
    const all = synth.getVoices().filter((v) => /^en[-_]/i.test(v.lang));
    const pref = ['en-US', 'en-GB', 'en-AU', 'en-CA', 'en-IE'];
    voices = all.sort((a, b) => {
      const ia = pref.indexOf(a.lang.replace('_', '-')), ib = pref.indexOf(b.lang.replace('_', '-'));
      return (ia < 0 ? 9 : ia) - (ib < 0 ? 9 : ib);
    });
  }
  loadVoices();
  synth.addEventListener ? synth.addEventListener('voiceschanged', loadVoices) : (synth.onvoiceschanged = loadVoices);

  let activeBtn = null;
  function stop() {
    synth.cancel();
    if (activeBtn) { activeBtn.setAttribute('aria-pressed', 'false'); activeBtn.querySelector('span').textContent = 'Ouvir o áudio'; }
    activeBtn = null;
  }
  function utter(text, voice) {
    const u = new SpeechSynthesisUtterance(text);
    u.lang = voice ? voice.lang : 'en-US';
    if (voice) u.voice = voice;
    u.rate = 0.9;
    return u;
  }
  function speakLines(lines, btn) {
    stop();
    activeBtn = btn || null;
    if (btn) { btn.setAttribute('aria-pressed', 'true'); btn.querySelector('span').textContent = 'Parar'; }
    const speakers = {};
    let last;
    lines.forEach((line) => {
      const m = line.match(/^([A-Z][\w .'-]{0,24}):\s+(.*)$/);
      let voice = voices[0];
      let text = line;
      if (m) {
        if (!(m[1] in speakers)) speakers[m[1]] = Object.keys(speakers).length;
        voice = voices.length ? voices[speakers[m[1]] % Math.min(voices.length, 3)] : undefined;
        text = m[2];
      }
      last = utter(text.replace(/\*\*|\*/g, ''), voice);
      synth.speak(last);
    });
    if (last) last.onend = () => { if (activeBtn === btn) stop(); };
  }
  listenBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      if (activeBtn === btn) { stop(); return; }
      speakLines(JSON.parse(btn.dataset.script), btn);
    });
  });

  // clique para ouvir: glossário e exemplos
  document.querySelectorAll('.vocab dt, .explanation .examples p').forEach((el) => {
    el.dataset.say = '1';
    el.title = 'Clique para ouvir';
    el.addEventListener('click', () => {
      const text = el.textContent.replace(/\([^)]*\)/g, '').replace(/[→✗✓]/g, ' ').trim();
      if (text) { stop(); synth.speak(utter(text, voices[0])); }
    });
  });
  window.addEventListener('beforeprint', stop);
})();
