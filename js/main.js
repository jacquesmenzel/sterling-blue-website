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
