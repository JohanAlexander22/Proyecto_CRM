/* CAPA DE DATOS conectada a la API REST / SQLite.
   Mantiene DB en memoria sincronizado con el servidor mediante fetch(). */
const TOKEN_KEY='ch_token';
let DB={users:[],clients:[],inter:[]};

function getToken(){try{return sessionStorage.getItem(TOKEN_KEY)}catch(e){return null}}
function setToken(t){try{if(t)sessionStorage.setItem(TOKEN_KEY,t);else sessionStorage.removeItem(TOKEN_KEY)}catch(e){}}

async function api(method,path,body){
 const headers={'Content-Type':'application/json'};
 const token=getToken();
 if(token)headers['Authorization']='Bearer '+token;
 const opts={method,headers};
 if(body!==undefined)opts.body=JSON.stringify(body);
 const res=await fetch(path,opts);
 let data={};
 try{data=await res.json()}catch(e){}
 if(!res.ok){
  if(res.status===401&&!path.startsWith('/api/auth/')){
   setToken(null);me=null;DB={users:[],clients:[],inter:[]};go('login');
  }
  const err=new Error(data.error||'Error en el servidor');
  err.status=res.status;
  throw err;
 }
 return data;
}

async function loadBootstrap(){
 const data=await api('GET','/api/bootstrap');
 DB.users=data.users||[];
 DB.clients=data.clients||[];
 DB.inter=data.inter||[];
 return DB;
}

async function restoreSession(){
 if(!getToken())return null;
 try{
  const data=await api('GET','/api/auth/me');
  me=data.user;
  await loadBootstrap();
  return me;
 }catch(e){
  setToken(null);
  me=null;
  return null;
 }
}

const cl=id=>DB.clients.find(c=>c.id===id),un=id=>(DB.users.find(u=>u.id===id)||{}).nombre||'—';
const lastC=id=>DB.inter.filter(i=>i.cid===id).map(i=>i.fecha).sort().pop();
