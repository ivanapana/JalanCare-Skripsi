(() => {
  for (const form of document.querySelectorAll('form.filters')) {
    let timer;
    const apply = () => { clearTimeout(timer); if (form.reportValidity()) form.requestSubmit(); };
    form.addEventListener('change', e => { if (e.target.type !== 'search') apply(); });
    const search=form.querySelector('[type=search]');
    if(search) {
      search.addEventListener('input',e=>{clearTimeout(timer);if(!e.isComposing)timer=setTimeout(apply,650)});
      if(new URLSearchParams(location.search).has('q') && performance.getEntriesByType('navigation')[0]?.type==='navigate'){
        search.focus({preventScroll:true}); search.setSelectionRange(search.value.length,search.value.length);
      }
    }
    form.classList.add('jc-autofilter');
  }
})();
