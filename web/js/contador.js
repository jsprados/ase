// Visitas, sin cookies ni nada guardado en el navegador. Avisa a GoatCounter de que se ha abierto la página y escribe el total al pie.
// Solo actúa en la web de verdad (data-web): ni en copias, ni en pruebas, ni con navegadores que maneja un programa.
// Uso: <script src="contador.js" data-codigo="codigo-en-goatcounter" data-web="www.ejemplo.es" async></script> y <p id="visitas" hidden>Visitas: <b></b></p>
{const {codigo,web}=document.currentScript.dataset,raiz=`https://${codigo}.goatcounter.com/`;
if(location.hostname===web&&!navigator.webdriver){
 const cuenta=()=>{
  let u=location;try{const c=new URL(document.querySelector('link[rel=canonical]').href);if(c.hostname===web)u=c}catch(e){} // la dirección limpia de la página, sin lo que lleve detrás
  const q=new URLSearchParams({p:u.pathname+u.search,t:document.title,s:screen.width,rnd:Math.random().toString(36).slice(2,8)});
  try{if(new URL(document.referrer).hostname!==web)q.set('r',document.referrer)}catch(e){} // de dónde viene, si viene de otra web
  const d=raiz+'count?'+q;if(!navigator.sendBeacon||!navigator.sendBeacon(d))new Image().src=d;
  const e=document.getElementById('visitas'),b=e&&e.querySelector('b');
  if(b)fetch(raiz+'counter/TOTAL.json').then(r=>r.ok?r.json():{}).then(x=>{const n=+String(x.count||'').replace(/\D/g,'');
   if(n){b.textContent=n.toLocaleString(document.documentElement.lang||'es',{useGrouping:true});e.hidden=false}}).catch(()=>{})};
 document.readyState==='complete'?cuenta():addEventListener('load',cuenta,{once:true})}}
