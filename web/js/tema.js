// Fondo claro u oscuro, con un botón: <button type="button" id="tema" hidden>. Va en la cabecera, antes que el estilo: así no se ve primero el otro fondo.
// Mientras nadie elige, manda el dispositivo. Volver al fondo del dispositivo borra lo elegido, que solo se guarda en este navegador.
{const r=document.documentElement,K="fondo",disp=matchMedia("(prefers-color-scheme: dark)"),
ajeno=/(^|\.)claude(usercontent)?\.(ai|com)$/.test(location.hostname), // en el visor de Claude el fondo lo pone el visor
L=r.lang==="en"?["Switch to dark background","Switch to light background"]:["Cambiar a fondo oscuro","Cambiar a fondo claro"],
oscuro=()=>r.dataset.theme?r.dataset.theme==="dark":disp.matches,
rotula=()=>{const b=document.getElementById("tema");if(b){b.hidden=false;b.title=L[+oscuro()];b.setAttribute("aria-label",b.title)}},
pon=t=>{if(t)r.dataset.theme=t;else delete r.dataset.theme;rotula()},
lee=()=>{try{const t=localStorage.getItem(K);pon(t==="dark"||t==="light"?t:"")}catch(e){rotula()}};
if(!ajeno&&CSS.supports("color","light-dark(#000,#fff)")){lee();
document.addEventListener("DOMContentLoaded",rotula);disp.addEventListener("change",rotula);
addEventListener("pageshow",e=>{if(e.persisted)lee()});addEventListener("storage",lee); // al volver atrás y en las demás pestañas
document.addEventListener("click",e=>{if(!e.target.closest?.("#tema"))return;const o=!oscuro(),t=o===disp.matches?"":o?"dark":"light";pon(t);try{t?localStorage.setItem(K,t):localStorage.removeItem(K)}catch(e){}})}}
