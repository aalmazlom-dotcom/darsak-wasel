// Entry point: sign-in page, page frame and navigation (#/courses/3/lectures ...).
import { events, get, login, start, state } from './api.js';
import { applyLang, errorText, lang, setLang, t } from './i18n.js';
import { isAdmin, isStudent } from './shared.js';
import { button, h, icon, toast } from './ui.js';
import * as admin from './views-admin.js';
import * as study from './views-study.js';
import * as work from './views-work.js';

const root = document.getElementById('app');
const ROUTES = {
  '': study.home, courses: ([id, tab], reload) => (id ? study.course([id, tab], reload) : study.courses([], reload)),
  assignments: work.assignment, grades: work.grades, announcements: study.announcements, notifications: study.notifications,
  account: study.account, users: admin.users, system: admin.system,
};
let main = null, bell, net, waking = false;

const langButton = () => button(t('otherLang'), () => { setLang(lang === 'ar' ? 'en' : 'ar'); show(); }, { lang: lang === 'ar' ? 'en' : 'ar' });
const footer = () => h('footer', { class: 'foot' },
  h('p', { class: 'ltr', lang: 'en' }, 'Designed & Developed by Eng. Ali Al-Mazloum'),
  h('p', { class: 'ltr', lang: 'en' }, `© ${new Date().getFullYear()} Darsak Wasel. All rights reserved.`));

function showLogin() {
  main = null;
  const email = h('input', { type: 'email', id: 'email', name: 'email', autocomplete: 'username', dir: 'ltr', required: true });
  const password = h('input', { type: 'password', id: 'password', name: 'password', autocomplete: 'current-password', dir: 'ltr', required: true });
  const message = h('p', { class: 'err', role: 'alert', hidden: true });
  const submit = h('button', { class: 'btn main' }, t('signIn'));
  net = h('div', { class: 'net', role: 'status', hidden: true });
  const form = h('form', { class: 'f', novalidate: true },
    h('label', { class: 'fl' }, h('span', {}, t('email')), email), h('label', { class: 'fl' }, h('span', {}, t('password')), password), message, submit);
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    message.hidden = true;
    submit.disabled = true;
    try {
      await login(email.value.trim(), password.value);
      show();
    } catch (error) {
      message.textContent = error.code === 'network' ? t('loadFailed') : errorText(error.code);
      if (error.code === 'required_field') message.textContent = errorText('invalid_credentials');
      message.hidden = false;
      submit.disabled = false;
    }
  });
  root.className = '';
  root.replaceChildren(h('div', { class: 'login' },
    h('div', { class: 'art' }, h('h1', {}, t('app'), h('span', { lang: lang === 'ar' ? 'en' : 'ar' }, lang === 'ar' ? 'Darsak Wasel' : 'درسك واصل')), h('p', {}, t('tagline'))),
    h('div', { class: 'side' }, h('div', { class: 'box' }, h('div', { class: 'head' }, h('h2', { class: 'grow' }, t('signIn')), langButton()), net, form), footer())));
}

function showFrame() {
  const links = [['', 'home'], ['courses', 'book'], ...(isStudent() ? [['grades', 'star']] : []), ...(isAdmin() ? [['users', 'users'], ['system', 'gear']] : []), ['announcements', 'horn'], ['account', 'user']];
  bell = h('a', { class: 'btn icon bell', href: '#/notifications', 'aria-label': t('notifications') }, icon('bell'));
  net = h('div', { class: 'net', role: 'status', hidden: true });
  main = h('main', { id: 'main', tabindex: -1 });
  root.className = 'shell';
  root.replaceChildren(
    h('header', { class: 'top' }, h('a', { class: 'brand', href: '#/' }, h('img', { src: '/static/img/logo.svg', alt: '', width: 34, height: 34 }), t('app')), langButton(), bell),
    net,
    h('nav', { class: 'nav', 'aria-label': t('app') }, links.map(([path, symbol]) => h('a', { href: `#/${path}`, 'data-path': path }, icon(symbol), h('span', {}, t(path === 'announcements' ? 'navNews' : path || 'home'))))),
    main, footer());
  paintNet();
}

let turn = 0;
async function route({ keepScroll = false } = {}) {
  if (!state.user) { showLogin(); return; }
  if (!main) showFrame();
  const mine = ++turn; // ignore a slow page if the visitor already moved on
  const [name = '', ...params] = location.hash.replace(/^#\/?/, '').split('/').map(decodeURIComponent);
  document.querySelectorAll('.nav a').forEach((a) => {
    const current = a.dataset.path === (name === 'assignments' ? 'courses' : name);
    if (current) a.setAttribute('aria-current', 'page'); else a.removeAttribute('aria-current');
  });
  const view = Object.hasOwn(ROUTES, name) ? ROUTES[name] : study.home;
  if (!keepScroll) main.setAttribute('aria-busy', 'true');
  let content;
  try {
    content = await view(params, () => route({ keepScroll: true }));
  } catch (error) {
    if (!state.user) return;
    if (!error.code) console.error(error);
    content = [h('p', { class: 'note bad' }, error.code === 'network' ? t('loadFailed') : errorText(error.code)), h('p', { class: 'actions' }, button(t('retry'), () => route(), { kind: 'main' }))];
  }
  if (mine !== turn || !main) return;
  main.replaceChildren(...[content].flat(3).filter(Boolean));
  main.removeAttribute('aria-busy');
  document.title = `${main.querySelector('h1')?.textContent || t('app')} | ${t('app')}`;
  if (!keepScroll) { scrollTo(0, 0); main.focus({ preventScroll: true }); }
  refreshBell();
}

async function refreshBell() {
  if (!state.user || state.offline || document.hidden) return;
  try {
    const { unread } = await get('/notifications/unread');
    bell?.querySelector('b')?.remove();
    if (unread) bell?.append(h('b', {}, unread > 99 ? '99+' : unread));
  } catch { /* the next page tries again */ }
}
function paintNet() {
  if (!net) return;
  const text = waking ? t('waking') : state.offline ? t('offline') : '';
  net.hidden = !text;
  net.replaceChildren(icon('cloud'), text);
}
function show() {
  main = null;
  applyLang();
  route();
}

events.addEventListener('net', paintNet);
events.addEventListener('waking', (e) => { waking = e.detail; paintNet(); });
events.addEventListener('drafts-synced', () => toast(t('draftsSynced')));
events.addEventListener('signed-out', () => { if (main) { toast(t('e_login_required'), true); showLogin(); } });
addEventListener('hashchange', () => { document.querySelectorAll('dialog').forEach((d) => d.close()); route(); });
addEventListener('online', () => {
  // Refresh the page, unless the visitor is in the middle of writing.
  if (state.user && !document.querySelector('#answer, dialog, .work')) setTimeout(() => route({ keepScroll: true }), 500);
});
setInterval(refreshBell, 180000);

applyLang();
await start();
show();
if ('serviceWorker' in navigator) navigator.serviceWorker.register('/sw.js').catch(() => {});
