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

  // ---- síntese de voz (sempre com uma voz em inglês escolhida explicitamente)
  const synth = window.speechSynthesis;
  const listenBtns = document.querySelectorAll('.btn-listen');
  const NO_EN_VOICE = 'Não encontramos uma voz em inglês neste navegador/sistema, então o áudio não será lido ' +
    '(para não usar uma voz em português). Instale uma voz em inglês (Windows: Configurações › Hora e idioma › Fala) ' +
    'ou use o Chrome/Edge com internet. Em sala, o professor pode ler a transcrição do gabarito.';

  function notice(msg) {
    let el = document.getElementById('tts-notice');
    if (!el) {
      el = document.createElement('div');
      el.id = 'tts-notice';
      el.className = 'tts-notice no-print';
      el.setAttribute('role', 'alert');
      document.body.appendChild(el);
    }
    el.textContent = msg;
    el.hidden = false;
    clearTimeout(notice.t);
    notice.t = setTimeout(() => { el.hidden = true; }, 9000);
  }

  if (!synth || typeof SpeechSynthesisUtterance === 'undefined') {
    listenBtns.forEach((b) => {
      b.disabled = true;
      b.querySelector('span').textContent = 'Áudio indisponível neste navegador';
    });
    return;
  }

  const isEnglish = (v) => /^en([-_]|$)/i.test(v.lang);
  const langRank = (v) => {
    const l = v.lang.replace('_', '-').toLowerCase();
    return l === 'en-us' ? 0 : l === 'en-gb' ? 1 : 2;
  };
  function englishVoices() {
    return synth.getVoices().filter(isEnglish).sort((a, b) => langRank(a) - langRank(b));
  }
  // No Chrome a lista de vozes chega de forma assíncrona (evento voiceschanged).
  let voicesReady = null;
  function getEnglishVoices() {
    const now = englishVoices();
    if (now.length) return Promise.resolve(now);
    if (!voicesReady) {
      voicesReady = new Promise((resolve) => {
        const done = () => {
          synth.removeEventListener('voiceschanged', done);
          clearTimeout(timer);
          resolve(englishVoices());
        };
        const timer = setTimeout(done, 2500);
        synth.addEventListener('voiceschanged', done);
        synth.getVoices(); // dispara o carregamento em alguns navegadores
      }).then((list) => { voicesReady = null; return list; });
    }
    return voicesReady;
  }
  getEnglishVoices();

  let activeBtn = null;
  let queue = []; // mantém referências (o Chrome descarta utterances sem referência e o onend não dispara)
  function resetBtn() {
    if (activeBtn) { activeBtn.setAttribute('aria-pressed', 'false'); activeBtn.querySelector('span').textContent = 'Ouvir o áudio'; }
    activeBtn = null;
  }
  function stop() {
    synth.cancel();
    queue = [];
    resetBtn();
  }
  function utter(text, voice) {
    const u = new SpeechSynthesisUtterance(text);
    u.voice = voice;
    u.lang = voice.lang.replace('_', '-') || 'en-US';
    u.rate = 0.9;
    u.onerror = (e) => {
      if (e.error === 'interrupted' || e.error === 'canceled') return;
      stop();
      notice('Não foi possível tocar o áudio com a voz em inglês (' + voice.name + '). ' +
        'Vozes "Google" precisam de internet. Em sala, use a transcrição do gabarito.');
    };
    queue.push(u);
    return u;
  }
  const clean = (t) => t.replace(/\*\*|\*/g, '').replace(/_{3,}/g, ' blank ').trim();

  async function speakLines(lines, btn) {
    stop();
    const voices = await getEnglishVoices();
    if (!voices.length) { notice(NO_EN_VOICE); return; }
    activeBtn = btn || null;
    if (btn) { btn.setAttribute('aria-pressed', 'true'); btn.querySelector('span').textContent = 'Parar'; }
    // vozes diferentes para cada personagem, priorizando en-US e en-GB
    const pool = voices.slice(0, Math.min(voices.length, 4));
    const speakers = {};
    let last;
    lines.forEach((line) => {
      const m = line.match(/^([A-Z][\w .'-]{0,24}):\s+(.*)$/);
      let voice = pool[0];
      let text = line;
      if (m) {
        if (!(m[1] in speakers)) speakers[m[1]] = Object.keys(speakers).length;
        voice = pool[speakers[m[1]] % pool.length];
        text = m[2];
      }
      last = utter(clean(text), voice);
      synth.speak(last);
    });
    if (last) last.onend = () => { if (activeBtn === btn) { queue = []; resetBtn(); } };
  }
  listenBtns.forEach((btn) => {
    btn.addEventListener('click', () => {
      if (activeBtn === btn) { stop(); return; }
      speakLines(JSON.parse(btn.dataset.script), btn);
    });
  });

  // clique para ouvir: glossário e exemplos (texto em inglês; remove traduções entre parênteses)
  document.querySelectorAll('.vocab dt, .explanation .examples p').forEach((el) => {
    el.dataset.say = '1';
    el.title = 'Clique para ouvir';
    el.addEventListener('click', async () => {
      const text = el.textContent.replace(/\([^)]*\)/g, '').replace(/[→✗✓]/g, ' ').replace(/^[A-Z][\w .'-]{0,24}:\s+/, '').trim();
      if (!text) return;
      stop();
      const voices = await getEnglishVoices();
      if (!voices.length) { notice(NO_EN_VOICE); return; }
      synth.speak(utter(clean(text), voices[0]));
    });
  });
  window.addEventListener('beforeprint', stop);
})();
