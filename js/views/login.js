/* Pantallas de acceso: inicio de sesión, registro de usuario, solicitud de recuperación y cambio de contraseña. */
function authView(){const app=$('#app');if(!['olvido','reset','registro'].includes(view))view='login';
 const wrap=b=>`<main class="lg"><form id="lf" class="lc" novalidate><div class="logo">ClientHub<small>GESTIÓN DE CLIENTES</small></div>${b}</form></main>`,
 msg=(t,ok)=>{const e=$('#le');e.textContent=t;e.hidden=false;e.className=ok?'err ok':'err'},
 back='<p class="hint"><a data-go="login">Volver al inicio de sesión</a></p>',box='<div id="le" class="err" hidden></div>';
 if(view==='registro'){app.innerHTML=wrap(`<p class="mu">Crea una cuenta para acceder al sistema</p><label>Nombre completo<input id="rn" autocomplete="name" placeholder="Tu nombre"></label><label>Correo electrónico<input id="rm" type="email" autocomplete="email" placeholder="usuario@empresa.com"></label><label>Contraseña<input id="rp" type="password" autocomplete="new-password" placeholder="Mínimo 6 caracteres"></label><label>Confirmar contraseña<input id="rq" type="password" autocomplete="new-password"></label>${box}<button class="btn gold">Crear cuenta</button>${back}`);
  $('#lf').onsubmit=async e=>{e.preventDefault();const n=$('#rn').value.trim(),m=$('#rm').value.trim().toLowerCase(),p=$('#rp').value,p2=$('#rq').value;
   if(!n||!m)return msg('Nombre y correo son obligatorios');if(!/^\S+@\S+\.\S+$/.test(m))return msg('Escribe un correo válido');if(p.length<6)return msg('La contraseña debe tener al menos 6 caracteres');if(p!==p2)return msg('Las contraseñas no coinciden');
   try{
    const res=await api('POST','/api/auth/register',{nombre:n,email:m,pass:p});
    setToken(res.token);me=res.user;await loadBootstrap();applyColor(me.color);go('panel');
   }catch(err){msg(err.message)}}}
 else if(view==='olvido'){app.innerHTML=wrap(`<p class="mu">Escribe el correo de tu cuenta y te enviaremos una solicitud para cambiar la contraseña.</p><label>Correo electrónico<input id="ru" type="email" autocomplete="email" placeholder="usuario@empresa.com"></label>${box}<button class="btn gold">Enviar solicitud</button>${back}`);
  $('#lf').onsubmit=async e=>{e.preventDefault();const k=$('#ru').value.trim().toLowerCase();if(!/^\S+@\S+\.\S+$/.test(k))return msg('Escribe un correo válido');
   demoMsg='';
   try{
    const res=await api('POST','/api/auth/forgot',{email:k});
    if(res.demoCode)enviarCorreoRecuperacion(k,res.demoCode);
    rEmail=k;go('reset');
   }catch(err){msg(err.message)}}}
 else if(view==='reset'){app.innerHTML=wrap(`<p class="mu">Si el correo está registrado, ya enviamos la solicitud. Revisa tu bandeja e ingresa el código para crear una nueva contraseña.</p>${demoMsg?`<div class="err ok">${E(demoMsg)}</div>`:''}<label>Correo electrónico<input id="re" type="email" value="${E(rEmail)}"></label><label>Código recibido<input id="rc" inputmode="numeric" maxlength="6" autocomplete="one-time-code"></label><label>Nueva contraseña<input id="rp" type="password" autocomplete="new-password"></label><label>Confirmar contraseña<input id="rq" type="password" autocomplete="new-password"></label>${box}<button class="btn gold">Cambiar contraseña</button>${back}`);
  $('#lf').onsubmit=async e=>{e.preventDefault();const k=$('#re').value.trim().toLowerCase(),c=$('#rc').value.trim(),p=$('#rp').value,p2=$('#rq').value;
   if(p.length<6)return msg('La contraseña debe tener al menos 6 caracteres');if(p!==p2)return msg('Las contraseñas no coinciden');
   try{
    await api('POST','/api/auth/reset',{email:k,code:c,pass:p});
    demoMsg='';flash='Contraseña actualizada. Ya puedes iniciar sesión.';go('login');
   }catch(err){msg(err.message)}}}
 else{app.innerHTML=wrap(`<p class="mu">Inicia sesión para continuar</p><label>Usuario o correo<input id="lu" autocomplete="username" placeholder="usuario@empresa.com"></label><label>Contraseña<input id="lp" type="password" autocomplete="current-password"></label>${box}<button class="btn gold">Iniciar sesión</button><p class="hint"><a data-go="registro">¿No tienes cuenta? Regístrate</a></p><p class="hint"><a data-go="olvido">¿Olvidaste tu contraseña?</a></p>`);
  if(flash){msg(flash,1);flash=''}
  $('#lf').onsubmit=async e=>{e.preventDefault();const k=$('#lu').value.trim().toLowerCase(),p=$('#lp').value;
   try{
    const res=await api('POST','/api/auth/login',{email:k,pass:p});
    setToken(res.token);me=res.user;await loadBootstrap();applyColor(me.color);go('panel');
   }catch(err){msg(err.message)}}}}
