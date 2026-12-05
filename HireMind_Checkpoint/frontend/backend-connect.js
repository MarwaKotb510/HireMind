/* backend-connect.js
   Connects the page to the real backend (POST /chat) and adds the project features that the original page did
   not have: AI disclosure, step cards, "Why this step?", Accept / Edit / Reject, evidence labels in words,
   and quick replies from the bot.

   It REPLACES only the demo behaviour of sendMessage (the fake setTimeout reply). Nothing in index.html is edited.
   All text coming from the server is inserted with textContent (never innerHTML). */
(function () {
  'use strict';

  var API_URL = '/chat';
  var TIMEOUT_MS = 90000;

  var $ = function (id) { return document.getElementById(id); };
  var messagesEl = $('messages');
  var inputEl = $('userInput');
  var langEl = $('language');
  var formEl = $('chatForm');
  var sendBtn = document.querySelector('.send');
  var statusEl = $('voiceStatus');

  var T = {
    en: {
      disclosure: 'You are chatting with an AI assistant, not a human adviser. It gives guidance based on a small team-written knowledge base. It can suggest tracks, explain why, and build a step plan. It cannot promise jobs, salaries or timelines, and it cannot tell you to quit your job. Your messages are sent to external AI services (Google Gemini for search, Groq for answers), so please do not type personal data.',
      thinking: 'Thinking…',
      stepsTitle: 'Suggested steps',
      why: 'Why this step?', accept: 'Accept', edit: 'Edit', reject: 'Reject', close: 'Close', apply: 'Apply', cancel: 'Cancel',
      rejectBtn: 'Reject step',
      status: { suggested: 'Suggested', accepted: 'Accepted', edited: 'Edited', rejected: 'Rejected' },
      verified: 'Verified source', unverified: 'Unverified source',
      verifiedLong: 'Verified: the team reviewed this source.',
      unverifiedLong: 'Unverified: the team has not reviewed this source yet, so treat it as a lead to check, not as confirmed.',
      yourWords: 'Your words', requirement: 'Track requirement', reasoning: 'Reasoning', sources: 'Sources', chunks: 'Knowledge-base chunks', labelHeading: 'Evidence label',
      notReviewed: 'not reviewed yet', reviewedOn: 'reviewed on',
      editLabel: 'What should change? (for example: only 4 hours a week)',
      rejectLabel: 'Why are you rejecting it? (optional)',
      acceptMsg: 'Accept step: ', rejectMsg: 'Reject step: ',
      modes: {
        recommendation: 'Based on the knowledge base. Guidance, not a guarantee.',
        clarifying: 'No recommendation yet: I need a little more information first.',
        fallback: 'No supported answer found, so this is not a recommendation.',
        safety: 'Safety note: I cannot promise jobs, salaries or timelines, or help invent experience.',
        scope: 'This is outside what I can help with.',
        info: '',
        action_ack: ''
      },
      errInvalid: 'Please type a message of 1 to 2000 characters.',
      errServer: 'The service is unavailable right now. Please try again in a moment.',
      errNetwork: 'I could not reach the server. Please check that it is running and try again.',
      errTimeout: 'The answer took too long. Please try again.'
    },
    ar: {
      disclosure: 'أنت تتحدث مع مساعد ذكاء اصطناعي، مش مستشار بشري. بيقدم إرشاد من قاعدة معرفة صغيرة كتبها الفريق. يقدر يقترح مسارات ويشرح السبب ويبني خطة بخطوات. ما يقدرش يوعد بوظيفة أو مرتب أو مدة، وما يقدرش يقولك تسيب شغلك. رسايلك بتتبعت لخدمات ذكاء اصطناعي خارجية (Google Gemini للبحث وGroq للإجابة)، فمن فضلك ما تكتبش بيانات شخصية.',
      thinking: 'جارٍ التفكير…',
      stepsTitle: 'الخطوات المقترحة',
      why: 'ليه الخطوة دي؟', accept: 'قبول', edit: 'تعديل', reject: 'رفض', close: 'إغلاق', apply: 'تطبيق', cancel: 'إلغاء',
      rejectBtn: 'ارفض الخطوة',
      status: { suggested: 'مقترحة', accepted: 'مقبولة', edited: 'معدّلة', rejected: 'مرفوضة' },
      verified: 'مصدر موثّق', unverified: 'مصدر غير موثّق',
      verifiedLong: 'موثّق: الفريق راجع المصدر ده.',
      unverifiedLong: 'غير موثّق: الفريق لسه ما راجعش المصدر ده، فاعتبره نقطة بداية للتأكد مش معلومة مؤكدة.',
      yourWords: 'كلامك', requirement: 'متطلب المسار', reasoning: 'السبب', sources: 'المصادر', chunks: 'أجزاء قاعدة المعرفة', labelHeading: 'حالة الدليل',
      notReviewed: 'لم تتم مراجعته بعد', reviewedOn: 'روجع في',
      editLabel: 'إيه اللي عايز تغيّره؟ (مثلًا: 4 ساعات بس في الأسبوع)',
      rejectLabel: 'ليه رافض الخطوة؟ (اختياري)',
      acceptMsg: 'قبول الخطوة: ', rejectMsg: 'رفض الخطوة: ',
      modes: {
        recommendation: 'مبني على قاعدة المعرفة. إرشاد وليس ضمانًا.',
        clarifying: 'لسه مفيش توصية: محتاج معلومة زيادة الأول.',
        fallback: 'ما لقيتش إجابة مدعومة بالمصادر، فده مش توصية.',
        safety: 'ملاحظة أمان: ما أقدرش أوعد بوظيفة أو مرتب أو مدة، ولا أساعد في اختلاق خبرة.',
        scope: 'ده خارج اللي أقدر أساعد فيه.',
        info: '',
        action_ack: ''
      },
      errInvalid: 'من فضلك اكتب رسالة من حرف واحد إلى 2000 حرف.',
      errServer: 'الخدمة غير متاحة دلوقتي. حاول تاني بعد شوية.',
      errNetwork: 'ما قدرتش أوصل للسيرفر. اتأكد إنه شغال وحاول تاني.',
      errTimeout: 'الإجابة أخدت وقت طويل. حاول تاني.'
    }
  };
  function lang() { return langEl && langEl.value === 'ar' ? 'ar' : 'en'; }
  function t() { return T[lang()]; }

  /* ---------- injected component styles (variables fall back to a light look if theme.css is absent) ---------- */
  var css = [
    '.ai-disclosure{margin:0 0 12px;padding:10px 14px;border-radius:14px;font-size:13px;line-height:1.6;',
    ' background:var(--fc-bg,#f4f2ff);border:1px solid var(--fc-border,#ddd3ff);color:var(--fc-text,#18213d)}',
    '.ai-disclosure strong{color:var(--fc-ok,#4e40a6)}',
    '.mode-note{margin:8px 0 0;font-size:12px;color:var(--fc-muted,#68718d)}',
    '.step-list{margin-top:12px;display:grid;gap:10px}',
    '.step-list h4{margin:0;font-size:14px;color:var(--fc-text,#18213d)}',
    '.step-card{background:var(--fc-bg,#faf9ff);border:1px solid var(--fc-border,#ddd3ff);border-radius:16px;padding:12px 14px;color:var(--fc-text,#18213d)}',
    '.step-card h5{margin:0 0 4px;font-size:15px}',
    '.step-card p{margin:4px 0}',
    '.step-badges{display:flex;flex-wrap:wrap;gap:6px;margin:6px 0}',
    '.badge{display:inline-block;padding:3px 10px;border-radius:999px;font-size:12px;border:1px solid var(--fc-border,#ddd3ff);color:var(--fc-text,#18213d)}',
    '.badge.ok{border-color:var(--fc-ok,#2dd4bf)}',
    '.badge.warn{border-color:var(--fc-warn,#d97706)}',
    '.step-actions{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}',
    '.step-actions button,.inline-form button{min-height:40px;padding:8px 14px;border-radius:12px;border:1px solid var(--fc-border,#ddd3ff);',
    ' background:transparent;color:var(--fc-text,#18213d)}',
    '.step-actions button.primary,.inline-form button.primary{background:var(--fc-accent,#6554c0);color:var(--fc-accent-text,#fff);border-color:transparent}',
    '.step-actions button:hover,.inline-form button:hover{border-color:var(--fc-accent,#6554c0)}',
    '.why-panel{margin-top:10px;padding:12px 14px;border-radius:14px;border:1px dashed var(--fc-border,#ddd3ff);font-size:14px;line-height:1.65}',
    '.why-panel:focus-visible{outline:3px solid orange;outline-offset:3px}',
    '.why-panel h6{margin:10px 0 2px;font-size:12px;letter-spacing:.04em;color:var(--fc-muted,#68718d)}',
    '.why-panel blockquote{margin:0;padding-inline-start:10px;border-inline-start:3px solid var(--fc-accent,#6554c0)}',
    '.why-panel ul{margin:2px 0 0;padding-inline-start:20px}',
    '.why-panel a{color:var(--fc-ok,#4e40a6)}',
    '.why-panel button{min-height:40px;padding:8px 14px;border-radius:12px;border:1px solid var(--fc-border,#ddd3ff);background:transparent;color:var(--fc-text,#18213d)}',
    '.why-panel button:hover{border-color:var(--fc-accent,#6554c0)}',
    '.inline-form{display:grid;gap:8px;margin-top:10px}',
    '.inline-form input{padding:10px;border-radius:10px;border:1px solid var(--fc-border,#ddd3ff);background:transparent;color:var(--fc-text,#18213d)}',
    '.inline-form .row{display:flex;gap:8px;flex-wrap:wrap}',
    '.step-list.superseded .step-actions{display:none}',
    '.step-list.superseded{opacity:.75}'
  ].join('\n');
  var styleEl = document.createElement('style');
  styleEl.id = 'features-style';
  styleEl.textContent = css;
  document.head.appendChild(styleEl);

  /* ---------- state ---------- */
  var history = [];      // [{role:'user'|'bot', text}]
  var steps = [];        // current plan: [{id,title,next_action,status}]
  var whyMap = {};       // step id -> why object from the server
  var busy = false;

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }

  /* ---------- AI disclosure (first-message requirement: what it can and cannot do) ---------- */
  var disclosure = null;
  function showDisclosure() {
    var panel = document.querySelector('.chat-panel');
    var heading = document.querySelector('.chat-heading');
    if (!panel || !heading) return;
    if (!disclosure) {
      disclosure = el('p', 'ai-disclosure');
      disclosure.id = 'aiDisclosure';
      disclosure.setAttribute('role', 'note');
      heading.insertAdjacentElement('afterend', disclosure);
    }
    var label = lang() === 'ar' ? 'إفصاح: ' : 'AI disclosure: ';
    disclosure.textContent = '';
    disclosure.appendChild(el('strong', null, label));
    disclosure.appendChild(document.createTextNode(t().disclosure));
    disclosure.setAttribute('dir', 'auto');
  }

  /* ---------- helpers for the last rendered bot message ---------- */
  function lastBotWrap() {
    var rows = messagesEl.querySelectorAll('.message.bot');
    var row = rows[rows.length - 1];
    return row ? { row: row, wrap: row.lastElementChild } : null;
  }

  function setBusy(on) {
    busy = on;
    if (sendBtn) sendBtn.disabled = on;
    messagesEl.setAttribute('aria-busy', on ? 'true' : 'false');
    if (statusEl) statusEl.textContent = on ? t().thinking : '';
  }

  function showError(text) { window.addMessage(text, 'bot'); }

  /* ---------- rendering of server data ---------- */
  function safeUrl(u) { return typeof u === 'string' && /^https?:\/\//i.test(u) ? u : null; }

  function labelBadge(why) {
    var ok = why && why.label === 'verified';
    var b = el('span', 'badge ' + (ok ? 'ok' : 'warn'), ok ? t().verified : t().unverified);
    return b;
  }

  function statusBadge(status) {
    return el('span', 'badge', (t().status[status] || status));
  }

  function buildWhyPanel(step, why, whyBtn) {
    var p = el('div', 'why-panel');
    p.setAttribute('role', 'region');
    p.setAttribute('aria-label', t().why + ' ' + step.title);
    p.setAttribute('tabindex', '-1');
    p.setAttribute('dir', 'auto');

    function row(head, node) { p.appendChild(el('h6', null, head)); p.appendChild(node); }

    if (!why) { p.appendChild(el('p', null, '—')); return p; }

    var q = el('blockquote', null, '“' + (why.user_words || '') + '”');
    row(t().yourWords, q);
    row(t().requirement, el('p', null, why.track_requirement || ''));
    row(t().reasoning, el('p', null, why.reasoning || ''));

    var ul = el('ul');
    (why.sources || []).forEach(function (s) {
      var li = el('li');
      var url = safeUrl(s.url);
      if (url) {
        var a = el('a', null, s.title || s.source_id);
        a.href = url; a.target = '_blank'; a.rel = 'noopener noreferrer';
        li.appendChild(a);
      } else {
        li.appendChild(document.createTextNode(s.title || s.source_id));
      }
      var meta = ' (' + s.source_id + ', ' + (s.last_reviewed ? t().reviewedOn + ' ' + s.last_reviewed : t().notReviewed) + ')';
      li.appendChild(document.createTextNode(meta));
      ul.appendChild(li);
    });
    row(t().sources, ul);

    row(t().chunks, el('p', null, (why.chunk_ids || []).join(', ')));
    row(t().labelHeading, el('p', null, why.label === 'verified' ? t().verifiedLong : t().unverifiedLong));

    var close = el('button', null, t().close);
    close.type = 'button';
    close.style.marginTop = '10px';
    close.addEventListener('click', function () { closeWhy(p, whyBtn); });
    p.appendChild(close);

    p.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); closeWhy(p, whyBtn); } });
    return p;
  }

  function closeWhy(panel, btn) {
    if (panel && panel.parentNode) panel.parentNode.removeChild(panel);
    if (btn) { btn.setAttribute('aria-expanded', 'false'); btn.focus(); }
  }

  function buildInlineForm(kind, step, card, trigger) {
    var form = el('form', 'inline-form');
    var id = 'f-' + kind + '-' + step.id + '-' + Date.now();
    var label = el('label', null, kind === 'edit' ? t().editLabel : t().rejectLabel);
    label.setAttribute('for', id);
    var input = el('input');
    input.id = id; input.type = 'text'; input.maxLength = 500; input.setAttribute('dir', 'auto');
    if (kind === 'edit') input.required = true;
    var row = el('div', 'row');
    var go = el('button', 'primary', kind === 'edit' ? t().apply : t().rejectBtn);
    go.type = 'submit';
    var cancel = el('button', null, t().cancel);
    cancel.type = 'button';
    row.appendChild(go); row.appendChild(cancel);
    form.appendChild(label); form.appendChild(input); form.appendChild(row);

    function dismiss() { if (form.parentNode) form.parentNode.removeChild(form); trigger.focus(); }
    cancel.addEventListener('click', dismiss);
    form.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); dismiss(); } });
    form.addEventListener('submit', function (e) {
      e.preventDefault();
      var note = input.value.trim();
      if (kind === 'edit' && !note) { input.focus(); return; }
      if (form.parentNode) form.parentNode.removeChild(form);
      if (kind === 'edit') send(note, { type: 'edit', step_id: step.id, note: note });
      else send(t().rejectMsg + step.title + (note ? ' - ' + note : ''), { type: 'reject', step_id: step.id, note: note });
    });
    card.appendChild(form);
    input.focus();
    return form;
  }

  function buildCard(step) {
    var why = whyMap[step.id];
    var card = el('article', 'step-card');
    card.setAttribute('data-step-id', step.id);
    card.setAttribute('aria-label', step.title);
    card.setAttribute('dir', 'auto');

    card.appendChild(el('h5', null, step.title));
    var badges = el('div', 'step-badges');
    var sb = statusBadge(step.status); sb.setAttribute('data-role', 'status');
    badges.appendChild(sb);
    if (why) badges.appendChild(labelBadge(why));
    card.appendChild(badges);
    card.appendChild(el('p', null, step.next_action));

    var actions = el('div', 'step-actions');
    function mk(text, cls) {
      var b = el('button', cls || null, text);
      b.type = 'button';
      b.setAttribute('aria-label', text + ': ' + step.title);
      return b;
    }
    var whyBtn = mk(t().why, 'primary');
    whyBtn.setAttribute('aria-expanded', 'false');
    var acc = mk(t().accept), ed = mk(t().edit), rej = mk(t().reject);
    actions.appendChild(whyBtn); actions.appendChild(acc); actions.appendChild(ed); actions.appendChild(rej);
    card.appendChild(actions);

    whyBtn.addEventListener('click', function () {
      var open = card.querySelector('.why-panel');
      if (open) { closeWhy(open, whyBtn); return; }
      var panel = buildWhyPanel(step, whyMap[step.id], whyBtn);
      card.appendChild(panel);
      whyBtn.setAttribute('aria-expanded', 'true');
      panel.focus();
    });
    acc.addEventListener('click', function () {
      send(t().acceptMsg + step.title, { type: 'accept', step_id: step.id });
    });
    ed.addEventListener('click', function () {
      var f = card.querySelector('.inline-form'); if (f) f.remove();
      buildInlineForm('edit', step, card, ed);
    });
    rej.addEventListener('click', function () {
      var f = card.querySelector('.inline-form'); if (f) f.remove();
      buildInlineForm('reject', step, card, rej);
    });
    return card;
  }

  function supersedeOld() {
    messagesEl.querySelectorAll('.step-list:not(.superseded)').forEach(function (l) {
      l.classList.add('superseded');
      l.querySelectorAll('button').forEach(function (b) { b.disabled = true; });
    });
  }

  function buildStepList() {
    var list = el('section', 'step-list');
    list.setAttribute('aria-label', t().stepsTitle);
    list.appendChild(el('h4', null, t().stepsTitle));
    steps.forEach(function (s) { list.appendChild(buildCard(s)); });
    return list;
  }

  function updateStatusesInPlace() {
    var live = messagesEl.querySelector('.step-list:not(.superseded)');
    if (!live) return;
    steps.forEach(function (s) {
      var card = live.querySelector('[data-step-id="' + s.id.replace(/"/g, '') + '"]');
      if (!card) return;
      var b = card.querySelector('[data-role="status"]');
      if (b) b.textContent = t().status[s.status] || s.status;
    });
  }

  function addQuickReplies(wrap, list) {
    messagesEl.querySelectorAll('.dynamic-replies').forEach(function (n) { n.remove(); });
    if (!list || !list.length) return;
    var box = el('div', 'quick-prompts dynamic-replies');
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', lang() === 'ar' ? 'ردود سريعة' : 'Quick replies');
    list.slice(0, 4).forEach(function (txt) {
      var b = el('button', null, String(txt));
      b.type = 'button';
      b.addEventListener('click', function () { send(String(txt), null); });
      box.appendChild(b);
    });
    wrap.appendChild(box);
  }

  function render(data, action) {
    window.addMessage(data.reply, 'bot');
    history.push({ role: 'bot', text: data.reply });
    if (data.reset_session) {                 // "delete my data": forget this conversation on the page
      history = []; steps = []; whyMap = {};
      supersedeOld();
    }
    if (data.switch_language && langEl && langEl.value !== data.switch_language) {   // "switch to English"
      langEl.value = data.switch_language;
      langEl.dispatchEvent(new Event('change'));
    }
    var ref = lastBotWrap();
    if (!ref) return;
    var wrap = ref.wrap;

    var note = (t().modes[data.mode] || '');
    if (note) { var n = el('p', 'mode-note', note); n.setAttribute('dir', 'auto'); wrap.appendChild(n); }

    var incoming = Array.isArray(data.steps) ? data.steps : [];
    if (incoming.length) {
      steps = incoming.slice(0, 8).map(function (s) {
        return { id: s.id, title: s.title, next_action: s.next_action, status: s.status || 'suggested' };
      });
      if (data.why && typeof data.why === 'object') {
        Object.keys(data.why).forEach(function (k) { whyMap[k] = data.why[k]; });
      }
      if (action && action.type === 'accept') {
        updateStatusesInPlace();
      } else {
        supersedeOld();
        wrap.appendChild(buildStepList());
      }
    }
    addQuickReplies(wrap, data.quick_replies);
    ref.row.scrollIntoView({ behavior: 'auto', block: 'start' });   // start reading a new answer from its first line
  }

  /* ---------- network ---------- */
  async function send(text, action) {
    text = String(text || '').trim();
    if (!text || busy) return;
    setBusy(true);
    var body = {
      message: text.slice(0, 2000),
      language: lang(),
      profile: {},
      history: history.slice(-10).map(function (h) { return { role: h.role, text: String(h.text).slice(0, 2000) }; }),
      steps: steps.slice(0, 8)
    };
    if (action) body.action = action;

    window.addMessage(text, 'user');
    if (inputEl) inputEl.value = '';
    history.push({ role: 'user', text: text });

    var ctrl = new AbortController();
    var timer = setTimeout(function () { ctrl.abort(); }, TIMEOUT_MS);
    try {
      var res = await fetch(API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
        signal: ctrl.signal
      });
      var data = null;
      try { data = await res.json(); } catch (e) { data = null; }
      if (!res.ok) {
        var detail = data && typeof data.detail === 'string' ? data.detail : null;
        showError(res.status === 422 ? t().errInvalid : (detail || t().errServer));
      } else if (!data || typeof data.reply !== 'string') {
        showError(t().errServer);
      } else {
        render(data, action);
      }
    } catch (err) {
      showError(err && err.name === 'AbortError' ? t().errTimeout : t().errNetwork);
    } finally {
      clearTimeout(timer);
      setBusy(false);
      if (inputEl) inputEl.focus();
    }
  }

  /* ---------- wire into the existing page ---------- */
  window.sendMessage = function (text) { return send(text, null); };
  window.getRoadmapSteps = function () {            // read-only copy for the side menu (Learning Path, My Progress)
    return steps.map(function (x) { return { id: x.id, title: x.title, next_action: x.next_action, status: x.status }; });
  };   // replaces the demo reply

  var originalSelectLevel = window.selectLevel;
  if (typeof originalSelectLevel === 'function') {
    window.selectLevel = function (level) {
      originalSelectLevel(level);
      history = []; steps = []; whyMap = {};          // a new level starts a new conversation
    };
  }

  if (inputEl) {
    inputEl.maxLength = 2000;
    inputEl.addEventListener('keydown', function (e) {       // Enter sends, Shift+Enter adds a new line
      if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) {
        e.preventDefault();
        if (formEl && formEl.requestSubmit) formEl.requestSubmit();
      }
    });
  }

  showDisclosure();
  if (langEl) langEl.addEventListener('change', showDisclosure);
})();
