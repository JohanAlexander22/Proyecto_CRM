/* Funciones de ayuda: selector, escape de HTML, fechas, ids, insignias de estado y opciones de <select>. */
const $=s=>document.querySelector(s);
const E=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const iso=(n=0)=>{const d=new Date();d.setDate(d.getDate()+n);return new Date(d-d.getTimezoneOffset()*6e4).toISOString().slice(0,10)};
const nowT=()=>new Date(Date.now()-new Date().getTimezoneOffset()*6e4).toISOString().slice(0,16);
const fd=s=>s?s.slice(0,10).split('-').reverse().join('/'):'—';
const uid=()=>Date.now().toString(36)+Math.random().toString(36).slice(2,5);
const bd=e=>`<span class="b b${ES.indexOf(e)}">${e}</span>`;
const opts=(a,v)=>a.map(x=>`<option${x===v?' selected':''}>${x}</option>`).join('');
