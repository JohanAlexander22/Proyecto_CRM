/* Listado de clientes y formulario de registro / edición. */
function vClientes(){const s=q.toLowerCase(),L=DB.clients.filter(c=>(!fe||c.estado===fe)&&(!s||[c.nombre,c.tel,c.correo].join(' ').toLowerCase().includes(s))).sort((a,b)=>a.nombre.localeCompare(b.nombre));
 return['Clientes',`<div class="tb"><input id="q" placeholder="Buscar por nombre, teléfono o correo" value="${E(q)}" style="flex:1;min-width:200px;max-width:460px"><select id="fe" style="width:auto"><option value="">Estado: todos</option>${opts(ES,fe)}</select><button class="btn" data-act="buscar">Buscar</button><span class="sp"></span><button class="btn gold" data-go="nuevo">+ Nuevo cliente</button></div>
<div class="grid">${L.map(c=>`<article class="cl"><div class="tile" data-go="detalle" data-id="${c.id}">${E(c.nombre[0])}${c.estado==='Inactivo'?'<em>Inactivo</em>':''}</div><h3>${E(c.nombre)}</h3><p>${c.tipo} · ${E(c.tel)}</p><p>${E(c.correo)||'—'}</p><p>${bd(c.estado)} · ${E(un(c.resp))}</p><p>Registro: ${fd(c.fecha)}</p><div class="ac"><button class="btn sm" data-go="detalle" data-id="${c.id}">Ver</button><button class="btn sm" data-go="editar" data-id="${c.id}">Editar</button>${adm()?`<button class="btn sm red" data-act="del" data-id="${c.id}">Eliminar</button>`:''}</div></article>`).join('')||'<p class="empty">No se encontraron clientes</p>'}</div>`,()=>{$('#q').onkeydown=e=>e.key==='Enter'&&ACT.buscar();$('#fe').onchange=ACT.buscar}]}
function vForm(id){const c=id?cl(id):{tipo:'Persona',estado:'Prospecto',resp:me.id},R=DB.users.filter(u=>u.estado==='Activo'||u.id===c.resp);
 return[id?'Edición de cliente':'Registro de nuevo cliente',`<form id="cf" class="card" novalidate><div class="fg"><label>Nombre o razón social *<input name="nombre" value="${E(c.nombre)}" placeholder="Nombre completo o razón social"><span class="er" data-e="nombre"></span></label>
<label>Tipo de cliente *<select name="tipo">${opts(['Persona','Empresa'],c.tipo)}</select></label>
<label>Teléfono *<input name="tel" value="${E(c.tel)}" placeholder="809-000-0000" inputmode="tel"><span class="er" data-e="tel"></span></label>
<label>Correo electrónico<input name="correo" type="email" value="${E(c.correo)}" placeholder="correo@ejemplo.com"><span class="er" data-e="correo"></span></label>
<label>Dirección<input name="dir" value="${E(c.dir)}" placeholder="Calle, sector, ciudad"></label>
<label>Cédula o RNC<input name="doc" value="${E(c.doc)}" placeholder="Opcional"><span class="wn" id="dup"></span><span class="er" data-e="doc"></span></label>
<label>Estado *<select name="estado">${opts(ES,c.estado)}</select></label>
<label>Responsable *<select name="resp">${R.map(u=>`<option value="${u.id}"${u.id===c.resp?' selected':''}>${E(u.nombre)}</option>`).join('')}</select></label>
<label class="full">Observaciones generales<textarea name="obs" rows="4" placeholder="Notas sobre el cliente">${E(c.obs)}</textarea></label></div>
<p class="mu2">* Campos obligatorios. ${id?'Fecha de registro: '+fd(c.fecha)+' (no editable).':'La fecha de registro es automática.'}</p><button class="btn gold">${id?'Guardar cambios':'Guardar'}</button> <button type="button" class="btn" id="cx">Cancelar</button></form>`,()=>{
 const f=$('#cf'),dup=()=>{const v=f.doc.value.trim(),d=v&&DB.clients.find(x=>x.doc===v&&x.id!==id);$('#dup').textContent=d?'Ya existe un cliente con este dato: '+d.nombre:'';return!!d};f.doc.oninput=dup;
 $('#cx').onclick=()=>go(id?'detalle':'clientes',id);
 f.onsubmit=async e=>{e.preventDefault();const v=Object.fromEntries(new FormData(f)),er={};v.nombre=v.nombre.trim();v.tel=v.tel.trim();v.doc=v.doc.trim();v.correo=v.correo.trim();
  if(!v.nombre)er.nombre='Campo obligatorio';if(!v.tel)er.tel='Campo obligatorio';else if(v.tel.replace(/\D/g,'').length<7)er.tel='Escribe un teléfono válido';
  if(v.correo&&!/^\S+@\S+\.\S+$/.test(v.correo))er.correo='Correo no válido';if(dup())er.doc='La cédula o RNC ya está registrada';
  f.querySelectorAll('[data-e]').forEach(s=>s.textContent=er[s.dataset.e]||'');if(Object.keys(er).length)return;
  try{
   if(id){
    const res=await api('PUT','/api/clients/'+id,v);
    const idx=DB.clients.findIndex(x=>x.id===id);
    if(idx>=0)DB.clients[idx]=res.client;
   }else{
    const res=await api('POST','/api/clients',v);
    DB.clients.push(res.client);
    id=res.client.id;
   }
   toast('Cliente guardado');go('detalle',id);
  }catch(err){toast(err.message)}
 }}]}
Object.assign(ACT,{
 del(id){const c=cl(id);modal(`<h2>¿Eliminar cliente?</h2><p>¿Eliminar a «${E(c.nombre)}»? También se perderá su historial de interacciones.</p>`,async()=>{try{await api('DELETE','/api/clients/'+id);DB.clients=DB.clients.filter(x=>x.id!==id);DB.inter=DB.inter.filter(i=>i.cid!==id);go('clientes');toast('Cliente eliminado')}catch(err){toast(err.message);return false}},'Sí, eliminar',1)},
 estado(id){const c=cl(id);modal(`<h2>Cambiar estado</h2><label>Nuevo estado<select id="ns">${opts(ES,c.estado)}</select></label>`,async m=>{try{const res=await api('PATCH','/api/clients/'+id+'/estado',{estado:m.querySelector('#ns').value});Object.assign(c,res.client);render();toast('Estado actualizado')}catch(err){toast(err.message);return false}},'Guardar')},
 buscar(){q=$('#q').value.trim();fe=$('#fe').value;render()},
});
