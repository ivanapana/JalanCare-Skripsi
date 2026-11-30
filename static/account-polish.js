(() => {
 const en=document.documentElement.lang==='en';
 document.querySelectorAll('input[type=password]').forEach((input,i)=>{
  const label=input.closest('label'); if(!label)return;
  const wrap=document.createElement('div'), btn=document.createElement('button');
  wrap.className='jc-secret'; input.before(wrap); wrap.append(input,btn);
  btn.type='button';btn.className='jc-toggle';
  if(!input.id)input.id='jc-secret-'+i;
  btn.setAttribute('aria-controls',input.id);
  function show(open){
   input.type=open?'text':'password';
   const eye=open
    ? '<path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/>'
    : '<path d="M3 9c2 4 5 6 9 6s7-2 9-6M5 12l-2 2M9 14l-1 3M15 14l1 3M19 12l2 2"/>';
   btn.innerHTML='<svg viewBox="0 0 24 24" width="21" height="21" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+eye+'</svg>';
   btn.setAttribute('aria-label',open?(en?'Hide password':'Sembunyikan kata sandi'):(en?'Show password':'Lihat kata sandi'));
  }
  show(false);btn.onclick=()=>show(input.type==='password');
 });
 const wait=document.querySelector('[data-wait-seconds]');if(!wait)return;
 const end=Date.now()+Number(wait.dataset.waitSeconds)*1000;
 function tick(){const s=Math.max(0,Math.ceil((end-Date.now())/1000));
 if(!s){wait.textContent=en?'You can try again now.':'Kamu sudah bisa mencoba lagi.';return;}
 wait.querySelector('strong').textContent=[Math.floor(s/60),s%60].map(v=>String(v).padStart(2,'0')).join(':');
 setTimeout(tick,250);}
 tick();
})();
