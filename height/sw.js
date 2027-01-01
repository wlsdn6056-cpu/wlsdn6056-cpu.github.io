/* 우리 아이 성장 기록 오프라인 지원. 기록은 여기가 아니라 화면의 localStorage에만 있다.
   같은 주소의 다른 앱이 캐시를 비울 수 있어 화면을 IndexedDB에도 한 벌 더 저장한다. */
const V='height-2',F=['./','index.html','manifest.webmanifest','icon-192.png','icon-512.png','icon-180.png'];
const idb=()=>new Promise((ok,no)=>{const r=indexedDB.open('height-offline',1);r.onupgradeneeded=()=>r.result.createObjectStore('p');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
const keep=async t=>{const d=await idb();await new Promise((ok,no)=>{const x=d.transaction('p','readwrite');x.objectStore('p').put(t,'html');x.oncomplete=ok;x.onerror=()=>no(x.error)});d.close()};
const kept=async()=>{const d=await idb();const t=await new Promise((ok,no)=>{const r=d.transaction('p').objectStore('p').get('html');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});d.close();return t};
async function refresh(){const r=await fetch('index.html',{cache:'no-cache'});if(!r.ok)return r;const c=await caches.open(V);await Promise.all([c.put('index.html',r.clone()),keep(await r.clone().text())]);return r}
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(V).then(c=>c.addAll(F)).then(refresh))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x.startsWith('height-')&&x!==V).map(x=>caches.delete(x)))).then(()=>clients.claim())));
self.addEventListener('fetch',e=>{
  const u=new URL(e.request.url);if(e.request.method!=='GET'||u.origin!==location.origin)return;
  if(e.request.mode==='navigate'){
    const net=refresh();e.waitUntil(net.catch(()=>{}));
    e.respondWith((async()=>{const r=await Promise.race([net.catch(()=>null),new Promise(o=>setTimeout(o,3000))]);if(r&&r.ok)return r;const c=await caches.open(V),h=await c.match('index.html');if(h)return h;
      const t=await kept().catch(()=>null);if(t)return new Response(t,{headers:{'Content-Type':'text/html; charset=utf-8'}});
      return net})());return}
  e.respondWith((async()=>{const c=await caches.open(V),h=await c.match(e.request,{ignoreSearch:true});if(h)return h;const r=await fetch(e.request);if(r.ok)c.put(e.request,r.clone());return r})());
});
