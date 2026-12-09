/* Navegación entre pantallas, acciones de los botones (ACT) y estructura general (menú + encabezado). */
const ACT={};
function go(v,a){view=v;arg=a||null;render();scrollTo(0,0)}
document.addEventListener('click',e=>{const t=e.target.closest('[data-go]');if(t){e.preventDefault();go(t.dataset.go,t.dataset.id)}const a=e.target.closest('[data-act]');if(a)ACT[a.dataset.act](a.dataset.id)});
const nav=[['panel','Panel'],['clientes','Clientes'],['reportes','Reportes'],['usuarios','Usuarios'],['config','Configuración']];
const home={nuevo:'clientes',editar:'clientes',detalle:'clientes',inter:'clientes'};
function render(){const app=$('#app');
 if(!me){authView();return}
 if(view==='usuarios'&&!adm())view='panel';
 const V={panel:vPanel,clientes:vClientes,nuevo:()=>vForm(),editar:()=>vForm(arg),detalle:vDetalle,inter:vInter,reportes:vReportes,usuarios:vUsuarios,config:vConfig};
 const [t,b,fn]=V[view](),on=home[view]||view;
 app.innerHTML=`<header class="top"><div class="logo" data-go="panel">ClientHub<small>CRM</small></div><nav>${nav.filter(n=>n[0]!=='usuarios'||adm()).map(n=>`<a data-go="${n[0]}" class="${n[0]===on?'on':''}">${n[1]}</a>`).join('')}</nav><div class="who"><span>${E(me.nombre)} · ${me.perfil}</span><a data-act="salir">Cerrar sesión</a></div></header><div class="band"><h1>${t}</h1></div><main class="w">${b}</main>`;
 fn&&fn()}
