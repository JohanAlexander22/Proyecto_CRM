/* Arranque: restaura la sesión desde la API, aplica el color y dibuja la primera pantalla. */
(async function(){
 await restoreSession();
 if(me)view='panel';
 applyColor(me?me.color:(function(){try{return localStorage.getItem('ch_color')}catch(e){}})());
 render();
})();
