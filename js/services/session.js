/* Sesión: permisos del usuario y cierre de sesión. */
const adm=()=>me&&me.perfil==='Administrador';
Object.assign(ACT,{
 async salir(){
  try{await api('POST','/api/auth/logout')}catch(e){}
  me=null;
  setToken(null);
  DB={users:[],clients:[],inter:[]};
  go('login');
 },
});
