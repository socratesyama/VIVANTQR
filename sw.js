// ビルド時に vite.config.ts が、ビルド識別子と事前キャッシュ一覧の2か所を埋めて dist/sw.js を作る。
// 内容が変わるたびに sw.js のバイト列が変わるので、再デプロイで必ず更新が検知される。
const V='kg-bc919941',A=["assets/index-c6bc1b01.css","assets/index-bc919941.js","icon.svg","index.html","manifest.webmanifest"];
self.addEventListener('install',e=>e.waitUntil(caches.open(V).then(c=>c.addAll(['./',...A]))));
// skipWaiting は自動では呼ばない(10.3)。利用者が隠しメニューで「更新を適用」した時だけ。
self.addEventListener('message',e=>{if(e.data==='skip')self.skipWaiting();});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(x=>x!==V).map(x=>caches.delete(x))))));
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET'||new URL(r.url).origin!==location.origin)return;
  e.respondWith(caches.match(r,{ignoreSearch:true}).then(h=>h||(r.mode==='navigate'?caches.match('./'):fetch(r))));});
