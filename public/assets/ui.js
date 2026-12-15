/* Public mobile navigation uses the existing navigation actions. */
(() => {
 const toggle = document.querySelector('.public-menu-toggle');
 const nav = document.querySelector('#publicNavigation');
 if (!toggle || !nav) return;
 function setOpen(open) {
  nav.classList.toggle('mobile-open', open);
  toggle.setAttribute('aria-expanded', String(open));
  toggle.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
 }
 toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
 nav.addEventListener('click', event => { if (event.target.closest('button')) setOpen(false); });
 document.addEventListener('keydown', event => { if (event.key === 'Escape') setOpen(false); });
 window.addEventListener('resize', () => { if (window.innerWidth > 900) setOpen(false); });
})();
