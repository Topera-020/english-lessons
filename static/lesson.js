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
  // Remove marcações e acentos: nomes como "Florianópolis" são lidos pela mesma voz em inglês.
  const clean = (t) => t.replace(/\*\*|\*/g, '').replace(/_{3,}/g, ' blank ')
    .normalize('NFD').replace(/\p{M}/gu, '').trim();
  // "Nome: fala" -> o nome não é lido; serve para escolher a voz do personagem.
  const LABEL = /^(\p{Lu}[\p{L}\p{M}0-9 .'-]{0,24}):\s+(.*)$/u;

  // Gênero do personagem (para alternar voz feminina/masculina quando houver).
  const FEMALE = /^(woman|waitress|mrs\.?|ms\.?|miss|raquel|sara|paula|lara|helena|j[uú]lia|marina|clara|ingrid|amanda|cec[ií]lia|marta|j[eé]ssica|ana|beatriz|camila|fernanda|luana|patr[ií]cia|carla|let[ií]cia|mariana|bianca|daniela|renata|sofia|lia)\b/i;
  const MALE = /^(man|waiter|mr\.?|sir|lucas|gustavo|diego|jorge|bruno|marcos|f[aá]bio|renato|hugo|wagner|rodrigo|pedro|jo[aã]o|carlos|rafael|andr[eé]|paulo|tiago|felipe|ricardo|eduardo|leo|leonardo|mateus|gabriel)\b/i;
  const speakerGender = (name) => (FEMALE.test(name) ? 'f' : MALE.test(name) ? 'm' : '');
  // Gênero da voz pelo nome (a Web Speech API não informa). "Google US English" é feminina.
  const voiceGender = (v) =>
    /female|zira|hazel|susan|aria|jenny|libby|sonia|samantha|karen|moira|tessa|fiona|victoria|allison|\bava\b|serena|catherine|emma|michelle|joanna|kimberly|salli|ivy|kendra|\bamy\b|google us english/i.test(v.name) ? 'f'
      : /\bmale\b|david|mark|george|\bguy\b|ryan|thomas|\balex\b|\bfred\b|rishi|james|arthur|oliver|\beric\b|christopher|roger|steffan|brian|matthew|justin|joey|aaron|gordon|daniel/i.test(v.name) ? 'm' : '';

  function castVoices(lines, voices) {
    const cast = {};
    const used = new Set();
    let prev = '';
    lines.forEach((line) => {
      const m = line.match(LABEL);
      if (!m || cast[m[1]]) return;
      // papéis neutros (Customer, Receptionist...) ficam com o gênero oposto ao do personagem anterior
      const g = speakerGender(m[1]) || (prev === 'f' ? 'm' : prev === 'm' ? 'f' : '');
      const free = voices.filter((v) => !used.has(v));
      const pick = (g && free.find((v) => voiceGender(v) === g)) || free[0] ||
        voices[Object.keys(cast).length % voices.length];
      cast[m[1]] = pick;
      used.add(pick);
      prev = voiceGender(pick) || g;
    });
    return cast;
  }

  async function speakLines(lines, btn) {
    stop();
    const voices = await getEnglishVoices();
    if (!voices.length) { notice(NO_EN_VOICE); return; }
    activeBtn = btn || null;
    if (btn) { btn.setAttribute('aria-pressed', 'true'); btn.querySelector('span').textContent = 'Parar'; }
    const cast = castVoices(lines, voices);
    let last;
    lines.forEach((line) => {
      const m = line.match(LABEL);
      const voice = m ? cast[m[1]] : voices[0];
      const text = clean(m ? m[2] : line);
      if (!text) return;
      last = utter(text, voice);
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
      const text = el.textContent.replace(/\([^)]*\)/g, '').replace(/[→✗✓]/g, ' ').replace(LABEL, '$2').trim();
      if (!text) return;
      stop();
      const voices = await getEnglishVoices();
      if (!voices.length) { notice(NO_EN_VOICE); return; }
      synth.speak(utter(clean(text), voices[0]));
    });
  });
  // vídeo do YouTube sob demanda: a fachada vira iframe (youtube-nocookie) só no clique
  document.querySelectorAll('.video-frame[data-yt]').forEach((box) => {
    const play = box.querySelector('.video-play');
    if (!play) return;
    play.addEventListener('click', () => {
      stop();
      const f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(box.dataset.yt) + '?autoplay=1&rel=0';
      f.title = box.dataset.title || 'Vídeo do YouTube';
      f.loading = 'lazy';
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      f.referrerPolicy = 'strict-origin-when-cross-origin';
      box.replaceChildren(f);
      box.closest('.video')?.querySelector('figcaption')?.remove();
      f.focus();
    });
  });

  window.addEventListener('beforeprint', stop);
})();
