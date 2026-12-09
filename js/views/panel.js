/* Panel principal. */
function vPanel(){const C=DB.clients,n=e=>C.filter(c=>c.estado===e).length;
 const pr=C.filter(c=>c.prox).sort((a,b)=>a.prox.localeCompare(b.prox)).slice(0,5),ul=[...C].sort((a,b)=>b.fecha.localeCompare(a.fecha)).slice(0,4),ui=[...DB.inter].sort((a,b)=>b.fecha.localeCompare(a.fecha)).slice(0,4);
 return['Panel principal',`<div class="tb"><span class="sp"></span><button class="btn gold" data-go="nuevo">+ Nuevo cliente</button><button class="btn" data-go="clientes">Ver clientes</button></div>
<div class="stats"><div class="stat" data-act="fil" data-id=""><b>${C.length}</b><span>Total de clientes</span></div>${ES.map(e=>`<div class="stat" data-act="fil" data-id="${e}"><b>${n(e)}</b><span>${e==='Inactivo'?'Inactivos':e==='Activo'?'Activos':e==='Prospecto'?'Prospectos':e}</span></div>`).join('')}</div>
<div class="g2"><section class="card"><h2>Próximos contactos</h2><div class="ov"><table><tr><th>Cliente<th>Fecha<th>Estado</tr>${pr.map(c=>`<tr><td><a data-go="detalle" data-id="${c.id}">${E(c.nombre)}</a><td>${fd(c.prox)}<td>${c.prox<iso()?'<span class="b bv">Vencido</span>':'<span class="b">Pendiente</span>'}</tr>`).join('')||'<tr><td colspan=3>Sin contactos programados</tr>'}</table></div></section>
<section class="card"><h2>Últimos clientes registrados</h2><div class="ov"><table><tr><th>Nombre<th>Estado<th>Registro</tr>${ul.map(c=>`<tr><td><a data-go="detalle" data-id="${c.id}">${E(c.nombre)}</a><td>${bd(c.estado)}<td>${fd(c.fecha)}</tr>`).join('')||'<tr><td colspan=3>Aún no hay clientes registrados</tr>'}</table></div></section></div>
<section class="card"><h2>Últimas interacciones</h2><div class="ov"><table><tr><th>Cliente<th>Tipo<th>Fecha<th>Registrado por</tr>${ui.map(i=>`<tr><td><a data-go="detalle" data-id="${i.cid}">${E((cl(i.cid)||{}).nombre)}</a><td>${i.tipo}<td>${fd(i.fecha)}<td>${E(un(i.uid))}</tr>`).join('')||'<tr><td colspan=4>Aún no hay interacciones</tr>'}</table></div></section>`]}
Object.assign(ACT,{
 fil(id){fe=id;q='';go('clientes')}
});
