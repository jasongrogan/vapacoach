// VAPACOACH — public site JS
(function () {
  // Year
  const yearEl = document.getElementById('year');
  if (yearEl) yearEl.textContent = new Date().getFullYear();

  // Nav scroll
  const nav = document.getElementById('navbar');
  if (nav) {
    const onScroll = () => nav.classList.toggle('scrolled', window.scrollY > 12);
    window.addEventListener('scroll', onScroll, { passive: true });
    onScroll();
  }

  // Burger menu
  const burger = document.getElementById('navBurger');
  const menu   = document.getElementById('mobileMenu');
  if (burger && menu) {
    burger.addEventListener('click', () => {
      burger.classList.toggle('open');
      menu.classList.toggle('open');
    });
    menu.querySelectorAll('.mob-link').forEach(a => {
      a.addEventListener('click', () => {
        burger.classList.remove('open');
        menu.classList.remove('open');
      });
    });
  }

  // Reveal on scroll
  const io = new IntersectionObserver((entries) => {
    entries.forEach(e => { if (e.isIntersecting) { e.target.classList.add('visible'); io.unobserve(e.target); } });
  }, { threshold: 0.12 });
  document.querySelectorAll('.reveal').forEach(el => io.observe(el));

  // Load public resources from API
  const pubList = document.getElementById('publicResourceList');
  if (pubList) {
    fetch('/api/files/public/')
      .then(r => r.ok ? r.json() : { files: [] })
      .then(data => renderResources(pubList, data.files || []))
      .catch(() => renderResources(pubList, []));
  }

  function renderResources(el, files) {
    if (!files.length) {
      el.innerHTML = '<div class="resource-empty">No public resources have been published yet. Coaches — sign in for the full library.</div>';
      return;
    }
    el.innerHTML = files.map(f => `
      <a class="resource-item" href="${f.url}" target="_blank" rel="noopener">
        <div class="res-icon">📄</div>
        <div class="res-meta">
          <h5>${escapeHtml(f.title)}</h5>
          <span class="res-cat">${escapeHtml(f.category || 'Resource')}</span>
        </div>
      </a>
    `).join('');
  }

  function escapeHtml(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
})();
