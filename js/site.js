/* Sterling Blue Construction: menu and request form. No dependencies. */
(function () {
  'use strict';

  /* ---- Menu ---- */
  var menu = document.getElementById('mobileMenu');
  var toggle = document.getElementById('menuToggle');
  function setMenu(open) {
    if (!menu || !toggle) return;
    menu.classList.toggle('active', open);
    toggle.setAttribute('aria-expanded', String(open));
    document.body.classList.toggle('menu-open', open);
    (open ? menu.querySelector('button') : toggle).focus();
  }
  if (menu && toggle) {
    toggle.addEventListener('click', function () { setMenu(true); });
    menu.querySelector('[data-menu-close]').addEventListener('click', function () { setMenu(false); });
    document.addEventListener('keydown', function (e) {
      if (e.key === 'Escape' && menu.classList.contains('active')) setMenu(false);
    });
  }

  /* ---- Request form ----
     Pages carry a call panel. When /request-form.json says enabled, the form takes its place.
     "Received" is shown only when the CRM answers with a website_lead_id. */
  var PHONE = '(919) 704-7447';
  var TEL = 'tel:+19197047447';
  var spots = document.querySelectorAll('[data-request-form]');
  if (!spots.length) return;

  fetch('/request-form.json', { cache: 'no-store' })
    .then(function (r) { return r.ok ? r.json() : {}; })
    .then(function (cfg) { if (cfg.enabled === true) spots.forEach(build); })
    .catch(function () { /* call panel stays */ });

  function field(id, label, control, extra) {
    return '<div class="rf-field ' + (extra || '') + '"><label for="' + id + '">' + label + '</label>' + control + '</div>';
  }

  function build(spot, i) {
    var id = 'rf' + i + '-';
    var home = spot.dataset.audience === 'home';
    var form = document.createElement('form');
    form.className = 'rf';
    form.noValidate = true;
    form.innerHTML =
      '<fieldset class="rf-who"><legend>This is for</legend>' +
      '<label><input type="radio" name="audience" value="business"' + (home ? '' : ' checked') + '> A business or managed property</label>' +
      '<label><input type="radio" name="audience" value="home"' + (home ? ' checked' : '') + '> My home</label></fieldset>' +
      field(id + 'name', 'Your name', '<input id="' + id + 'name" name="name" autocomplete="name" maxlength="120" required>') +
      field(id + 'company', 'Company', '<input id="' + id + 'company" name="company" autocomplete="organization" maxlength="120">', 'rf-biz') +
      field(id + 'phone', 'Phone', '<input id="' + id + 'phone" name="phone" type="tel" autocomplete="tel" maxlength="40" required>') +
      field(id + 'email', 'Email <span>(optional)</span>', '<input id="' + id + 'email" name="email" type="email" autocomplete="email" maxlength="200">') +
      field(id + 'address', 'Property address or town', '<input id="' + id + 'address" name="address" autocomplete="street-address" maxlength="300" required>', 'rf-wide') +
      field(id + 'need', 'What needs fixing?', '<textarea id="' + id + 'need" name="need" rows="4" maxlength="2500" required></textarea>', 'rf-wide') +
      field(id + 'soon', 'How soon?', '<select id="' + id + 'soon" name="soon"><option>Within a week or two</option><option>Urgent: unsafe or can\'t lock up</option><option>This month</option><option>Planning ahead</option></select>', 'rf-wide') +
      '<div hidden aria-hidden="true"><label>Leave this empty<input name="hp" tabindex="-1" autocomplete="off"></label></div>' +
      '<div class="rf-wide"><button type="submit" class="btn btn-primary">Send request</button></div>' +
      '<div class="rf-msg rf-wide" role="alert" tabindex="-1" hidden></div>';
    spot.replaceChildren(form);

    function sync() {
      var biz = form.elements.audience.value === 'business';
      form.querySelector('.rf-biz').hidden = !biz;
    }
    form.addEventListener('change', sync);
    sync();
    form.addEventListener('submit', function (e) { e.preventDefault(); send(spot, form); });
  }

  function say(form, html) {
    var box = form.querySelector('.rf-msg');
    box.innerHTML = html;
    box.hidden = false;
    box.focus();
  }

  function failed(form) {
    say(form, '<strong>We could not confirm that your request went through.</strong> Please call <a href="' + TEL + '">' + PHONE + '</a>. What you typed is still here.');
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

  function send(spot, form) {
    var f = form.elements;
    var v = function (n) { return f[n].value.trim(); };
    var bad = null;
    ['name', 'phone', 'email', 'address', 'need'].forEach(function (n) {
      var ok = f[n].checkValidity() && (!f[n].required || v(n));
      if (n === 'phone' && v(n).replace(/\D/g, '').length < 10) ok = false;
      f[n].setAttribute('aria-invalid', String(!ok));
      if (!ok && !bad) bad = f[n];
    });
    if (bad) {
      say(form, bad.name === 'phone' ? 'Please enter a phone number with area code.'
        : bad.name === 'email' ? 'Please check the email address, or leave it empty.'
        : 'Please fill in the marked boxes.');
      bad.focus();
      return;
    }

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
        request: { caller_type: f.audience.value, company: company, address: v('address'), what_needed: v('need'), urgency: v('soon') }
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
        done.className = 'rf-done';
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
