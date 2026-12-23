/* Sterling Blue Construction: menus and request form. No dependencies. */
(function () {
  'use strict';

  /* ---- Menus ---- */
  var header = document.querySelector('.header');
  var buttons = [].slice.call(header.querySelectorAll('button[aria-controls]'));
  function set(button, open) {
    button.setAttribute('aria-expanded', String(open));
    document.getElementById(button.getAttribute('aria-controls')).hidden = !open;
    if (button.className === 'menu-btn') button.textContent = open ? 'Close' : 'Menu';
  }
  function isOpen(button) { return button.getAttribute('aria-expanded') === 'true'; }
  function closeAll(except) { buttons.forEach(function (b) { if (b !== except && isOpen(b)) set(b, false); }); }
  buttons.forEach(function (b) {
    b.addEventListener('click', function () { closeAll(b); set(b, !isOpen(b)); });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    buttons.filter(isOpen).forEach(function (b) {
      if (header.contains(document.activeElement)) b.focus();
      set(b, false);
    });
  });
  document.addEventListener('pointerdown', function (e) { if (!header.contains(e.target)) closeAll(); });
  /* The back button can bring a page back with its menu open. */
  window.addEventListener('pageshow', function (e) { if (e.persisted) closeAll(); });

  /* ---- Request form ----
     Pages carry a call panel. When /request-form.json says enabled, the form takes its place.
     "Received" is shown only when the CRM answers with a website_lead_id. */
  var PHONE = '(919) 704-7447';
  var TEL = 'tel:+19197047447';
  var spots = document.querySelectorAll('[data-request-form]');
  if (!spots.length) return;

  var gate = new AbortController();
  var gateTimer = setTimeout(function () { gate.abort(); }, 8000);
  fetch('/request-form.json', { cache: 'no-store', signal: gate.signal })
    .then(function (r) { return r.ok ? r.json() : {}; })
    .then(function (cfg) { if (cfg.enabled === true) spots.forEach(build); })
    .catch(function () { /* call panel stays */ })
    .finally(function () {
      clearTimeout(gateTimer);
      spots.forEach(function (s) { s.classList.add('settled'); });
    });

  function field(id, name, label, control, wide) {
    return '<div class="rf-f ' + (wide ? 'rf-w' : '') + '" data-f="' + name + '"><label for="' + id + name + '">' + label + '</label>' + control +
      '<p class="rf-err" id="' + id + name + '-err" hidden></p></div>';
  }
  function pick(name, value, checked) {
    return '<label class="rf-pick"><input type="radio" name="' + name + '" value="' + value + '"' + (checked ? ' checked' : '') + '>';
  }

  function build(spot, i) {
    var id = 'rf' + i + '-';
    var home = spot.dataset.audience === 'home';
    var form = document.createElement('form');
    form.className = 'rf';
    form.noValidate = true;
    form.innerHTML =
      '<fieldset class="rf-w"><legend>This is for</legend><div>' +
      pick('audience', 'business', !home) + 'A business or managed property</label>' +
      pick('audience', 'home', home) + 'My home</label></div></fieldset>' +
      field(id, 'name', 'Your name', '<input id="' + id + 'name" name="name" autocomplete="name" maxlength="120" required>') +
      field(id, 'company', 'Company', '<input id="' + id + 'company" name="company" autocomplete="organization" maxlength="120">') +
      field(id, 'phone', 'Phone', '<input id="' + id + 'phone" name="phone" type="tel" autocomplete="tel" maxlength="40" required>') +
      field(id, 'email', 'Email (optional)', '<input id="' + id + 'email" name="email" type="email" autocomplete="email" maxlength="200">') +
      field(id, 'address', 'Property address or town', '<input id="' + id + 'address" name="address" autocomplete="street-address" maxlength="300" required>', true) +
      field(id, 'need', 'What do you need done?', '<textarea id="' + id + 'need" name="need" rows="4" maxlength="2500" required></textarea>', true) +
      '<fieldset class="rf-w"><legend>How soon?</legend><div>' +
      ['Within a week or two', 'Urgent: unsafe or can\'t lock up', 'This month', 'Planning ahead'].map(function (t, n) {
        return pick('soon', t, n === 0) + t + '</label>';
      }).join('') + '</div></fieldset>' +
      '<p class="rf-call rf-w" role="status" hidden></p>' +
      '<div hidden aria-hidden="true"><label>Leave this empty<input name="hp" tabindex="-1" autocomplete="off"></label></div>' +
      '<div class="rf-w"><button type="submit" class="btn">Send request</button><p class="rf-note">What we do with this: <a href="/privacy">privacy</a></p></div>' +
      '<div class="rf-msg rf-w" role="alert" tabindex="-1" hidden></div>';
    spot.replaceChildren(form);

    function sync() {
      var biz = form.elements.audience.value === 'business';
      form.querySelector('[data-f=company]').hidden = !biz;
      form.querySelector('[data-f=name]').classList.toggle('rf-w', !biz);
      form.classList.toggle('is-home', !biz);
      var urgent = form.elements.soon.value.indexOf('Urgent') === 0;
      var call = form.querySelector('.rf-call');
      if (urgent === call.hidden) {
        call.hidden = !urgent;
        call.innerHTML = urgent ? '<a href="' + TEL + '">Please call.</a> Outside Monday to Friday, 8 to 6, leave a message, and have someone stay with the building.' : '';
      }
    }
    form.addEventListener('change', sync);
    form.addEventListener('input', function (e) { if (e.target.getAttribute('aria-invalid') === 'true') mark(form, e.target.name, ''); });
    sync();
    form.addEventListener('submit', function (e) { e.preventDefault(); send(spot, form); });
  }

  function mark(form, name, text) {
    var input = form.elements[name];
    var err = document.getElementById(input.id + '-err');
    err.textContent = text;
    err.hidden = !text;
    input.setAttribute('aria-invalid', String(!!text));
    if (text) input.setAttribute('aria-describedby', err.id); else input.removeAttribute('aria-describedby');
  }

  function failed(form) {
    var box = form.querySelector('.rf-msg');
    box.innerHTML = '<strong>We could not confirm that your request went through.</strong> Please call <a href="' + TEL + '">' + PHONE + '</a>. What you typed is still here.';
    box.hidden = false;
    box.focus();
  }

  function sessionKey() {
    var key;
    try { key = sessionStorage.getItem('sb_session'); } catch (_e) { /* storage blocked */ }
    if (!key) {
      key = 'sb-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 12);
      try { sessionStorage.setItem('sb_session', key); } catch (_e) { /* storage blocked */ }
    }
    return key;
  }

  var WRONG = {
    name: 'Please enter your name.',
    phone: 'Please enter a phone number with ten digits, area code first.',
    email: 'This email address looks incomplete. Fix it or leave it empty.',
    address: 'Please enter the address, or just the town.',
    need: 'Please tell us what you need done.'
  };

  function send(spot, form) {
    var f = form.elements;
    var v = function (n) { return f[n].value.trim(); };
    var bad = null;
    ['name', 'phone', 'email', 'address', 'need'].forEach(function (n) {
      var ok = f[n].checkValidity() && (!f[n].required || v(n));
      if (n === 'phone' && v(n).replace(/\D/g, '').length < 10) ok = false;
      mark(form, n, ok ? '' : WRONG[n]);
      if (!ok && !bad) bad = f[n];
    });
    if (bad) { bad.focus(); return; }

    var biz = f.audience.value === 'business';
    var company = biz ? v('company') : '';
    var q = new URLSearchParams(location.search);
    var context = {
      website: 'sterlingblue',
      session_key: sessionKey(),
      page_url: location.href.slice(0, 1000),
      page_path: location.pathname.slice(0, 500),
      page_title: document.title.slice(0, 255),
      page_type: spot.dataset.pageType || 'service',
      referrer_url: document.referrer.slice(0, 1000) || null,
      user_agent: navigator.userAgent.slice(0, 500)
    };
    ['utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content', 'gclid', 'gbraid', 'wbraid', 'fbclid'].forEach(function (k) {
      if (q.get(k)) context[k] = q.get(k).slice(0, 120);
    });
    var body = {
      context: context,
      lead_channel: 'form',
      full_name: v('name'),
      phone: v('phone'),
      email: v('email') || null,
      service_requested: spot.dataset.service || 'General request',
      address: v('address'),
      details: {
        hp: f.hp.value, cta_type: 'request_form',
        request: { caller_type: f.audience.value, company: company, address: v('address'), what_needed: v('need'), urgency: f.soon.value }
      }
    };

    var btn = form.querySelector('button[type=submit]');
    btn.disabled = true;
    btn.textContent = 'Sending';
    form.querySelector('.rf-msg').hidden = true;
    var ctl = new AbortController();
    var timer = setTimeout(function () { ctl.abort(); }, 20000);

    fetch('/api/v1/public/website/lead', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
      signal: ctl.signal
    })
      .then(function (r) { return r.ok ? r.json() : null; })
      .then(function (d) {
        if (!d || d.ok !== true || !d.website_lead_id) { failed(form); return; }
        var done = document.createElement('div');
        done.className = 'rf-done dark';
        done.tabIndex = -1;
        done.setAttribute('role', 'status');
        done.innerHTML = '<h3>We have your request</h3><p>Someone will call the number you gave us. If a door won\'t lock or anyone could get hurt, don\'t wait for that call. Ring <a href="' + TEL + '">' + PHONE + '</a> now.</p>';
        spot.replaceChildren(done);
        done.focus();
      })
      .catch(function () { failed(form); })
      .finally(function () { clearTimeout(timer); btn.disabled = false; btn.textContent = 'Send request'; });
  }
})();
