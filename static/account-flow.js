(() => {
 const en=document.documentElement.lang==='en', f=document.querySelector('[data-flow]');
 if(!f)return;
 const submit=f.querySelector('button[type=submit]'), otp=f.elements.otp;
 if(otp){ const check=()=>{submit.disabled=!/^\d{6}$/.test(otp.value)};otp.addEventListener('input',check);check() }
 f.addEventListener('submit',e=>{if(!e.defaultPrevented){submit.setAttribute('aria-busy','true');submit.classList.add('sending')}});
 const resend=document.querySelector('[data-resend]');if(!resend)return;
 const end=Date.now()+1000*Number(resend.dataset.wait),btn=resend.querySelector('button'),timer=resend.querySelector('[data-timer]');
 function tick(){const n=Math.max(0,Math.ceil((end-Date.now())/1000));btn.disabled=n>0;timer.textContent=n?(en?'Resend in ':'Kirim ulang dalam ')+Math.floor(n/60).toString().padStart(2,'0')+':'+(n%60).toString().padStart(2,'0'):'';if(n)setTimeout(tick,250)}tick();
})();
