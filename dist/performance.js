'use strict';

// A rendering preference only. The catalog, source text and result limits are unchanged.
(() => {
  const KEY = 'motionlab-performance';
  const PAUSE_KEY = 'motionlab-motion-paused';
  const valid = value => value === 'high' || value === 'low';
  const storedMode = value => valid(value) ? value : 'high';
  const copy = {
    ko: {
      performance: '성능 모드 / 일반 모드', highLabel: '성능 모드', lowLabel: '일반 모드',
      low: '가벼운 효과를 사용합니다. 누르면 성능 모드로 전환합니다.',
      high: '실시간 효과를 사용할 수 있습니다. 누르면 일반 모드로 전환합니다.',
      motion: '모든 모션 일시정지', motionLabel: '모션 일시정지',
      paused: '모션이 일시정지되었습니다. 누르면 재생할 수 있습니다.',
      running: '누르면 화면의 모션이 일시정지됩니다.',
      reduced: '시스템의 모션 줄이기 설정에 따라 모션이 일시정지되어 있습니다.',
      shortcuts: '단축키', help: '키보드 단축키', search: '검색창으로 이동',
      arrows: '에셋 카드 사이 이동', enter: '선택한 에셋 상세 열기',
      activate: '선택한 링크 또는 버튼 열기', tab: '링크와 버튼 이동', escape: '열린 안내나 상세 닫기'
    },
    en: {
      performance: 'Performance mode / Standard mode', highLabel: 'Performance mode', lowLabel: 'Standard mode',
      low: 'Uses lightweight effects. Activate to switch to Performance mode.',
      high: 'Real-time effects are available. Activate to switch to Standard mode.',
      motion: 'Pause all motion', motionLabel: 'Pause all motion',
      paused: 'Motion is paused. Activate to allow playback.',
      running: 'Activate to pause motion on this page.',
      reduced: 'Motion is paused to respect the system reduced-motion setting.',
      shortcuts: 'Shortcuts', help: 'Keyboard shortcuts', search: 'Focus search',
      arrows: 'Move between asset cards', enter: 'Open the selected asset',
      activate: 'Activate the focused link or button', tab: 'Move between links and controls', escape: 'Close open help or details'
    }
  };
  let mode = 'high';
  let pausedByChoice = false;
  try { mode = storedMode(localStorage.getItem(KEY)); } catch (_) {}
  try { pausedByChoice = localStorage.getItem(PAUSE_KEY) === 'true'; } catch (_) {}
  function words(language) {
    const lang = ['ko', 'en'].includes(language) ? language : document.documentElement.lang === 'en' ? 'en' : 'ko';
    return copy[lang];
  }
  function describe(control, title, description) {
    control.title = `${title}. ${description}`;
    control.setAttribute('aria-label', title);
    const id = control.getAttribute('aria-describedby');
    if (id) {
      const hint = document.getElementById(id);
      if (hint) hint.textContent = description;
    }
  }
  function syncControls(language) {
    const wordsForLanguage = words(language);
    const high = mode === 'high';
    document.documentElement.dataset.performance = mode;
    for (const control of document.querySelectorAll('[data-performance-toggle]')) {
      control.textContent = high ? wordsForLanguage.highLabel : wordsForLanguage.lowLabel;
      control.setAttribute('aria-pressed', String(high));
      describe(control, wordsForLanguage.performance, high ? wordsForLanguage.high : wordsForLanguage.low);
    }
    for (const help of document.querySelectorAll('[data-keyboard-help]')) {
      const trigger = help.querySelector('summary');
      trigger.title = wordsForLanguage.help;
      trigger.setAttribute('aria-label', wordsForLanguage.help);
      for (const label of help.querySelectorAll('[data-shortcut-label]')) {
        label.textContent = wordsForLanguage[label.dataset.shortcutLabel];
      }
    }
  }
  function syncPause(control, language, paused, reduced) {
    const wordsForLanguage = words(language);
    const label = control.querySelector('[data-motion-label]') || control;
    const icon = control.querySelector('[data-motion-icon]');
    label.textContent = wordsForLanguage.motionLabel;
    if (icon) icon.textContent = 'Ⅱ';
    control.setAttribute('aria-pressed', String(paused));
    if (reduced) control.setAttribute('aria-disabled', 'true');
    else control.removeAttribute('aria-disabled');
    describe(control, wordsForLanguage.motion, reduced ? wordsForLanguage.reduced : paused ? wordsForLanguage.paused : wordsForLanguage.running);
  }
  function rememberPause(paused) {
    pausedByChoice = Boolean(paused);
    try {
      if (pausedByChoice) localStorage.setItem(PAUSE_KEY, 'true');
      else localStorage.removeItem(PAUSE_KEY);
    } catch (_) {}
  }
  function applyMode(value) {
    if (value === mode) return;
    mode = value;
    syncControls();
    document.dispatchEvent(new CustomEvent('motionlab:performance-change', { detail: { mode, low: mode === 'low' } }));
  }
  function setMode(value) {
    if (!valid(value) || value === mode) return;
    try { localStorage.setItem(KEY, value); } catch (_) {}
    applyMode(value);
  }
  window.MotionPerformance = Object.freeze({ get mode() { return mode; }, get low() { return mode === 'low'; },
    setMode, toggle: () => setMode(mode === 'low' ? 'high' : 'low'), syncControls });
  window.MotionControls = Object.freeze({ get pausedByChoice() { return pausedByChoice; }, rememberPause, syncPause });
  for (const control of document.querySelectorAll('[data-performance-toggle]')) control.addEventListener('click', window.MotionPerformance.toggle);
  for (const help of document.querySelectorAll('[data-keyboard-help]')) help.addEventListener('keydown', event => {
    if (event.key !== 'Escape' || !help.open) return;
    event.preventDefault();
    help.open = false;
    help.querySelector('summary').focus();
  });
  document.addEventListener('motionlab:language', event => syncControls(event.detail?.lang));
  window.addEventListener('storage', event => {
    if (event.key === PAUSE_KEY) {
      pausedByChoice = event.newValue === 'true';
      document.dispatchEvent(new CustomEvent('motionlab:pause-preference', { detail: { paused: pausedByChoice } }));
    }
    if (event.key !== KEY) return;
    applyMode(storedMode(event.newValue));
  });
  window.addEventListener('pageshow', event => {
    if (!event.persisted) return;
    try { applyMode(storedMode(localStorage.getItem(KEY))); } catch (_) {}
  });
  syncControls();
})();
