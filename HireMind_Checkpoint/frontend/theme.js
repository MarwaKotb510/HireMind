/* theme.js - decoration + Arabic/English page text. It never sends anything to the server.
   It does not remove or rewrite any original element in index.html: original symbols stay in the page, hidden by CSS
   (.orig-glyph) once the matching SVG icon has been added, and the Arabic text is applied at run time on top of the
   original English (switching back to English restores the original text exactly). */
(function () {
  'use strict';

  var S = {
    home: '<path d="M3 11l9-8 9 8"/><path d="M5 10v10h14V10"/><path d="M10 20v-6h4v6"/>',
    book: '<path d="M2 4h7a3 3 0 0 1 3 3v13a2 2 0 0 0-2-2H2z"/><path d="M22 4h-7a3 3 0 0 0-3 3v13a2 2 0 0 1 2-2h8z"/>',
    compass: '<circle cx="12" cy="12" r="9"/><path d="M15.5 8.5l-2 5-5 2 2-5z"/>',
    link: '<path d="M7 17L17 7"/><path d="M8 7h9v9"/>',
    chart: '<path d="M4 20V10"/><path d="M10 20V4"/><path d="M16 20v-7"/><path d="M22 20H2"/>',
    gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z"/>',
    map: '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    grad: '<path d="M2 9l10-5 10 5-10 5z"/><path d="M6 11.5V16c0 1.5 3 3 6 3s6-1.5 6-3v-4.5"/>',
    scale: '<path d="M12 3v18"/><path d="M5 7h14"/><path d="M5 7l-3 7a3 3 0 0 0 6 0z"/><path d="M19 7l-3 7a3 3 0 0 0 6 0z"/>',
    search: '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    plane: '<path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4z"/>',
    mic: '<rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5 11a7 7 0 0 0 14 0M12 18v3"/>'
  };

  function svg(name) {
    return '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">' + S[name] + '</svg>';
  }

  // put an SVG icon in front of a button's label; keep the original leading symbol (hidden by CSS)
  function decorate(btn, name, hideLeadingGlyph) {
    if (!btn || btn.querySelector('.ico')) return;
    var first = btn.firstChild;
    if (hideLeadingGlyph && first && first.nodeType === 3) {
      var m = first.textContent.match(/^(\s*)(\S+)(\s*)([\s\S]*)$/);
      if (m && Array.from(m[2]).length <= 2) {      // a lone symbol/emoji such as ⌂ ✦ ➤ 🎙
        var g = document.createElement('span');
        g.className = 'orig-glyph';
        g.setAttribute('aria-hidden', 'true');
        g.textContent = m[2];
        btn.insertBefore(g, first);
        first.textContent = m[4];
      }
    }
    var ico = document.createElement('span');
    ico.className = 'ico';
    ico.setAttribute('aria-hidden', 'true');
    ico.innerHTML = svg(name);          // static, trusted strings from this file only
    btn.insertBefore(ico, btn.firstChild);
  }

  function byLabel(btn, table) {
    var text = (btn.textContent || '').toLowerCase();
    for (var key in table) if (text.indexOf(key) !== -1) return table[key];
    return null;
  }


  /* ======================= Arabic / English page text ======================= */
  var AR = {
    'Language': 'اللغة',
    '◐ Contrast': '◐ تباين',
    'A−': 'أ−', 'A+': 'أ+',
    'Career Shift Coach': 'مدرّب التحوّل المهني',
    'PLAN · LEARN · GROW': 'خطّط · تعلّم · انمُ',
    'Home': 'الرئيسية', 'Learning Path': 'مسار التعلّم', 'Career Options': 'الخيارات المهنية',
    'Resources': 'المصادر', 'My Progress': 'تقدّمي', 'Settings': 'الإعدادات',
    'Your next chapter starts here.': 'فصلك القادم يبدأ من هنا.',
    'Small steps. Real progress.': 'خطوات صغيرة. تقدّم حقيقي.',
    "Hello! I'm your Career Shift Coach 💜": 'أهلًا! أنا مدرّب التحوّل المهني الخاص بك 💜',
    "Tell me about your background, goals, or any question you have. I'm here to help!": 'احكيلي عن خلفيتك وأهدافك أو أي سؤال عندك. أنا هنا عشان أساعدك!',
    'Your supportive career-learning assistant': 'مساعدك الداعم في التعلّم والتحوّل المهني',
    'Your learning profile': 'ملفك التعليمي',
    'Choose your experience level': 'اختر مستوى خبرتك',
    'Beginner': 'مبتدئ', 'Intermediate': 'متوسط', 'Advanced': 'متقدم',
    'Learning Progress': 'تقدّم التعلّم', 'Your learning journey': 'رحلتك في التعلّم',
    'Keep going, one step at a time!': 'كمّل، خطوة خطوة!',
    'Quick Actions': 'إجراءات سريعة',
    'Discover career paths': 'اكتشف المسارات المهنية', 'Build my study plan': 'ابنِ خطة دراستي',
    'Find learning resources': 'ابحث عن مصادر التعلّم',
    'Accessibility': 'إتاحة الاستخدام', 'Voice Input': 'الإدخال الصوتي',
    'Screen Reader Support': 'دعم قارئ الشاشة', 'Increase Text Size': 'تكبير حجم النص',
    'Accessibility options are available.': 'خيارات الإتاحة متاحة.',
    'Voice input is enabled.': 'تم تفعيل الإدخال الصوتي.', 'Voice input is disabled.': 'تم إيقاف الإدخال الصوتي.',
    'Screen reader announcements are enabled.': 'إعلانات قارئ الشاشة مفعّلة.',
    'Screen reader announcements are paused.': 'إعلانات قارئ الشاشة متوقفة مؤقتًا.',
    'A gentle reminder': 'تذكير لطيف',
    "You don't need to know everything today. Consistency matters more than speed.": 'مش لازم تعرف كل حاجة النهاردة. الاستمرارية أهم من السرعة.',
    'Explore career options': 'استكشف الخيارات المهنية', 'Create a learning plan': 'ابنِ خطة تعلّم',
    'Compare career paths': 'قارن بين المسارات', 'Find trusted resources': 'ابحث عن مصادر موثوقة',
    'You': 'أنت',
    'Listening...': 'جارٍ الاستماع…', 'Voice input added. Press Send.': 'تمت إضافة الكلام. اضغط إرسال.',
    'Could not capture voice. Please try again.': 'تعذّر التقاط الصوت. حاول مرة أخرى.',
    'Voice input is not supported in this browser. Try Chrome.': 'الإدخال الصوتي غير مدعوم في هذا المتصفح. جرّب Chrome.',
    // greetings written by the page itself (selectLevel)
    'Welcome! 😊 No previous technical experience is needed. We can start with the basics, one small step at a time.': 'أهلًا بيك! 😊 مش محتاج أي خبرة تقنية سابقة. نقدر نبدأ من الأساسيات، خطوة صغيرة في كل مرة.',
    'Tell me about your education, current work, and interests. We will find the right starting point for you.': 'احكيلي عن دراستك وشغلك الحالي واهتماماتك، وهنلاقي نقطة البداية المناسبة ليك.',
    "Welcome! Let's build on what you already know and turn it into practical career skills.": 'أهلًا بيك! خلينا نبني على اللي إنت عارفه ونحوّله لمهارات مهنية عملية.',
    "Welcome! Let's focus on your target role, deepen your technical skills, and prepare for technical opportunities.": 'أهلًا بيك! خلينا نركز على الوظيفة اللي مستهدفها، ونعمّق مهاراتك التقنية، ونستعد للفرص التقنية.',
    'Tell me about your current skills and the career path you want to explore.': 'احكيلي عن مهاراتك الحالية والمسار المهني اللي عايز تستكشفه.'
  };
  var AR_PROMPTS = {
    'Explore career options for my background': 'استكشف الخيارات المهنية المناسبة لخلفيتي',
    'Create a realistic learning roadmap for me': 'اعمل لي خطة تعلّم واقعية',
    'Compare two technology career paths': 'قارن بين مسارين مهنيين في التكنولوجيا',
    'Show me trusted free learning resources': 'وريني مصادر تعلّم مجانية وموثوقة',
    'Help me discover the best technology career for my background': 'ساعدني أكتشف أنسب مسار تقني لخلفيتي',
    'Build a weekly learning plan based on my available time': 'ابنِ لي خطة تعلّم أسبوعية على حسب وقتي المتاح',
    'Recommend reliable free learning resources': 'رشّح لي مصادر تعلّم مجانية موثوقة'
  };
  // Inside chat bubbles only these exact page-written texts are translated, never what the user or the model wrote.
  var BUBBLE_OK = {};
  ['Welcome! 😊 No previous technical experience is needed. We can start with the basics, one small step at a time.',
   'Tell me about your education, current work, and interests. We will find the right starting point for you.',
   "Welcome! Let's build on what you already know and turn it into practical career skills.",
   "Welcome! Let's focus on your target role, deepen your technical skills, and prepare for technical opportunities.",
   'Tell me about your current skills and the career path you want to explore.'].forEach(function (k) { BUBBLE_OK[k] = true; });
  var SKIP = '.step-card, .why-panel, .ai-disclosure, .mode-note, .inline-form, .dynamic-replies, textarea, script, style';

  var originals = [];            // [{node, text}] so English can be restored exactly
  var titleEnglish = document.title;

  function isAr() { return (document.getElementById('language') || {}).value === 'ar'; }
  function norm(t) { return String(t).replace(/\s+/g, ' ').trim(); }

  function lookup(text) {
    var k = norm(text);
    if (!k) return null;
    if (Object.prototype.hasOwnProperty.call(AR, k)) return { key: k, ar: AR[k], glyph: '' };
    var m = k.match(/^(\S{1,2})\s+(.+)$/);                 // "⌂ Home" style labels
    if (m && Object.prototype.hasOwnProperty.call(AR, m[2])) return { key: m[2], ar: AR[m[2]], glyph: m[1] + ' ' };
    return null;
  }

  function translateTextNode(node) {
    var el = node.parentElement;
    if (!el || el.closest(SKIP)) return;
    var hit = lookup(node.nodeValue);
    if (!hit) return;
    if (el.closest('.bubble') && !el.closest('.message-time') && !BUBBLE_OK[hit.key]) return;
    var lead = (node.nodeValue.match(/^\s*/) || [''])[0], tail = (node.nodeValue.match(/\s*$/) || [''])[0];
    originals.push({ node: node, text: node.nodeValue });
    node.nodeValue = lead + hit.glyph + hit.ar + tail;
  }

  function walk(root) {
    if (root.nodeType === 3) { translateTextNode(root); return; }
    if (root.nodeType !== 1) return;
    var tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null), n, list = [];
    while ((n = tw.nextNode())) list.push(n);
    list.forEach(translateTextNode);
  }

  function setPrompts(ar) {
    document.querySelectorAll('[data-prompt]').forEach(function (b) {
      if (!b.hasAttribute('data-prompt-en')) b.setAttribute('data-prompt-en', b.getAttribute('data-prompt'));
      var en = b.getAttribute('data-prompt-en');
      b.setAttribute('data-prompt', ar && AR_PROMPTS[en] ? AR_PROMPTS[en] : en);
    });
  }

  function applyLanguage() {
    var ar = isAr();
    // restore everything we translated before, then translate again if Arabic is selected
    originals.forEach(function (o) { if (o.node.isConnected) o.node.nodeValue = o.text; });
    originals = [];
    document.title = ar ? (AR[norm(titleEnglish)] || titleEnglish) : titleEnglish;
    setPrompts(ar);
    if (ar) walk(document.body);
    labels();
  }

  function autoDir(root) {
    (root.querySelectorAll ? root.querySelectorAll('.bubble p, .bubble strong') : []).forEach(function (p) {
      if (!p.hasAttribute('dir')) p.setAttribute('dir', 'auto');     // each message follows its own language
    });
  }

  function watch() {
    var obs = new MutationObserver(function (muts) {
      muts.forEach(function (m) {
        if (m.type === 'characterData') { if (isAr()) translateTextNode(m.target); return; }
        m.addedNodes.forEach(function (n) {
          if (n.nodeType === 1) autoDir(n);
          if (isAr()) walk(n);
        });
      });
    });
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
  }

  function favicon() {
    if (document.querySelector('link[rel~="icon"]')) return;
    var svgText = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48"><rect width="48" height="48" rx="12" fill="#0c1d31"/><rect x="9" y="27" width="7" height="13" rx="2" fill="#2dd4bf"/><rect x="20" y="19" width="7" height="21" rx="2" fill="#2dd4bf"/><rect x="31" y="11" width="7" height="29" rx="2" fill="#5eead4"/></svg>';
    var l = document.createElement('link');
    l.rel = 'icon'; l.href = 'data:image/svg+xml,' + encodeURIComponent(svgText);
    document.head.appendChild(l);
  }

  function init() {
    // sidebar navigation
    var navIcons = { 'home': 'home', 'learning path': 'book', 'career options': 'compass', 'resources': 'link', 'my progress': 'chart', 'settings': 'gear' };
    document.querySelectorAll('.nav button').forEach(function (b) {
      var n = byLabel(b, navIcons); if (n) decorate(b, n, true);
    });

    // quick actions card
    var actIcons = { 'discover': 'compass', 'study plan': 'map', 'learning resources': 'grad' };
    document.querySelectorAll('.action-list button').forEach(function (b) {
      var n = byLabel(b, actIcons); if (n) decorate(b, n, true);
    });

    // quick prompt chips (only chips without their own emoji)
    var chipIcons = { 'explore career': 'compass', 'learning plan': 'grad', 'compare': 'scale', 'trusted resources': 'search' };
    document.querySelectorAll('.chat-panel > .quick-prompts button').forEach(function (b) {
      var n = byLabel(b, chipIcons); if (n) decorate(b, n, false);
    });

    // composer buttons: SVG icon + screen-reader names
    var send = document.querySelector('.send');
    var voice = document.querySelector('.voice');
    if (send) decorate(send, 'plane', true);
    if (voice) decorate(voice, 'mic', true);

    favicon();
    autoDir(document.body);
    watch();
    labels();
    var lang = document.getElementById('language');
    if (lang) lang.addEventListener('change', applyLanguage);   // runs after the page's own handler
    if (isAr()) applyLanguage();

    // a new experience level rebuilds the greeting in English: let the page's own handler and ours run again
    var origSelect = window.selectLevel;
    if (typeof origSelect === 'function') {
      window.selectLevel = function (level) {
        origSelect(level);
        if (isAr() && lang) lang.dispatchEvent(new Event('change'));
      };
    }
  }

  function labels() {
    var ar = (document.getElementById('language') || {}).value === 'ar';
    function set(sel, en, arText) { var el = document.querySelector(sel); if (el) el.setAttribute('aria-label', ar ? arText : en); }
    set('.send', 'Send message', 'إرسال الرسالة');
    set('.voice', 'Voice input', 'الإدخال الصوتي');
    set('#userInput', 'Your message', 'رسالتك');
    set('#messages', 'Conversation', 'المحادثة');
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
