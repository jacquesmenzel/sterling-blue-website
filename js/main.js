/* Sterling Blue Construction — Main JS */

// Header scroll
const header = document.getElementById('header');
window.addEventListener('scroll', () => {
  header?.classList.toggle('scrolled', window.scrollY > 60);
});

// Scroll animations
const observer = new IntersectionObserver((entries) => {
  entries.forEach(e => { if (e.isIntersecting) e.target.classList.add('visible'); });
}, { threshold: 0.1 });
document.querySelectorAll('.animate').forEach(el => observer.observe(el));

// FAQ accordion
document.querySelectorAll('.faq-question').forEach(q => {
  q.addEventListener('click', () => {
    const item = q.parentElement;
    const wasActive = item.classList.contains('active');
    document.querySelectorAll('.faq-item').forEach(i => i.classList.remove('active'));
    if (!wasActive) item.classList.add('active');
  });
});

// Review carousel
let reviewIndex = 0;
function getCardsVisible() {
  if (window.innerWidth >= 1024) return 3;
  if (window.innerWidth >= 768) return 2;
  return 1;
}
function moveReviews(dir) {
  const track = document.querySelector('.reviews-track');
  if (!track) return;
  const total = track.children.length;
  const visible = getCardsVisible();
  const maxIndex = Math.max(0, total - visible);
  reviewIndex = Math.max(0, Math.min(maxIndex, reviewIndex + dir));
  const pct = (100 / total) * reviewIndex;
  track.style.transform = `translateX(-${pct}%)`;
}

// Stat counter animation
function animateCounters() {
  document.querySelectorAll('[data-target]').forEach(el => {
    const target = +el.dataset.target;
    const suffix = el.dataset.suffix || '';
    let current = 0;
    const step = target / 40;
    const timer = setInterval(() => {
      current += step;
      if (current >= target) { current = target; clearInterval(timer); }
      el.textContent = Math.floor(current) + suffix;
    }, 30);
  });
}
const statObserver = new IntersectionObserver((entries) => {
  entries.forEach(e => { if (e.isIntersecting) { animateCounters(); statObserver.disconnect(); } });
}, { threshold: 0.3 });
const heroStats = document.querySelector('.hero-stats');
if (heroStats) statObserver.observe(heroStats);

// Mobile menu
function openMobile() { document.getElementById('mobileMenu')?.classList.add('active'); }
function closeMobile() { document.getElementById('mobileMenu')?.classList.remove('active'); }

// Contact form
const form = document.getElementById('contactForm');
if (form) {
  form.addEventListener('submit', (e) => {
    e.preventDefault();
    const btn = form.querySelector('button[type="submit"]');
    btn.textContent = 'Sending...';
    btn.disabled = true;
    setTimeout(() => {
      form.innerHTML = '<div style="text-align:center;padding:40px 0"><i class="fas fa-check-circle" style="font-size:3rem;color:var(--accent);margin-bottom:16px;display:block"></i><h3>Thank You!</h3><p style="color:var(--text-light);margin-top:8px">We\'ll get back to you within 24 hours.</p></div>';
    }, 1500);
  });
}

// Website chat widget (Sterling Blue)
(function initSterlingChatWidget() {
  // Off since 12/22/2026: chats had no Sterling Blue inbox behind them and promised visits nobody saw.
  return;
  if (document.getElementById('sb-chat-container')) return;

  const apiUrl = '/api/v1/website-chat/message';

  const CONFIG = {
    apiUrl,
    website: 'sterlingblue',
    agentName: 'Sarah',
    avatarUrl: 'https://i.pravatar.cc/120?img=47',
    brandColor: '#4A7C9B',
    brandColorLight: '#6A9DBB',
    intro: "Hi! I'm Sarah with Sterling Blue. I'm live right now and ready to help with decks, crawl spaces, and free estimates.",
    proactiveDelayMs: 7000,
  };

  let sessionId = localStorage.getItem('chat_session_' + CONFIG.website) || null;
  let isOpen = false;
  let unread = 0;
  let proactiveShown = false;

  const style = document.createElement('style');
  style.textContent = `
    #sb-chat-container * { box-sizing: border-box; }
    #sb-chat-live-pill {
      position: fixed; right: 22px; bottom: 164px; z-index: 1200;
      background: rgba(30,33,40,.96); color: #E8E9ED; border: 1px solid #2E323A;
      border-radius: 999px; padding: 8px 12px; font-size: 12px; font-weight: 600;
      display: flex; align-items: center; gap: 8px; box-shadow: 0 12px 26px rgba(0,0,0,.28);
      animation: sbLivePulse 1.8s infinite;
      transition: opacity .2s ease, transform .2s ease;
    }
    #sb-chat-live-pill .dot {
      width: 8px; height: 8px; border-radius: 50%; background: #22c55e;
      box-shadow: 0 0 0 6px rgba(34,197,94,.18);
    }
    #sb-chat-live-pill.hide { opacity: 0; transform: translateY(4px); pointer-events: none; }
    #sb-chat-bubble {
      position: fixed; right: 20px; bottom: 90px; width: 68px; height: 68px; border-radius: 50%;
      background: #0f1319; color: #fff; border: 2px solid rgba(74,124,155,.6); cursor: pointer; z-index: 1200;
      display: flex; align-items: center; justify-content: center; box-shadow: 0 12px 28px rgba(0,0,0,.28);
      transition: transform .2s ease, box-shadow .2s ease;
      overflow: hidden;
    }
    #sb-chat-bubble:hover { transform: translateY(-2px) scale(1.03); box-shadow: 0 16px 32px rgba(0,0,0,.34); }
    #sb-chat-bubble img { width: 100%; height: 100%; object-fit: cover; }
    #sb-chat-online-dot {
      position: absolute; right: 2px; bottom: 4px; width: 15px; height: 15px;
      background: #22c55e; border: 2px solid #fff; border-radius: 50%;
      box-shadow: 0 0 0 6px rgba(34,197,94,.18);
    }
    #sb-chat-badge {
      position: absolute; top: -4px; right: -4px; width: 22px; height: 22px; border-radius: 50%;
      background: #ef4444; border: 2px solid #fff; color: #fff; font-size: 12px; font-weight: 700;
      display: none; align-items: center; justify-content: center;
    }

    #sb-chat-window {
      position: fixed; right: 20px; bottom: 162px; width: min(380px, calc(100vw - 20px)); max-height: 520px;
      background: #1E2128; border: 1px solid #2E323A; border-radius: 14px; overflow: hidden; z-index: 1200;
      box-shadow: 0 24px 50px rgba(0,0,0,.42); display: flex; flex-direction: column;
      opacity: 0; transform: translateY(12px) scale(.98); pointer-events: none; transition: all .2s ease;
    }
    #sb-chat-window.open { opacity: 1; transform: translateY(0) scale(1); pointer-events: auto; }
    #sb-chat-header {
      background: linear-gradient(135deg, ${CONFIG.brandColor}, ${CONFIG.brandColorLight});
      color: #fff; padding: 12px 14px; display: flex; align-items: center; gap: 10px;
    }
    #sb-chat-avatar {
      width: 40px; height: 40px; border-radius: 50%; overflow: hidden; position: relative; flex-shrink: 0;
      border: 2px solid rgba(255,255,255,.55);
    }
    #sb-chat-avatar img { width: 100%; height: 100%; object-fit: cover; }
    #sb-chat-avatar::after {
      content: ''; position: absolute; right: -1px; bottom: -1px; width: 11px; height: 11px;
      background: #22c55e; border: 2px solid #fff; border-radius: 50%;
    }
    #sb-chat-meta strong { display: block; font-size: 14px; line-height: 1.2; }
    #sb-chat-meta span { font-size: 12px; opacity: .95; color: rgba(255,255,255,.94); }
    #sb-chat-close {
      margin-left: auto; background: transparent; border: 0; color: #fff; cursor: pointer; font-size: 24px; line-height: 1;
    }
    #sb-chat-messages {
      background: #1A1D23; padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
      min-height: 280px; max-height: 340px;
    }
    .sb-msg { max-width: 90%; display: flex; gap: 8px; align-items: flex-end; }
    .sb-msg.user { align-self: flex-end; }
    .sb-msg.assistant { align-self: flex-start; }
    .sb-msg-avatar {
      width: 26px; height: 26px; border-radius: 50%; object-fit: cover; border: 1px solid #2E323A;
    }
    .sb-msg-bubble {
      white-space: pre-wrap; word-break: break-word; border-radius: 14px; padding: 10px 12px; font-size: 14px; line-height: 1.45;
    }
    .sb-msg.user .sb-msg-bubble { background: ${CONFIG.brandColor}; color: #fff; border-bottom-right-radius: 4px; }
    .sb-msg.assistant .sb-msg-bubble { background: #242830; color: #E8E9ED; border: 1px solid #2E323A; border-bottom-left-radius: 4px; }
    #sb-chat-input-wrap { display: flex; gap: 8px; padding: 10px; background: #1E2128; border-top: 1px solid #2E323A; }
    #sb-chat-input {
      flex: 1; border-radius: 999px; border: 1px solid #2E323A; background: #1A1D23; color: #E8E9ED;
      padding: 10px 14px; outline: none; font-size: 14px;
    }
    #sb-chat-input:focus { border-color: ${CONFIG.brandColor}; }
    #sb-chat-send {
      width: 40px; height: 40px; border-radius: 50%; border: 0; background: ${CONFIG.brandColor}; color: #fff; cursor: pointer;
      display: flex; align-items: center; justify-content: center;
    }
    #sb-chat-send svg { width: 16px; height: 16px; fill: currentColor; }
    #sb-chat-proactive {
      position: fixed; right: 20px; bottom: 164px; max-width: min(320px, calc(100vw - 80px));
      background: #242830; color: #E8E9ED; border: 1px solid #2E323A; border-radius: 12px; z-index: 1199;
      padding: 12px 36px 12px 12px; box-shadow: 0 18px 36px rgba(0,0,0,.35); opacity: 0; transform: translateY(10px) scale(.98);
      pointer-events: none; transition: all .2s ease;
      display: flex; gap: 10px; align-items: flex-start;
    }
    #sb-chat-proactive.show { opacity: 1; transform: translateY(0) scale(1); pointer-events: auto; cursor: pointer; }
    #sb-chat-proactive-avatar {
      width: 36px; height: 36px; border-radius: 50%; overflow: hidden; flex-shrink: 0; border: 2px solid rgba(74,124,155,.55);
    }
    #sb-chat-proactive-avatar img { width: 100%; height: 100%; object-fit: cover; }
    #sb-chat-proactive-title { font-size: 13px; font-weight: 700; margin-bottom: 2px; }
    #sb-chat-proactive-text { font-size: 13px; line-height: 1.4; color: #D5D8E0; }
    #sb-chat-proactive button {
      position: absolute; top: 6px; right: 8px; border: 0; background: transparent; color: #B0B3BC; cursor: pointer; font-size: 16px;
    }
    @keyframes sbLivePulse {
      0% { transform: translateY(0); }
      50% { transform: translateY(-1px); }
      100% { transform: translateY(0); }
    }
    @media (max-width: 768px) {
      #sb-chat-live-pill { right: 14px; bottom: 172px; }
      #sb-chat-bubble { right: 14px; bottom: 96px; width: 56px; height: 56px; }
      #sb-chat-window { right: 10px; bottom: 162px; width: calc(100vw - 20px); }
      #sb-chat-proactive { right: 10px; bottom: 164px; max-width: calc(100vw - 70px); }
    }
  `;
  document.head.appendChild(style);

  const container = document.createElement('div');
  container.id = 'sb-chat-container';
  container.innerHTML = `
    <div id="sb-chat-live-pill"><span class="dot"></span>${CONFIG.agentName} is live now</div>
    <button id="sb-chat-bubble" aria-label="Open chat">
      <img src="${CONFIG.avatarUrl}" alt="${CONFIG.agentName}" />
      <span id="sb-chat-online-dot"></span>
      <span id="sb-chat-badge">1</span>
    </button>
    <div id="sb-chat-proactive">
      <button id="sb-chat-proactive-close" aria-label="Close">x</button>
      <div id="sb-chat-proactive-avatar"><img src="${CONFIG.avatarUrl}" alt="${CONFIG.agentName}" /></div>
      <div>
        <div id="sb-chat-proactive-title">${CONFIG.agentName} is online now</div>
        <div id="sb-chat-proactive-text">I can help with pricing, timelines, and free estimates. Want a quick quote for your project?</div>
      </div>
    </div>
    <div id="sb-chat-window" role="dialog" aria-label="Website chat">
      <div id="sb-chat-header">
        <div id="sb-chat-avatar"><img src="${CONFIG.avatarUrl}" alt="${CONFIG.agentName}" /></div>
        <div id="sb-chat-meta"><strong>${CONFIG.agentName}</strong><span>Live now - replies in seconds</span></div>
        <button id="sb-chat-close" aria-label="Close chat">&times;</button>
      </div>
      <div id="sb-chat-messages"></div>
      <div id="sb-chat-input-wrap">
        <input id="sb-chat-input" type="text" placeholder="Ask about your project..." autocomplete="off" />
        <button id="sb-chat-send" aria-label="Send">
          <svg viewBox="0 0 24 24"><path d="M2 21 23 12 2 3v7l15 2-15 2z"/></svg>
        </button>
      </div>
    </div>
  `;
  document.body.appendChild(container);

  const bubble = document.getElementById('sb-chat-bubble');
  const badge = document.getElementById('sb-chat-badge');
  const livePill = document.getElementById('sb-chat-live-pill');
  const proactive = document.getElementById('sb-chat-proactive');
  const proactiveClose = document.getElementById('sb-chat-proactive-close');
  const win = document.getElementById('sb-chat-window');
  const close = document.getElementById('sb-chat-close');
  const messages = document.getElementById('sb-chat-messages');
  const inputEl = document.getElementById('sb-chat-input');
  const send = document.getElementById('sb-chat-send');

  function esc(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  function addMessage(role, text) {
    const node = document.createElement('div');
    node.className = `sb-msg ${role}`;
    if (role === 'assistant') {
      node.innerHTML = `<img class="sb-msg-avatar" src="${CONFIG.avatarUrl}" alt="${CONFIG.agentName}" /><div class="sb-msg-bubble">${esc(text)}</div>`;
    } else {
      node.innerHTML = `<div class="sb-msg-bubble">${esc(text)}</div>`;
    }
    messages.appendChild(node);
    messages.scrollTop = messages.scrollHeight;
  }

  function setUnread(count) {
    unread = Math.max(0, count);
    if (!badge) return;
    if (unread > 0) {
      badge.textContent = String(unread > 9 ? '9+' : unread);
      badge.style.display = 'flex';
    } else {
      badge.style.display = 'none';
    }
  }

  function openChat() {
    isOpen = true;
    if (win) win.classList.add('open');
    if (livePill) livePill.classList.add('hide');
    if (proactive) proactive.classList.remove('show');
    setUnread(0);
    if (messages && messages.children.length === 0) addMessage('assistant', CONFIG.intro);
    setTimeout(() => inputEl && inputEl.focus(), 120);
  }

  function closeChat() {
    isOpen = false;
    if (win) win.classList.remove('open');
    if (livePill) livePill.classList.remove('hide');
  }

  async function sendMessage() {
    if (!inputEl || !send || !messages) return;
    const text = inputEl.value.trim();
    if (!text) return;
    inputEl.value = '';
    addMessage('user', text);

    const typing = document.createElement('div');
    typing.className = 'sb-msg assistant';
    typing.id = 'sb-chat-typing';
    typing.innerHTML = `<img class="sb-msg-avatar" src="${CONFIG.avatarUrl}" alt="${CONFIG.agentName}" /><div class="sb-msg-bubble">Typing...</div>`;
    messages.appendChild(typing);
    messages.scrollTop = messages.scrollHeight;

    try {
      const res = await fetch(CONFIG.apiUrl, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: text, session_id: sessionId, website: CONFIG.website }),
      });
      const data = await res.json();
      sessionId = data.session_id || sessionId;
      if (sessionId) localStorage.setItem('chat_session_' + CONFIG.website, sessionId);
      const typingNode = document.getElementById('sb-chat-typing');
      if (typingNode) typingNode.remove();
      addMessage('assistant', data.response || "I'm here - can you share a few more details?");
      if (!isOpen) setUnread(unread + 1);
    } catch (_err) {
      const typingNode = document.getElementById('sb-chat-typing');
      if (typingNode) typingNode.remove();
      addMessage('assistant', "Sorry, I can't connect right now. You can call us at (919) 704-7447 and we'll help right away.");
    }
  }

  bubble && bubble.addEventListener('click', () => (isOpen ? closeChat() : openChat()));
  close && close.addEventListener('click', closeChat);
  send && send.addEventListener('click', sendMessage);
  inputEl && inputEl.addEventListener('keydown', (e) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      sendMessage();
    }
  });
  proactive && proactive.addEventListener('click', openChat);
  proactiveClose && proactiveClose.addEventListener('click', (e) => {
    e.stopPropagation();
    proactive.classList.remove('show');
  });

  window.setTimeout(() => {
    if (isOpen || proactiveShown || !proactive) return;
    proactiveShown = true;
    proactive.classList.add('show');
    setUnread(1);
  }, CONFIG.proactiveDelayMs);
})();
