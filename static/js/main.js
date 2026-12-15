document.addEventListener('DOMContentLoaded', function(){
  const sidebar = document.getElementById('sidebar');
  const hamburgerBtn = document.getElementById('hamburgerBtn');
  const overlay = document.getElementById('overlay');
  const drawer = document.getElementById('drawer');
  const cartToggle = document.getElementById('cartToggle');
  const drawerClose = document.getElementById('drawerClose');

  // Sidebar hamburger — desktop: fully hide sidebar, show floating expand button
  const expandBtn = document.getElementById('sidebarExpandBtn');
  function syncSidebarState(isCollapsed){
    if(isCollapsed){
      sidebar.classList.add('collapsed');
      document.body.classList.add('sidebar-collapsed');
      if(expandBtn) expandBtn.hidden = false;
      sidebar.setAttribute('aria-hidden','true');
      if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','false');
    } else {
      sidebar.classList.remove('collapsed');
      document.body.classList.remove('sidebar-collapsed');
      if(expandBtn) expandBtn.hidden = true;
      sidebar.removeAttribute('aria-hidden');
      if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','true');
    }
  }
  const collapsed = localStorage.getItem('sidebarCollapsed') === 'true';
  if(sidebar && collapsed && window.innerWidth>980){
    syncSidebarState(true);
  } else if(expandBtn){
    expandBtn.hidden = true;
  }
  function toggleSidebar(){
    if(window.innerWidth<=980){
      sidebar.classList.toggle('open');
      if(sidebar.classList.contains('open')){
        overlay.classList.add('open');
      } else {
        if(!drawer || !drawer.classList.contains('open')) overlay.classList.remove('open');
      }
    } else {
      const willCollapse = !sidebar.classList.contains('collapsed');
      syncSidebarState(willCollapse);
      localStorage.setItem('sidebarCollapsed', String(willCollapse));
      if(!willCollapse && hamburgerBtn) hamburgerBtn.focus();
      else if(willCollapse && expandBtn) expandBtn.focus();
    }
  }
  if(hamburgerBtn) hamburgerBtn.addEventListener('click', toggleSidebar);
  if(expandBtn) expandBtn.addEventListener('click', toggleSidebar);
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

  // Marketplace: search, sort, marquee
  const searchInput = document.getElementById('searchInput');
  const searchCount = document.getElementById('searchCount');
  if(searchInput){
    searchInput.addEventListener('input', () => {
      const q = searchInput.value.trim().toLowerCase();
      let totalVisible = 0;
      document.querySelectorAll('.cat-section').forEach(section => {
        const cards = section.querySelectorAll('.p-card');
        let visibleInSection = 0;
        cards.forEach(card => {
          const hay = (card.dataset.search || card.textContent).toLowerCase();
          const match = q === '' || hay.includes(q);
          card.classList.toggle('hidden', !match);
          if(match) visibleInSection++;
        });
        totalVisible += visibleInSection;
        section.style.display = (q !== '' && visibleInSection === 0) ? 'none' : '';
        const noRes = section.querySelector('.no-results');
        if(noRes) noRes.style.display = (q !== '' && visibleInSection === 0) ? 'block' : 'none';
      });
      // featured marketplace grid
      const featCards = document.querySelectorAll('#lotsGrid .p-card');
      if(featCards.length){
        let featVisible = 0;
        featCards.forEach(card => {
          const hay = (card.dataset.search || card.textContent).toLowerCase();
          const match = q === '' || hay.includes(q);
          card.classList.toggle('hidden', !match);
          if(match) featVisible++;
        });
        const featSection = document.getElementById('featured');
        if(featSection) featSection.style.display = (q !== '' && featVisible===0) ? 'none' : '';
        totalVisible += featVisible;
      }
      if(searchCount) searchCount.textContent = q === '' ? '' : `${totalVisible} piece${totalVisible !== 1 ? 's' : ''} found`;
    });
  }

  document.querySelectorAll('.sort-select').forEach(sel => {
    sel.addEventListener('change', () => {
      const grid = document.getElementById('grid-' + sel.dataset.sortTarget);
      if(!grid) return;
      const cards = Array.from(grid.children).filter(c => c.classList.contains('p-card'));
      const getPrice = c => parseFloat((c.querySelector('.p-price')?.textContent || '').replace(/[^0-9.]/g,'')) || 0;
      const getName = c => (c.querySelector('.p-name')?.textContent || '').trim();
      if(sel.value === 'price-asc') cards.sort((a,b) => getPrice(a) - getPrice(b));
      else if(sel.value === 'price-desc') cards.sort((a,b) => getPrice(b) - getPrice(a));
      else if(sel.value === 'name-asc') cards.sort((a,b) => getName(a).localeCompare(getName(b)));
      else return; // Featured default — no-op (page reload would reset)
      cards.forEach(c => grid.appendChild(c));
    });
  });

  // Marquee: populate if empty (categories fallback)
  const marqueeTrack = document.getElementById('marqueeTrack');
  if(marqueeTrack && marqueeTrack.children.length <= 2){
    const fallback = ['Hand-blown decanters from Fife','Cashmere overcoats from Biella','Citrine settings from Jaipur','Letterpress notebooks, edition of 300','Vetiver eau de parfum, small batch','Cast-iron teapots from the Vosges'];
    const items = fallback.concat(fallback);
    marqueeTrack.innerHTML = items.map(t => `<span>${t}</span>`).join('');
  }

  // Marketplace: entire p-card clickable, but Add to Cart stays independent
  // Stretched link handles most navigation; JS handles p-card data-href fallback + keyboard
  document.addEventListener('click', function(e){
    // ignore clicks inside add-to-cart / sort / any control
    if(e.target.closest('.qty-holder, form, button, select, a.btn')) return;
    const card = e.target.closest('.p-card[data-href]');
    if(card){
      // if stretched link exists, let it handle; else fallback to data-href
      const link = card.querySelector('.p-card-link');
      if(link){
        // link will navigate; allow default — do nothing
        return;
      }
      window.location.href = card.dataset.href;
    }
  });
  // prevent add-to-cart form button from bubbling to card
  document.querySelectorAll('.p-card form, .p-card .qty-holder button').forEach(el => {
    el.addEventListener('click', e => e.stopPropagation());
  });
  // keyboard: Enter on focused card
  document.addEventListener('keydown', function(e){
    if(e.key === 'Enter'){
      const card = e.target.closest('.p-card[data-href]');
      if(card && e.target === card) window.location.href = card.dataset.href;
    }
  });

  // Cart mini subtotal from server count (fallback) — update if drawer has data
  // main.js drawer subtotal already handled via Flask CartItem count in base.html
});
