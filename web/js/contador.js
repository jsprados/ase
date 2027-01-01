// Visitas, sin cookies ni nada guardado en el navegador. Avisa a GoatCounter de que se ha abierto la página y escribe el total al pie.
// Solo actúa en la web de verdad (data-web): ni en copias, ni en pruebas, ni con navegadores que maneja un programa.
// La cifra se pide «hasta mañana»: GoatCounter guarda muchas horas la misma respuesta, y con otra fecha cada día se renueva al menos a diario.
// Uso: <script src="contador.js" data-codigo="codigo-en-goatcounter" data-web="www.ejemplo.es" async></script> y <p id="visitas" hidden>Visitas: <b></b></p>
{const {codigo,web}=document.currentScript.dataset,raiz=`https://${codigo}.goatcounter.com/`;
if(location.hostname===web&&!navigator.webdriver){
 let antes;
 const cuenta=()=>{
  let u=location;try{const c=new URL(document.querySelector('link[rel=canonical]').href);if(c.hostname===web)u=c}catch(e){} // la dirección limpia de la página, sin lo que lleve detrás
  const p=u.pathname+u.search;if(p===antes)return;
  const q=new URLSearchParams({p,t:document.title,s:screen.width,rnd:Math.random().toString(36).slice(2,8)});
  try{if(antes===undefined&&new URL(document.referrer).hostname!==web)q.set('r',document.referrer)}catch(e){} // de dónde viene, si viene de otra web
  antes=p;const d=raiz+'count?'+q;if(!navigator.sendBeacon||!navigator.sendBeacon(d))new Image().src=d;
  const e=document.getElementById('visitas'),b=e&&e.querySelector('b');
  if(b&&e.hidden)fetch(raiz+'counter/TOTAL.json?end='+new Date(Date.now()+864e5).toISOString().slice(0,10)).then(r=>r.ok?r.json():{}).then(x=>{const n=+String(x.count||'').replace(/\D/g,'');
   if(n){b.textContent=n.toLocaleString(document.documentElement.lang||'es',{useGrouping:true});e.hidden=false}}).catch(()=>{})},
 empieza=()=>{cuenta();const t=document.querySelector('title');if(t)new MutationObserver(()=>setTimeout(cuenta,200)).observe(t,{childList:true})}; // las webs que cambian de dirección sin recargar cambian también el título
 document.readyState==='complete'?empieza():addEventListener('load',empieza,{once:true})}}
