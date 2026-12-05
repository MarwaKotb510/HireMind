/* Side menu: Home, Learning Path, Career Options, Resources, My Progress, Settings.
   Each item opens a real panel in place of the chat. Nothing here invents advice: the panels only show
   the roadmap steps the user already has, or send a question to the coach through the normal chat. */
(function () {
  'use strict';
  var nav = document.querySelector('.nav');
  var chat = document.querySelector('.chat-panel');
  var langEl = document.getElementById('language');
  if (!nav || !chat) return;

  var KEYS = ['home', 'path', 'careers', 'resources', 'progress', 'settings'];
  var buttons = [].slice.call(nav.querySelectorAll('button'));
  var current = 'home';
  var confirmTimer = null;

  var panel = document.createElement('section');
  panel.id = 'viewPanel';
  panel.className = 'chat-panel view-panel';
  panel.hidden = true;
  panel.setAttribute('aria-labelledby', 'viewTitle');
  chat.parentNode.insertBefore(panel, chat.nextSibling);

  var css = document.createElement('style');
  css.textContent =
    '.view-panel{padding:22px;overflow:auto}' +
    '.chat-panel[hidden],.view-panel[hidden]{display:none!important}' +
    '.view-panel h2{margin:0 0 8px;font-size:22px}' +
    '.view-panel h2:focus{outline:3px solid #fbbf24;outline-offset:4px}' +
    '.view-panel p{margin:0 0 14px;line-height:1.6}' +
    '.view-panel .view-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:10px;margin:0 0 16px}' +
    '.view-panel button{cursor:pointer;font:inherit;padding:11px 14px;border-radius:14px;min-height:44px;' +
    'background:rgba(12,29,49,.9);border:1px solid rgba(45,212,191,.35);color:#eaf6fb;text-align:start}' +
    '.view-panel button:hover{border-color:#2dd4bf}' +
    '.view-panel button:focus-visible{outline:3px solid #fbbf24;outline-offset:2px}' +
    '.view-panel ol,.view-panel ul{padding-inline-start:22px;margin:0 0 16px;line-height:1.7}' +
    '.view-panel .view-note{opacity:.85;font-size:.95em}' +
    '.view-panel dl{display:grid;grid-template-columns:auto 1fr;gap:6px 18px;margin:0 0 16px}' +
    '.view-panel dt{font-weight:bold}.view-panel dd{margin:0}';
  document.head.appendChild(css);

  function ar() { return langEl && langEl.value === 'ar'; }

  var TEXT = {
    en: {
      path: 'Learning Path', careers: 'Career Options', resources: 'Resources', progress: 'My Progress', settings: 'Settings',
      pathEmpty: 'You do not have a roadmap yet. Ask the coach to build one, then your steps will appear here.',
      pathIntro: 'These are the steps from your current roadmap. To accept, edit or reject a step, use the buttons under it in the chat.',
      pathBuild: 'Build my roadmap', toChat: 'Go to the chat',
      status: { suggested: 'Suggested', accepted: 'Accepted', edited: 'Edited', rejected: 'Rejected' },
      careersIntro: 'The coach covers these eight tracks. Pick one to ask the coach about it in the chat.',
      careersAsk: function (n) { return 'Tell me about the ' + n + ' track: what the work involves and what skills it needs.'; },
      compare: 'Compare two tracks', comparePrompt: 'Compare two technology career paths',
      resIntro: 'Learning resources come from the coach\u2019s knowledge base. Each one shows whether the team has reviewed it.',
      resFind: 'Find trusted free resources', resFindPrompt: 'Show me trusted free learning resources',
      resSrc: 'Where does your information come from?', resSrcPrompt: 'Where does your information come from? How sure are you?',
      progIntro: 'This counts the steps in your current roadmap that you have decided on. It does not measure lessons you have finished.',
      total: 'Steps in your roadmap', decided: 'Accepted or edited', rejected: 'Rejected', waiting: 'Still suggested',
      progEmpty: 'No steps yet. Ask the coach to build a roadmap first.',
      setIntro: 'Change how the page looks and works. Voice input and screen reader announcements are in the Accessibility card next to the chat.',
      setLang: 'Language', setText: 'Text size', setContrast: 'High contrast', setReset: 'Start a new conversation',
      setConfirm: 'Press again to clear this conversation', setDone: 'The conversation on this page was cleared.',
      smaller: 'Smaller text (A\u2212)', larger: 'Larger text (A+)', toggle: 'Turn contrast on or off', goAccess: 'Go to the Accessibility card'
    },
    ar: {
      path: '\u0645\u0633\u0627\u0631 \u0627\u0644\u062a\u0639\u0644\u0651\u0645', careers: '\u0627\u0644\u062e\u064a\u0627\u0631\u0627\u062a \u0627\u0644\u0645\u0647\u0646\u064a\u0629', resources: '\u0627\u0644\u0645\u0635\u0627\u062f\u0631', progress: '\u062a\u0642\u062f\u0651\u0645\u064a', settings: '\u0627\u0644\u0625\u0639\u062f\u0627\u062f\u0627\u062a',
      pathEmpty: '\u0645\u0641\u064a\u0634 \u062e\u0637\u0629 \u0644\u0633\u0647. \u0627\u0637\u0644\u0628 \u0645\u0646 \u0627\u0644\u0645\u062f\u0631\u0651\u0628 \u064a\u0639\u0645\u0644 \u0648\u0627\u062d\u062f\u0629 \u0648\u0647\u062a\u0638\u0647\u0631 \u062e\u0637\u0648\u0627\u062a\u0643 \u0647\u0646\u0627.',
      pathIntro: '\u062f\u064a \u062e\u0637\u0648\u0627\u062a \u062e\u0637\u062a\u0643 \u0627\u0644\u062d\u0627\u0644\u064a\u0629. \u0644\u0642\u0628\u0648\u0644 \u062e\u0637\u0648\u0629 \u0623\u0648 \u062a\u0639\u062f\u064a\u0644\u0647\u0627 \u0623\u0648 \u0631\u0641\u0636\u0647\u0627\u060c \u0627\u0633\u062a\u062e\u062f\u0645 \u0627\u0644\u0623\u0632\u0631\u0627\u0631 \u062a\u062d\u062a\u0647\u0627 \u0641\u064a \u0627\u0644\u0634\u0627\u062a.',
      pathBuild: '\u0627\u0639\u0645\u0644 \u0644\u064a \u062e\u0637\u0629', toChat: '\u0631\u0648\u062d \u0644\u0644\u0634\u0627\u062a',
      status: { suggested: '\u0645\u0642\u062a\u0631\u062d\u0629', accepted: '\u0645\u0642\u0628\u0648\u0644\u0629', edited: '\u0645\u0639\u062f\u0651\u0644\u0629', rejected: '\u0645\u0631\u0641\u0648\u0636\u0629' },
      careersIntro: '\u0627\u0644\u0645\u062f\u0631\u0651\u0628 \u0628\u064a\u063a\u0637\u0651\u064a \u0627\u0644\u062a\u0645\u0627\u0646\u064a\u0629 \u0645\u0633\u0627\u0631\u0627\u062a \u062f\u064a. \u0627\u062e\u062a\u0627\u0631 \u0648\u0627\u062d\u062f \u0648\u0627\u0633\u0623\u0644\u0647 \u0639\u0646\u0647 \u0641\u064a \u0627\u0644\u0634\u0627\u062a.',
      careersAsk: function (n) { return '\u0627\u062d\u0643\u064a\u0644\u064a \u0639\u0646 \u0645\u0633\u0627\u0631 ' + n + ': \u0625\u064a\u0647 \u0627\u0644\u0634\u063a\u0644 \u0641\u064a\u0647 \u0648\u0625\u064a\u0647 \u0627\u0644\u0645\u0647\u0627\u0631\u0627\u062a \u0627\u0644\u0645\u0637\u0644\u0648\u0628\u0629\u061f'; },
      compare: '\u0642\u0627\u0631\u0646 \u0628\u064a\u0646 \u0645\u0633\u0627\u0631\u064a\u0646', comparePrompt: '\u0642\u0627\u0631\u0646 \u0628\u064a\u0646 \u0645\u0633\u0627\u0631\u064a\u0646 \u0645\u0647\u0646\u064a\u064a\u0646 \u0641\u064a \u0627\u0644\u062a\u0643\u0646\u0648\u0644\u0648\u062c\u064a\u0627',
      resIntro: '\u0645\u0635\u0627\u062f\u0631 \u0627\u0644\u062a\u0639\u0644\u0651\u0645 \u0628\u062a\u064a\u062c\u064a \u0645\u0646 \u0642\u0627\u0639\u062f\u0629 \u0645\u0639\u0631\u0641\u0629 \u0627\u0644\u0645\u062f\u0631\u0651\u0628\u060c \u0648\u0643\u0644 \u0648\u0627\u062d\u062f \u0628\u064a\u0628\u064a\u0651\u0646 \u0625\u0630\u0627 \u0627\u0644\u0641\u0631\u064a\u0642 \u0631\u0627\u062c\u0639\u0647 \u0648\u0644\u0627 \u0644\u0623.',
      resFind: '\u0627\u0628\u062d\u062b \u0639\u0646 \u0645\u0635\u0627\u062f\u0631 \u0645\u062c\u0627\u0646\u064a\u0629 \u0645\u0648\u062b\u0648\u0642\u0629', resFindPrompt: '\u0648\u0631\u064a\u0646\u064a \u0645\u0635\u0627\u062f\u0631 \u062a\u0639\u0644\u0651\u0645 \u0645\u062c\u0627\u0646\u064a\u0629 \u0648\u0645\u0648\u062b\u0648\u0642\u0629',
      resSrc: '\u0645\u0646\u064a\u0646 \u0628\u062a\u062c\u064a\u0628 \u0645\u0639\u0644\u0648\u0645\u0627\u062a\u0643\u061f', resSrcPrompt: '\u0645\u0646\u064a\u0646 \u0628\u062a\u062c\u064a\u0628 \u0645\u0639\u0644\u0648\u0645\u0627\u062a\u0643\u061f \u0648\u0645\u062a\u0623\u0643\u062f \u0645\u0646\u0647\u0627 \u0642\u062f \u0625\u064a\u0647\u061f',
      progIntro: '\u062f\u0647 \u0628\u064a\u0639\u062f\u0651 \u0627\u0644\u062e\u0637\u0648\u0627\u062a \u0641\u064a \u062e\u0637\u062a\u0643 \u0627\u0644\u062d\u0627\u0644\u064a\u0629 \u0627\u0644\u0644\u064a \u0642\u0631\u0651\u0631\u062a \u0641\u064a\u0647\u0627. \u0645\u0634 \u0628\u064a\u0642\u064a\u0633 \u0627\u0644\u062f\u0631\u0648\u0633 \u0627\u0644\u0644\u064a \u062e\u0644\u0651\u0635\u062a\u0647\u0627.',
      total: '\u0639\u062f\u062f \u062e\u0637\u0648\u0627\u062a \u062e\u0637\u062a\u0643', decided: '\u0645\u0642\u0628\u0648\u0644\u0629 \u0623\u0648 \u0645\u0639\u062f\u0651\u0644\u0629', rejected: '\u0645\u0631\u0641\u0648\u0636\u0629', waiting: '\u0644\u0633\u0647 \u0645\u0642\u062a\u0631\u062d\u0629',
      progEmpty: '\u0645\u0641\u064a\u0634 \u062e\u0637\u0648\u0627\u062a \u0644\u0633\u0647. \u0627\u0637\u0644\u0628 \u0645\u0646 \u0627\u0644\u0645\u062f\u0631\u0651\u0628 \u064a\u0639\u0645\u0644 \u062e\u0637\u0629 \u0627\u0644\u0623\u0648\u0644.',
      setIntro: '\u063a\u064a\u0651\u0631 \u0634\u0643\u0644 \u0627\u0644\u0635\u0641\u062d\u0629 \u0648\u0625\u0632\u0627\u064a \u0628\u062a\u0634\u062a\u063a\u0644. \u0627\u0644\u0625\u062f\u062e\u0627\u0644 \u0627\u0644\u0635\u0648\u062a\u064a \u0648\u0625\u0639\u0644\u0627\u0646\u0627\u062a \u0642\u0627\u0631\u0626 \u0627\u0644\u0634\u0627\u0634\u0629 \u0641\u064a \u0643\u0627\u0631\u062a \u0625\u0645\u0643\u0627\u0646\u064a\u0629 \u0627\u0644\u0648\u0635\u0648\u0644 \u062c\u0646\u0628 \u0627\u0644\u0634\u0627\u062a.',
      setLang: '\u0627\u0644\u0644\u063a\u0629', setText: '\u062d\u062c\u0645 \u0627\u0644\u062e\u0637', setContrast: '\u062a\u0628\u0627\u064a\u0646 \u0639\u0627\u0644\u064a', setReset: '\u0627\u0628\u062f\u0623 \u0645\u062d\u0627\u062f\u062b\u0629 \u062c\u062f\u064a\u062f\u0629',
      setConfirm: '\u0627\u0636\u063a\u0637 \u062a\u0627\u0646\u064a \u0644\u0645\u0633\u062d \u0627\u0644\u0645\u062d\u0627\u062f\u062b\u0629', setDone: '\u0627\u062a\u0645\u0633\u062d\u062a \u0627\u0644\u0645\u062d\u0627\u062f\u062b\u0629 \u0645\u0646 \u0627\u0644\u0635\u0641\u062d\u0629.',
      smaller: '\u062e\u0637 \u0623\u0635\u063a\u0631 (A\u2212)', larger: '\u062e\u0637 \u0623\u0643\u0628\u0631 (A+)', toggle: '\u0634\u063a\u0651\u0644 \u0623\u0648 \u0623\u0648\u0642\u0641 \u0627\u0644\u062a\u0628\u0627\u064a\u0646', goAccess: '\u0631\u0648\u062d \u0644\u0643\u0627\u0631\u062a \u0625\u0645\u0643\u0627\u0646\u064a\u0629 \u0627\u0644\u0648\u0635\u0648\u0644'
    }
  };
  var TRACKS = [
    ['Frontend', '\u062a\u0637\u0648\u064a\u0631 \u0627\u0644\u0648\u0627\u062c\u0647\u0629 \u0627\u0644\u0623\u0645\u0627\u0645\u064a\u0629 (Frontend)'], ['Backend', '\u062a\u0637\u0648\u064a\u0631 \u0627\u0644\u062e\u0644\u0641\u064a\u0629 (Backend)'],
    ['Data Analysis', '\u062a\u062d\u0644\u064a\u0644 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a'], ['Data Science / AI-ML', '\u0639\u0644\u0645 \u0627\u0644\u0628\u064a\u0627\u0646\u0627\u062a / \u0627\u0644\u0630\u0643\u0627\u0621 \u0627\u0644\u0627\u0635\u0637\u0646\u0627\u0639\u064a'],
    ['QA / Testing', '\u0627\u062e\u062a\u0628\u0627\u0631 \u0627\u0644\u062c\u0648\u062f\u0629 (QA)'], ['Cybersecurity', '\u0627\u0644\u0623\u0645\u0646 \u0627\u0644\u0633\u064a\u0628\u0631\u0627\u0646\u064a'],
    ['DevOps / Cloud', 'DevOps / \u0627\u0644\u0633\u062d\u0627\u0628\u0629'], ['UI/UX', '\u062a\u0635\u0645\u064a\u0645 \u062a\u062c\u0631\u0628\u0629 \u0627\u0644\u0645\u0633\u062a\u062e\u062f\u0645 (UI/UX)']
  ];

  function t() { return ar() ? TEXT.ar : TEXT.en; }
  function el(tag, text, cls) { var e = document.createElement(tag); if (text != null) e.textContent = text; if (cls) e.className = cls; return e; }
  function btn(label, onClick) { var b = el('button', label); b.type = 'button'; b.addEventListener('click', onClick); return b; }
  function grid() { return el('div', null, 'view-grid'); }
  function steps() { return typeof window.getRoadmapSteps === 'function' ? window.getRoadmapSteps() : []; }

  function askInChat(text) {                 // the same path as typing the question in the chat
    show('home');
    if (typeof window.addMessage === 'function') window.addMessage(text, 'user');
    if (typeof window.sendMessage === 'function') window.sendMessage(text);
  }

  var builders = {
    path: function (box) {
      var s = steps(), tx = t();
      if (!s.length) {
        box.appendChild(el('p', tx.pathEmpty));
        var g = grid(); g.appendChild(btn(tx.pathBuild, function () { askInChat(ar() ? '\u0627\u0639\u0645\u0644 \u0644\u064a \u062e\u0637\u0629 \u062a\u0639\u0644\u0651\u0645 \u0648\u0627\u0642\u0639\u064a\u0629' : 'Create a realistic learning roadmap for me'); })); box.appendChild(g);
        return;
      }
      box.appendChild(el('p', tx.pathIntro));
      var ol = el('ol');
      s.forEach(function (x) {
        var li = el('li'); li.appendChild(el('strong', x.title));
        li.appendChild(document.createTextNode(' (' + (tx.status[x.status] || x.status) + ')'));
        if (x.next_action) li.appendChild(el('div', x.next_action, 'view-note'));
        ol.appendChild(li);
      });
      box.appendChild(ol);
      var g2 = grid(); g2.appendChild(btn(tx.toChat, function () { show('home'); })); box.appendChild(g2);
    },
    careers: function (box) {
      var tx = t(); box.appendChild(el('p', tx.careersIntro));
      var g = grid();
      TRACKS.forEach(function (tr) {
        g.appendChild(btn(ar() ? tr[1] : tr[0], function () { askInChat(tx.careersAsk(ar() ? tr[1] : tr[0])); }));
      });
      g.appendChild(btn(tx.compare, function () { askInChat(tx.comparePrompt); }));
      box.appendChild(g);
    },
    resources: function (box) {
      var tx = t(); box.appendChild(el('p', tx.resIntro));
      var g = grid();
      g.appendChild(btn(tx.resFind, function () { askInChat(tx.resFindPrompt); }));
      g.appendChild(btn(tx.resSrc, function () { askInChat(tx.resSrcPrompt); }));
      box.appendChild(g);
    },
    progress: function (box) {
      var tx = t(), s = steps(); box.appendChild(el('p', tx.progIntro));
      if (!s.length) { box.appendChild(el('p', tx.progEmpty)); var g = grid(); g.appendChild(btn(tx.pathBuild, function () { askInChat(ar() ? '\u0627\u0639\u0645\u0644 \u0644\u064a \u062e\u0637\u0629 \u062a\u0639\u0644\u0651\u0645 \u0648\u0627\u0642\u0639\u064a\u0629' : 'Create a realistic learning roadmap for me'); })); box.appendChild(g); return; }
      var n = function (st) { return s.filter(function (x) { return x.status === st; }).length; };
      var dl = el('dl');
      [[tx.total, s.length], [tx.decided, n('accepted') + n('edited')], [tx.rejected, n('rejected')], [tx.waiting, n('suggested')]].forEach(function (r) {
        dl.appendChild(el('dt', r[0])); dl.appendChild(el('dd', String(r[1])));
      });
      box.appendChild(dl);
    },
    settings: function (box) {
      var tx = t(); box.appendChild(el('p', tx.setIntro));
      var g = grid();
      g.appendChild(btn('English', function () { setLanguage('en'); }));
      g.appendChild(btn('\u0627\u0644\u0639\u0631\u0628\u064a\u0629', function () { setLanguage('ar'); }));
      g.appendChild(btn(tx.smaller, function () { var b = document.getElementById('smallerText'); if (b) b.click(); }));
      g.appendChild(btn(tx.larger, function () { var b = document.getElementById('largerText'); if (b) b.click(); }));
      g.appendChild(btn(tx.toggle, function () { var b = document.getElementById('contrastBtn'); if (b) b.click(); }));
      g.appendChild(btn(tx.goAccess, function () { show('home'); var c = document.getElementById('voiceToggle'); if (c) c.focus(); }));
      box.appendChild(g);
      var status = el('p', ''); status.setAttribute('role', 'status');
      var reset = btn(tx.setReset, function () {
        if (!reset.getAttribute('data-sure')) {
          reset.setAttribute('data-sure', '1'); reset.textContent = tx.setConfirm;
          clearTimeout(confirmTimer);
          confirmTimer = setTimeout(function () { reset.removeAttribute('data-sure'); reset.textContent = tx.setReset; }, 5000);
          return;
        }
        reset.removeAttribute('data-sure'); reset.textContent = tx.setReset;
        if (typeof window.selectLevel === 'function') window.selectLevel('beginner');
        status.textContent = tx.setDone;
      });
      var g2 = grid(); g2.appendChild(reset); box.appendChild(g2); box.appendChild(status);
    }
  };

  function setLanguage(code) {
    if (!langEl) return;
    langEl.value = code;
    langEl.dispatchEvent(new Event('change'));
  }

  function render() {
    if (current === 'home') return;
    panel.textContent = '';
    panel.dir = ar() ? 'rtl' : 'ltr';
    var h = el('h2', t()[current]); h.id = 'viewTitle'; h.tabIndex = -1;
    panel.appendChild(h);
    builders[current](panel);
  }

  function show(key, moveFocus) {
    current = key;
    buttons.forEach(function (b, i) {
      var on = KEYS[i] === key;
      b.classList.toggle('active', on);
      if (on) b.setAttribute('aria-current', 'page'); else b.removeAttribute('aria-current');
    });
    if (key === 'home') {
      panel.hidden = true; chat.hidden = false;
      if (moveFocus) { var inp = document.getElementById('userInput'); if (inp) inp.focus(); }
      return;
    }
    chat.hidden = true; panel.hidden = false;
    render();
    if (moveFocus !== false) { var title = document.getElementById('viewTitle'); if (title) title.focus(); }
  }

  buttons.forEach(function (b, i) {
    if (!KEYS[i]) return;
    b.type = 'button';
    b.addEventListener('click', function () { show(KEYS[i], true); });
  });
  if (langEl) langEl.addEventListener('change', function () { render(); });

  // typing in the chat or using a quick action always brings the chat back
  document.addEventListener('click', function (e) {
    var q = e.target.closest && e.target.closest('[data-prompt]');
    if (q && current !== 'home') show('home', false);
  }, true);
  var form = document.getElementById('chatForm');
  if (form) form.addEventListener('submit', function () { if (current !== 'home') show('home', false); }, true);
})();
