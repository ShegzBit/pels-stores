document.addEventListener('DOMContentLoaded', function(){
  const sidebar = document.getElementById('sidebar');
  const hamburgerBtn = document.getElementById('hamburgerBtn');
  const overlay = document.getElementById('overlay');
  const drawer = document.getElementById('drawer');
  const cartToggle = document.getElementById('cartToggle');
  const drawerClose = document.getElementById('drawerClose');

  // Sidebar hamburger (Amarante 272px -> 64px)
  const collapsed = localStorage.getItem('sidebarCollapsed') === 'true';
  if(sidebar && collapsed && window.innerWidth>980){
    sidebar.classList.add('collapsed');
    if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','false');
  }
  function toggleSidebar(){
    if(window.innerWidth<=980){
      sidebar.classList.toggle('open');
      // on mobile sidebar becomes top bar, but keep open logic for drawer-like
      if(sidebar.classList.contains('open')){
        // mobile: sidebar is full width top, not drawer; just toggle overlay for drawer? keep
      }
      // overlay for mobile sidebar
      if(sidebar.classList.contains('open')){
        overlay.classList.add('open');
      } else {
        if(!drawer || !drawer.classList.contains('open')) overlay.classList.remove('open');
      }
    } else {
      const isCollapsed = sidebar.classList.contains('collapsed');
      if(isCollapsed){
        sidebar.classList.remove('collapsed');
        localStorage.setItem('sidebarCollapsed','false');
        if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','true');
      } else {
        sidebar.classList.add('collapsed');
        localStorage.setItem('sidebarCollapsed','true');
        if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','false');
      }
    }
  }
  if(hamburgerBtn) hamburgerBtn.addEventListener('click', toggleSidebar);
  const sidebarToggle = document.getElementById('sidebarToggle');
  if(sidebarToggle) sidebarToggle.addEventListener('click', toggleSidebar);

  // Drawer (Amarante cart)
  function openDrawer(){ if(drawer) drawer.classList.add('open'); if(overlay) overlay.classList.add('open'); }
  function closeDrawer(){
    if(drawer) drawer.classList.remove('open');
    // only remove overlay if sidebar not open (mobile)
    if(sidebar && sidebar.classList.contains('open') && window.innerWidth<=980){
      // keep overlay for sidebar
    } else {
      if(overlay) overlay.classList.remove('open');
    }
    // also close sidebar on mobile overlay click
    if(window.innerWidth<=980 && sidebar.classList.contains('open')){
      sidebar.classList.remove('open');
      if(!drawer.classList.contains('open')) overlay.classList.remove('open');
    }
  }
  if(cartToggle) cartToggle.addEventListener('click', openDrawer);
  if(drawerClose) drawerClose.addEventListener('click', closeDrawer);
  if(overlay) overlay.addEventListener('click', function(){
    // close both
    if(drawer && drawer.classList.contains('open')) closeDrawer();
    else if(sidebar && sidebar.classList.contains('open')) toggleSidebar();
    else overlay.classList.remove('open');
  });

  // quantity buttons (Pels)
  document.querySelectorAll('[data-qty-plus]').forEach(btn=>{
    btn.addEventListener('click', ()=>{
      const input = document.getElementById(btn.dataset.qtyPlus);
      if(input){ input.value = parseInt(input.value||1)+1; }
    });
  });
  document.querySelectorAll('[data-qty-minus]').forEach(btn=>{
    btn.addEventListener('click', ()=>{
      const input = document.getElementById(btn.dataset.qtyMinus);
      if(input){ let v=parseInt(input.value||1)-1; if(v<1) v=1; input.value=v; }
    });
  });

  // toast (both themes)
  window.showToast = function(message){
    const toast = document.getElementById('toast');
    if(!toast) return;
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(window._toastTimer);
    window._toastTimer = setTimeout(()=>toast.classList.remove('show'),2200);
  };

  // Newsletter demo
  const newsletterForm = document.getElementById('newsletterForm');
  const newsletterNote = document.getElementById('newsletterNote');
  if(newsletterForm){
    newsletterForm.addEventListener('submit', (e)=>{
      e.preventDefault();
      if(newsletterNote) newsletterNote.textContent = 'Added to the list. We send one letter a month.';
      newsletterForm.reset();
      showToast('Subscribed to Amarante letters');
    });
  }

  // Reveal on scroll
  const revealEls = document.querySelectorAll('[data-reveal]');
  if('IntersectionObserver' in window){
    const revealIO = new IntersectionObserver((entries)=>{
      entries.forEach(entry=>{
        if(entry.isIntersecting){ entry.target.classList.add('in-view'); revealIO.unobserve(entry.target); }
      });
   },{threshold:0.08});
    revealEls.forEach(el=>revealIO.observe(el));
  } else {
    revealEls.forEach(el=>el.classList.add('in-view'));
  }

  // Active category on scroll
  const links = Array.from(document.querySelectorAll('.cat-link'));
  const sections = Array.from(document.querySelectorAll('.cat-section'));
  if(links.length && sections.length && 'IntersectionObserver' in window){
    const io = new IntersectionObserver((entries)=>{
      entries.forEach(entry=>{
        if(entry.isIntersecting){
          links.forEach(l=>l.classList.remove('active'));
          const active = links.find(l=>l.dataset.cat === entry.target.id);
          if(active){
            active.classList.add('active');
            active.scrollIntoView({block:'nearest', inline:'center', behavior:'smooth'});
          }
        }
      });
   },{rootMargin:'-40% 0px -50% 0px', threshold:0});
    sections.forEach(s=>s && io.observe(s));
  }

  // Marquee is CSS animated; no JS needed. Keep search form server-side.
});
