import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import vm from 'node:vm';

const source = await readFile(new URL('../sw.js', import.meta.url), 'utf8');

function createHarness({ cacheNames = [], matchResult = null } = {}) {
  const handlers = new Map();
  const opened = [];
  const deleted = [];
  const matched = [];
  const added = [];
  const currentCache = {
    async addAll(entries) { added.push(...entries); },
    async match(request, options) {
      matched.push({ request, options });
      if (request === './') return { kind: 'app-shell' };
      return matchResult;
    }
  };
  const cacheStorage = {
    async open(name) { opened.push(name); return currentCache; },
    async keys() { return [...cacheNames]; },
    async delete(name) { deleted.push(name); return true; },
    async match() { throw new Error('Global caches.match must not be used'); }
  };
  const self = {
    clients: { async claim() {} },
    addEventListener(type, callback) { handlers.set(type, callback); },
    skipWaiting() { self.didSkipWaiting = true; }
  };
  const context = {
    self,
    caches: cacheStorage,
    location: { origin: 'https://example.test' },
    URL,
    fetch: async request => ({ kind: 'network', request }),
    Promise
  };
  vm.runInNewContext(source, context, { filename: 'sw.js' });
  return { handlers, opened, deleted, matched, added, self };
}

test('install pre-caches the app shell and its release assets', async () => {
  const h = createHarness();
  let pending;
  h.handlers.get('install')({ waitUntil(value) { pending = value; } });
  await pending;
  assert.equal(h.opened[0], 'vivantqr-kg-bc919941');
  assert.ok(h.added.includes('./'));
  assert.ok(h.added.includes('assets/index-bc919941.js'));
  assert.ok(h.added.includes('assets/index-c6bc1b01.css'));
  assert.ok(h.added.includes('icon-192.png'));
});

test('activation removes only obsolete VIVANTQR caches and its known legacy cache', async () => {
  const h = createHarness({ cacheNames: [
    'vivantqr-old-build', 'vivantqr-kg-bc919941', 'kg-bc919941',
    'another-app-cache', 'workbox-precache-v2'
  ] });
  let pending;
  h.handlers.get('activate')({ waitUntil(value) { pending = value; } });
  await pending;
  assert.deepEqual(h.deleted.sort(), ['kg-bc919941', 'vivantqr-old-build'].sort());
});

test('fetch searches only the VIVANTQR cache', async () => {
  const h = createHarness({ matchResult: { kind: 'cached-app-response' } });
  let responsePromise;
  h.handlers.get('fetch')({
    request: { method: 'GET', url: 'https://example.test/VIVANTQR/assets/app.js', mode: 'no-cors' },
    respondWith(value) { responsePromise = value; }
  });
  assert.equal((await responsePromise).kind, 'cached-app-response');
  assert.equal(h.opened[0], 'vivantqr-kg-bc919941');
  assert.equal(h.matched.length, 1);
});

test('navigation falls back to the cached app shell', async () => {
  const h = createHarness();
  let responsePromise;
  h.handlers.get('fetch')({
    request: { method: 'GET', url: 'https://example.test/VIVANTQR/deep-link', mode: 'navigate' },
    respondWith(value) { responsePromise = value; }
  });
  assert.equal((await responsePromise).kind, 'app-shell');
  assert.equal(h.matched.length, 2);
});

test('non-GET and cross-origin requests are left untouched', () => {
  const h = createHarness();
  for (const request of [
    { method: 'POST', url: 'https://example.test/api', mode: 'cors' },
    { method: 'GET', url: 'https://other.test/resource.js', mode: 'no-cors' }
  ]) {
    let responded = false;
    h.handlers.get('fetch')({ request, respondWith() { responded = true; } });
    assert.equal(responded, false);
  }
});

test('skipWaiting remains explicitly user-triggered', () => {
  const h = createHarness();
  h.handlers.get('message')({ data: 'other', waitUntil() {} });
  assert.equal(h.self.didSkipWaiting, undefined);
  h.handlers.get('message')({ data: 'skip', waitUntil() {} });
  assert.equal(h.self.didSkipWaiting, true);
});
