/* Color de la aplicación (se elige en Configuración). */
function applyColor(n){const c=COL[n]||COL.dorado,s=document.documentElement.style;s.setProperty('--gold',c[0]);s.setProperty('--gl',c[1]);try{localStorage.setItem('ch_color',n)}catch(e){}}
