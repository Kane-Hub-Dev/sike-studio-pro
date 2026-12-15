(() => {
 if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
 const installed=()=>matchMedia('(display-mode: standalone)').matches || navigator.standalone === true;
 if(installed()) return;
 let deferred;
 const button=document.createElement('button');
 button.className='install-trigger'; button.type='button'; button.textContent='Install app ↗';
 button.setAttribute('aria-label','Install SIKE STUDIO');
 const dialog=document.createElement('dialog'); dialog.className='install-dialog';
 dialog.innerHTML='<div class="install-mark"><img src="/assets/sike-icon-192.png" alt=""></div><span class="install-kicker">YOUR STUDIO, CLOSER</span><h2>INSTALL SIKE STUDIO</h2><p>Your creative workspace. Ready whenever you are.</p><p class="install-instructions" hidden></p><div class="install-actions"><button class="btn primary" type="button" data-install>Install SIKE STUDIO</button><button class="btn ghost" type="button" data-later>Maybe later</button></div>';
 document.body.append(button,dialog);
 const instructions=dialog.querySelector('.install-instructions'), install=dialog.querySelector('[data-install]');
 function open(){
  if(installed()) return;
  instructions.hidden=!!deferred; install.hidden=!deferred;
  if(!deferred) instructions.textContent=/iphone|ipad|ipod/i.test(navigator.userAgent) ? 'In Safari, tap Share, then Add to Home Screen.' : 'Open your browser menu and look for Install app or Add to Home screen. Availability depends on your browser.';
  if(!dialog.open) dialog.showModal();
 }
 button.addEventListener('click',open);
 dialog.querySelector('[data-later]').addEventListener('click',()=>{ try {localStorage.setItem('sike-install-dismissed',String(Date.now()));} catch (_) {} dialog.close(); });
 dialog.addEventListener('cancel',()=>{try{localStorage.setItem('sike-install-dismissed',String(Date.now()));}catch(_) {}});
 install.addEventListener('click',async()=>{if(!deferred)return; const prompt=deferred; deferred=null; await prompt.prompt(); await prompt.userChoice; dialog.close();});
 window.addEventListener('beforeinstallprompt',e=>{e.preventDefault();deferred=e;let dismissed=0;try{dismissed=Number(localStorage.getItem('sike-install-dismissed'))||0;}catch(_){} if(Date.now()-dismissed>30*86400000) open();});
 window.addEventListener('appinstalled',()=>{deferred=null;button.hidden=true;if(dialog.open)dialog.close();});
})();
