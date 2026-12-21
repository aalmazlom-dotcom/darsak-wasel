// IndexedDB on the phone: copies of pages already opened, and answers not yet submitted.
let opening;
function database() {
  opening ??= new Promise((resolve, reject) => {
    const request = indexedDB.open('darsak-wasel', 1);
    request.onupgradeneeded = () => {
      request.result.createObjectStore('pages');
      request.result.createObjectStore('drafts');
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  return opening;
}
async function run(store, mode, action) {
  try {
    const db = await database();
    return await new Promise((resolve, reject) => {
      const tx = db.transaction(store, mode);
      const request = action(tx.objectStore(store));
      tx.oncomplete = () => resolve(request?.result);
      tx.onerror = tx.onabort = () => reject(tx.error);
    });
  } catch (error) {
    console.warn('local storage unavailable', error); // the site still works online
    return undefined;
  }
}

export const pages = {
  get: (key) => run('pages', 'readonly', (s) => s.get(key)),
  put: (key, value) => run('pages', 'readwrite', (s) => s.put(value, key)),
  clear: () => run('pages', 'readwrite', (s) => s.clear()),
};
// A draft: { text, file (Blob or null), at, dirty: the platform does not have this text yet }
export const drafts = {
  get: (user, assignment) => run('drafts', 'readonly', (s) => s.get(`${user}:${assignment}`)),
  put: (user, assignment, value) => run('drafts', 'readwrite', (s) => s.put(value, `${user}:${assignment}`)),
  remove: (user, assignment) => run('drafts', 'readwrite', (s) => s.delete(`${user}:${assignment}`)),
  async unsynced(user) {
    const keys = (await run('drafts', 'readonly', (s) => s.getAllKeys())) || [];
    const mine = keys.filter((k) => k.startsWith(`${user}:`)).map((k) => k.split(':')[1]);
    const all = await Promise.all(mine.map(async (id) => ({ id, draft: await drafts.get(user, id) })));
    return all.filter((x) => x.draft?.dirty);
  },
};

// PDFs the student chose to keep. The service worker serves them when there is no connection.
const FILES = 'dw-files';
const url = (id) => `/api/v1/files/${id}`;
export const files = {
  supported: 'caches' in self,
  has: async (id) => files.supported && !!(await (await caches.open(FILES)).match(url(id), { ignoreVary: true })),
  async keep(id) {
    const response = await fetch(url(id));
    if (!response.ok) throw new Error('network');
    await (await caches.open(FILES)).put(url(id), response);
  },
  remove: async (id) => (await caches.open(FILES)).delete(url(id), { ignoreVary: true }),
  clear: () => (files.supported ? caches.delete(FILES) : null),
};
