document.addEventListener('DOMContentLoaded', function(){
  const sidebar = document.getElementById('sidebar');
  const layout = document.querySelector('.layout');
  const toggle = document.getElementById('sidebarToggle');
  const mobileToggle = document.getElementById('mobileToggle');
  const hamburgerBtn = document.getElementById('hamburgerBtn');
  const overlay = document.getElementById('overlay');
  // handle collapsed state for desktop (ShopCenter sidebar is 240px, collapse to 64)
  const collapsed = localStorage.getItem('sidebarCollapsed') === 'true';
  if(sidebar && layout && collapsed && window.innerWidth>760){
    sidebar.classList.add('collapsed');
    layout.classList.add('sidebar-collapsed');
    if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','false');
  }

  function toggleSidebar(){
    if(window.innerWidth<=760){
      sidebar.classList.toggle('open');
      if(overlay) overlay.classList.toggle('show');
      const isOpen = sidebar.classList.contains('open');
      if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded', isOpen ? 'true' : 'false');
    } else {
      const isCollapsed = sidebar.classList.contains('collapsed');
      if(isCollapsed){
        sidebar.classList.remove('collapsed');
        if(layout) layout.classList.remove('sidebar-collapsed');
        localStorage.setItem('sidebarCollapsed','false');
        if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','true');
      } else {
        sidebar.classList.add('collapsed');
        if(layout) layout.classList.add('sidebar-collapsed');
        localStorage.setItem('sidebarCollapsed','true');
        if(hamburgerBtn) hamburgerBtn.setAttribute('aria-expanded','false');
      }
    }
  }
  if(toggle) toggle.addEventListener('click', toggleSidebar);
  if(mobileToggle) mobileToggle.addEventListener('click', toggleSidebar);
  if(hamburgerBtn) hamburgerBtn.addEventListener('click', toggleSidebar);
  if(overlay) overlay.addEventListener('click', toggleSidebar);

  // quantity buttons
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

  // ShopCenter: toast
  window.showToast = function(message){
    const toast = document.getElementById('toast');
    if(!toast) return;
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(window._toastTimer);
    window._toastTimer = setTimeout(()=>toast.classList.remove('show'),2200);
  };

  // ShopCenter: flash timer
  let remaining = 2*3600 + 45*60 + 30;
  const hEl=document.getElementById('hours'), mEl=document.getElementById('mins'), sEl=document.getElementById('secs');
  if(hEl && mEl && sEl){
    setInterval(()=>{
      if(remaining <= 0) remaining = 3*3600;
      remaining--;
      const h=Math.floor(remaining/3600);
      const m=Math.floor((remaining%3600)/60);
      const s=remaining%60;
      hEl.textContent=String(h).padStart(2,'0');
      mEl.textContent=String(m).padStart(2,'0');
      sEl.textContent=String(s).padStart(2,'0');
    },1000);
  }

  // ShopCenter: hero dots carousel
  const dots=[...document.querySelectorAll('.hero-dots i')];
  if(dots.length){
    let active=0;
    setInterval(()=>{
      dots[active].classList.remove('active');
      active=(active+1)%dots.length;
      dots[active].classList.add('active');
    },3000);
  }

  // ShopCenter: search form fallback (server-side)
  const searchForm=document.getElementById('searchForm');
  if(searchForm){
    // let form submit normally to Flask; js toast only
    searchForm.addEventListener('submit', (e)=>{
      const q=document.getElementById('searchInput').value.trim();
      if(!q){
        // allow empty to show all
        return;
      }
    });
  }
});
