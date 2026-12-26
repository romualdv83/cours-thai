const C='vallarcher-45';
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(l=>Promise.all(l.filter(n=>n.startsWith('vallarcher-')&&n!==C).map(n=>caches.delete(n))))));
self.addEventListener('install',e=>e.waitUntil(caches.open(C).then(c=>c.addAll(['./','arbre.js?v=11.10','lignee/ro.json','manifest.json','icon.png','synthese.html']))));
self.addEventListener('fetch',e=>{if(e.request.method!=='GET')return;
 e.respondWith(fetch(e.request.url,{cache:'no-cache'}).then(r=>{if(r.ok){const k=r.clone();caches.open(C).then(c=>c.put(e.request,k))}return r}).catch(()=>caches.match(e.request,{ignoreSearch:true})))});
