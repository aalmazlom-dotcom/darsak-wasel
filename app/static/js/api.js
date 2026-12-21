// The only module that talks to the server.
import { drafts, files, pages } from './store.js';

const BASE = '/api/v1';
let csrf = '';
export const state = { user: null, maxPdf: 10485760, offline: false };
export const events = new EventTarget();
const emit = (name, detail) => events.dispatchEvent(new CustomEvent(name, { detail }));

export class ApiFail extends Error {
  constructor(code, field = null, status = 0) { super(code); Object.assign(this, { code, field, status }); }
}
function setOffline(value) {
  if (state.offline !== value) { state.offline = value; emit('net'); }
}

async function call(method, path, body, again = true) {
  // The free server sleeps when unused: tell the visitor instead of looking frozen.
  const slow = setTimeout(() => emit('waking', true), 4000);
  const headers = { Accept: 'application/json' };
  if (method !== 'GET') headers['X-CSRF-Token'] = csrf;
  if (body && !(body instanceof FormData)) { headers['Content-Type'] = 'application/json'; body = JSON.stringify(body); }
  let response, data;
  try {
    response = await fetch(BASE + path, { method, headers, body, credentials: 'same-origin', signal: AbortSignal.timeout?.(method === 'GET' ? 90000 : 180000) });
    data = await response.json(); // a proxy error page is not JSON, so it counts as "no connection"
  } catch {
    setOffline(true);
    throw new ApiFail('network');
  } finally {
    clearTimeout(slow);
    emit('waking', false);
  }
  setOffline(false);
  return check(response.status, data, () => again && call(method, path, body instanceof FormData || !body ? body : JSON.parse(body), false));
}

async function check(status, data, repeat) {
  if (status >= 200 && status < 300) return data;
  if (data.error === 'csrf_failed') { // new session on the server: fetch a new token and repeat once
    await loadSession();
    if (!state.user) { emit('signed-out'); throw new ApiFail('login_required', null, 401); }
    const result = repeat();
    if (result) return result;
  }
  if (data.error === 'login_required') { state.user = null; emit('signed-out'); }
  throw new ApiFail(data.error, data.field, status);
}

export const setCsrf = (token) => { csrf = token; };
function setSession(data) {
  csrf = data.csrf;
  state.user = data.user;
  state.maxPdf = data.max_pdf_bytes || state.maxPdf;
}
async function loadSession() {
  const data = await call('GET', '/session');
  setSession(data);
  if (data.user) await pages.put('session', { user: data.user });
  return data.user;
}

// Start: show the saved account at once, then confirm it with the server.
export async function start() {
  const saved = await pages.get('session');
  if (saved) {
    state.user = saved.user;
    loadSession().then((user) => (user ? syncDrafts() : emit('signed-out')), () => {});
    return;
  }
  await loadSession().catch(() => {});
}

export async function login(email, password) {
  if (!csrf) await loadSession();
  const send = () => call('POST', '/session', { email, password }, false);
  let data;
  try { data = await send(); } catch (error) {
    if (error.code !== 'login_required') throw error;
    data = await send(); // the token had expired while the form was open
  }
  await pages.clear();
  setSession(data);
  await pages.put('session', { user: data.user });
  syncDrafts();
}
export async function logout() {
  try { csrf = (await call('DELETE', '/session')).csrf; } catch (error) {
    if (error.code !== 'login_required') throw error; // already signed out on the server
  }
  state.user = null;
  await Promise.all([pages.clear(), files.clear()]);
}

// Reading: network first; with no connection the last copy on this device is used.
export async function get(path) {
  const key = `${state.user?.id}:${path}`;
  try {
    const data = await call('GET', path);
    pages.put(key, data);
    return data;
  } catch (error) {
    if (error.code !== 'network') throw error;
    const copy = await pages.get(key);
    if (copy) return copy;
    throw error;
  }
}
export const post = (path, body) => call('POST', path, body);
export const put = (path, body) => call('PUT', path, body);
export const del = (path) => call('DELETE', path);

// Sending files, with progress for slow connections.
export function upload(method, path, form, onProgress, again = true) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open(method, BASE + path);
    xhr.setRequestHeader('X-CSRF-Token', csrf);
    xhr.upload.onprogress = (e) => e.lengthComputable && onProgress?.(Math.round((e.loaded / e.total) * 100));
    xhr.onerror = () => { setOffline(true); reject(new ApiFail('network')); };
    xhr.onload = () => {
      let data;
      try { data = JSON.parse(xhr.responseText); } catch { reject(new ApiFail(xhr.status === 413 ? 'file_too_large' : 'network')); return; }
      setOffline(false);
      check(xhr.status, data, () => again && upload(method, path, form, onProgress, false)).then(resolve, reject);
    };
    xhr.send(form);
  });
}
export async function downloadPost(path, body) {
  const response = await fetch(BASE + path, { method: 'POST', headers: { 'Content-Type': 'application/json', 'X-CSRF-Token': csrf }, body: JSON.stringify(body) })
    .catch(() => { throw new ApiFail('network'); });
  if (!response.ok) { const data = await response.json().catch(() => ({ error: 'other' })); throw new ApiFail(data.error, data.field, response.status); }
  const name = /filename=([^;]+)/.exec(response.headers.get('Content-Disposition'))?.[1] || 'backup.zip';
  const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(await response.blob()), download: name });
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}

// ---------- drafts ----------
export async function syncDraft(assignment) {
  const user = state.user?.id;
  const draft = user && (await drafts.get(user, assignment));
  if (!draft?.dirty) return true;
  try {
    await put(`/assignments/${assignment}/draft`, { answer_text: draft.text });
  } catch (error) {
    if (error.code === 'network') return false;
    if (error.code !== 'already_submitted' && error.code !== 'not_found') return false;
    // Submitted earlier: the text stays on the device as an unsent change.
  }
  const latest = await drafts.get(user, assignment);
  if (latest && latest.at === draft.at) await drafts.put(user, assignment, { ...latest, dirty: false });
  return true;
}
let syncing = false;
export async function syncDrafts() {
  if (syncing || !state.user) return;
  syncing = true;
  try {
    const waiting = await drafts.unsynced(state.user.id);
    let sent = 0;
    for (const { id } of waiting) if (await syncDraft(id)) sent += 1;
    if (sent) emit('drafts-synced');
  } finally { syncing = false; }
}
addEventListener('online', () => loadSession().then((user) => user && syncDrafts(), () => {}));
addEventListener('offline', () => setOffline(true));
