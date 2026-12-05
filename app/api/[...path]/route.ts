// Proxy restrito ao backend local; o navegador usa a mesma origem do painel.
const UPSTREAM='http://127.0.0.1:8097';
async function proxy(request:Request){
 const incoming=new URL(request.url);
 const path=incoming.pathname.replace(/^\/api(?=\/)/,'');
 if(!path.startsWith('/')||path.startsWith('//')||path.includes('..'))return new Response('Caminho inválido',{status:400});
 const origin=request.headers.get('origin');
 if(origin){
  let permitted=false;
  try{permitted=new URL(origin).origin===incoming.origin||origin==='https://super.atualize.click'}catch{}
  if(!permitted)return Response.json({detail:'Origem não autorizada.'},{status:403});
 }
 if(!['GET','HEAD','OPTIONS'].includes(request.method)&&!origin&&
    (request.headers.has('cookie')||path.startsWith('/auth/'))){
  return Response.json({detail:'Origem obrigatória.'},{status:403});
 }
 const headers=new Headers();
 for(const name of ['content-type','cookie','authorization','x-signature','x-request-id']){const v=request.headers.get(name);if(v)headers.set(name,v)}
 if(request.headers.has('origin'))headers.set('origin',UPSTREAM);
 try{
  const response=await fetch(UPSTREAM+path+incoming.search,{method:request.method,headers,body:['GET','HEAD'].includes(request.method)?undefined:request.body,redirect:'manual',duplex:'half'} as RequestInit);
  const outgoing=new Headers();
  for(const name of ['content-type','content-disposition']){const v=response.headers.get(name);if(v)outgoing.set(name,v)}
  outgoing.set('cache-control','no-store');
  const cookie=response.headers.get('set-cookie');
  if(cookie){let value=cookie.replace(/;\s*SameSite=[^;]+/i,'; SameSite=Lax');if((incoming.protocol==='https:'||request.headers.get('origin')?.startsWith('https:'))&&!/;\s*secure(?:;|$)/i.test(value))value+='; Secure';outgoing.set('set-cookie',value)}
  return new Response(response.body,{status:response.status,headers:outgoing});
 }catch{return new Response(JSON.stringify({detail:'Serviço temporariamente indisponível. Sua sessão foi preservada.'}),{status:502,headers:{'content-type':'application/json','cache-control':'no-store'}})}
}
export const GET=proxy;export const POST=proxy;export const DELETE=proxy;export const OPTIONS=proxy;
