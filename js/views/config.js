/* Configuración: nombre, correo y color de la aplicación. */
function vConfig(){const sw=Object.keys(COL).map(k=>`<label class="sw"><input type="radio" name="color" value="${k}"${(me.color||'dorado')===k?' checked':''}><i style="background:${COL[k][0]}"></i>${k[0].toUpperCase()+k.slice(1)}</label>`).join('');
 return['Configuración',`<form id="sf" class="card" novalidate style="max-width:640px"><h2>Mi cuenta</h2><div class="fg"><label>Nombre de usuario<input name="nombre" value="${E(me.nombre)}"></label><label>Correo electrónico<input name="email" type="email" value="${E(me.email)}"></label></div><span class="er" id="se"></span><button class="btn gold">Guardar cambios</button><h2 style="margin:26px 0 12px">Color de la aplicación</h2><div class="sws">${sw}</div><p class="mu2">El color se aplica al elegirlo y se recuerda en tu cuenta.</p></form>`,()=>{
  document.querySelectorAll('[name=color]').forEach(r=>r.onchange=async()=>{try{const res=await api('PUT','/api/users/'+me.id,{color:r.value});Object.assign(me,res.user);const u=DB.users.find(x=>x.id===me.id);if(u)Object.assign(u,res.user);applyColor(r.value);toast('Color actualizado')}catch(err){toast(err.message)}});
  $('#sf').onsubmit=async e=>{e.preventDefault();const f=e.target,n=f.nombre.value.trim(),m=f.email.value.trim(),er=t=>$('#se').textContent=t;
   if(!n||!m)return er('El nombre y el correo son obligatorios');if(!/^\S+@\S+\.\S+$/.test(m))return er('Correo no válido');
   if(DB.users.some(x=>x.id!==me.id&&x.email.toLowerCase()===m.toLowerCase()))return er('Ese correo ya está en uso');
   try{
    const res=await api('PUT','/api/users/'+me.id,{nombre:n,email:m});
    Object.assign(me,res.user);
    const u=DB.users.find(x=>x.id===me.id);if(u)Object.assign(u,res.user);
    toast('Cambios guardados');render();
   }catch(err){er(err.message)}
  }}]}
