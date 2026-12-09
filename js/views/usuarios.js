/* Gestión de usuarios (solo administrador). */
function vUsuarios(){const u=ue&&ue!=='new'?DB.users.find(x=>x.id===ue):{perfil:'Estándar',estado:'Activo'};
 return['Gestión de usuarios',`<div class="tb"><span class="sp"></span><button class="btn gold" data-act="nu">+ Nuevo usuario</button></div><div class="g2" style="grid-template-columns:repeat(auto-fit,minmax(300px,1fr))"><section class="card ov" style="grid-column:span 1"><table><tr><th>Nombre<th>Usuario o correo<th>Perfil<th>Estado<th>Acciones</tr>${DB.users.map(x=>`<tr><td>${E(x.nombre)}<td>${E(x.email)}<td>${x.perfil}<td><span class="b ${x.estado==='Activo'?'b1':'b3'}">${x.estado}</span><td><a data-act="ed" data-id="${x.id}">Editar</a> · <a data-act="clave" data-id="${x.id}">Restablecer clave</a> · <a data-act="tog" data-id="${x.id}">${x.estado==='Activo'?'Desactivar':'Activar'}</a></tr>`).join('')}</table><p class="mu2">Solo el administrador accede. Los usuarios se desactivan, no se eliminan.</p></section>
<form id="uf" class="card" novalidate><h2>${ue&&ue!=='new'?'Editar usuario':'Nuevo usuario'}</h2><label>Nombre completo *<input name="nombre" value="${E(u.nombre)}"></label><label>Usuario o correo *<input name="email" value="${E(u.email)}"></label><label>Perfil *<select name="perfil">${opts(['Estándar','Administrador'],u.perfil)}</select></label><label>Estado<select name="estado">${opts(['Activo','Inactivo'],u.estado)}</select></label><label>Contraseña ${ue&&ue!=='new'?'(vacía = sin cambio)':'*'}<input name="pass" type="password" autocomplete="new-password"></label><span class="er" id="ue"></span><button class="btn gold">Guardar</button> <button type="button" class="btn" id="cx">Cancelar</button></form></div>`,()=>{
 $('#cx').onclick=()=>{ue=null;render()};$('#uf').onsubmit=async e=>{e.preventDefault();const v=Object.fromEntries(new FormData(e.target)),ed=ue&&ue!=='new',er=m=>$('#ue').textContent=m;
  if(!v.nombre.trim()||!v.email.trim())return er('Nombre y usuario o correo son obligatorios');if(DB.users.some(x=>x.email.toLowerCase()===v.email.trim().toLowerCase()&&(!ed||x.id!==ue)))return er('Ese usuario ya existe');if(!ed&&v.pass.length<6||ed&&v.pass&&v.pass.length<6)return er('La contraseña debe tener al menos 6 caracteres');
  try{
   if(ed){
    const res=await api('PUT','/api/users/'+ue,{nombre:v.nombre.trim(),email:v.email.trim(),perfil:v.perfil,estado:v.estado,pass:v.pass||undefined});
    const idx=DB.users.findIndex(x=>x.id===ue);if(idx>=0)DB.users[idx]=res.user;
   }else{
    const res=await api('POST','/api/users',{nombre:v.nombre.trim(),email:v.email.trim(),perfil:v.perfil,estado:v.estado,pass:v.pass});
    DB.users.push(res.user);
   }
   ue=null;toast('Usuario guardado');render();
  }catch(err){er(err.message)}
 }}]}
Object.assign(ACT,{
 nu(){ue='new';render()},ed(id){ue=id;render()},
 async tog(id){const u=DB.users.find(x=>x.id===id);if(u.id===me.id)return toast('No puedes desactivar tu propia cuenta');try{const res=await api('PATCH','/api/users/'+id+'/toggle',{});Object.assign(u,res.user);render()}catch(err){toast(err.message)}},
 clave(id){const u=DB.users.find(x=>x.id===id);modal(`<h2>Restablecer clave</h2><p class="mu2">Usuario: ${E(u.nombre)}</p><label>Nueva contraseña<input id="np" type="password" minlength="6"></label>`,async m=>{const v=m.querySelector('#np').value;if(v.length<6){toast('Mínimo 6 caracteres');return false}try{await api('PATCH','/api/users/'+id+'/password',{pass:v});toast('Clave restablecida')}catch(err){toast(err.message);return false}},'Guardar')},
});
