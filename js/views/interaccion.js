/* Registro de interacción / seguimiento. */
function vInter(){const c=cl(arg);
 return['Registro de seguimiento',`<p><a data-go="detalle" data-id="${c.id}">← ${E(c.nombre)}</a></p><form id="if" class="card" novalidate><div class="fg"><label>Cliente<input value="${E(c.nombre)}" disabled></label><label>Estado actual<input value="${c.estado}" disabled></label>
<label>Tipo de interacción *<select name="tipo">${opts(TI)}</select></label><label>Fecha y hora *<input name="fecha" type="datetime-local" value="${nowT()}"></label>
<label class="full">Descripción *<textarea name="desc" rows="4" placeholder="¿Qué se habló con el cliente?"></textarea><span class="er" id="ed"></span></label>
<label class="full">Resultado<input name="res" placeholder="Resultado del contacto"></label><label>Fecha del próximo contacto (opcional)<input name="prox" type="date" min="${iso()}"></label>
<label>Nuevo estado (opcional)<select name="estado"><option value="">Sin cambio</option>${opts(ES)}</select></label></div><p class="mu2">Al guardar aparece en el historial y se actualizan el estado y el próximo contacto.</p><button class="btn gold">Guardar</button> <button type="button" class="btn" id="cx">Cancelar</button></form>`,()=>{
 $('#cx').onclick=()=>go('detalle',c.id);$('#if').onsubmit=async e=>{e.preventDefault();const f=e.target,v=Object.fromEntries(new FormData(f));if(!v.desc.trim()||!v.fecha){$('#ed').textContent='Completa la descripción y la fecha';return}
  try{
   const res=await api('POST','/api/interactions',{cid:c.id,tipo:v.tipo,fecha:v.fecha,desc:v.desc.trim(),res:v.res.trim(),prox:v.prox,estado:v.estado});
   DB.inter.unshift(res.interaction);
   Object.assign(c,res.client);
   toast('Interacción guardada');go('detalle',c.id);
  }catch(err){$('#ed').textContent=err.message}
 }}]}
