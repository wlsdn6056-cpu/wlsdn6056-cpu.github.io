/* 베트남 가족여행 오프라인 지원.
   같은 주소의 다른 앱이 캐시를 비울 수 있어 화면을 IndexedDB에도 한 벌 더 저장한다. */
const V='trip-1',F=['./','index.html','manifest.webmanifest','icon.png'];
const idb=()=>new Promise((ok,no)=>{const r=indexedDB.open('trip-offline',1);r.onupgradeneeded=()=>r.result.createObjectStore('p');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
const keep=async t=>{const d=await idb();await new Promise((ok,no)=>{const x=d.transaction('p','readwrite');x.objectStore('p').put(t,'html');x.oncomplete=ok;x.onerror=()=>no(x.error)});d.close()};
const kept=async()=>{const d=await idb();const t=await new Promise((ok,no)=>{const r=d.transaction('p').objectStore('p').get('html');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});d.close();return t};
async function refresh(){const r=await fetch('index.html',{cache:'no-cache'});if(!r.ok)return r;const c=await caches.open(V);await Promise.all([c.put('index.html',r.clone()),keep(await r.clone().text())]);return r}
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(V).then(c=>c.addAll(F)).then(refresh))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('trip-')&&x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
  if(e.request.mode==='navigate'){
    const net=refresh();e.waitUntil(net.catch(()=>{}));
    e.respondWith((async()=>{const c=await caches.open(V),h=await c.match('index.html');if(h)return h;
      const t=await kept().catch(()=>null);if(t)return new Response(t,{headers:{'Content-Type':'text/html; charset=utf-8'}});
      return net})());return}
  e.respondWith((async()=>{const c=await caches.open(V),h=await c.match(e.request,{ignoreSearch:true});if(h)return h;const r=await fetch(e.request);if(r.ok)c.put(e.request,r.clone());return r})());
});
