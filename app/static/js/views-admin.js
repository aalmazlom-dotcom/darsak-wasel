// Administrator pages: users and system.
import { del, downloadPost, get, post, put, state, upload } from './api.js';
import { ago, dateOnly, dateTime, pick, size, t } from './i18n.js';
import { facts, tag, toForm } from './shared.js';
import { block, busy, button, confirmBox, formBox, h, heading, list, toast } from './ui.js';

function editUser(user, reload) {
  formBox(t(user ? 'editUser' : 'newUser'), [
    ...(user ? [] : [{ name: 'role', label: t('role'), type: 'select', value: 'student', options: ['student', 'instructor', 'admin'].map((r) => [r, t(r)]) }]),
    { name: 'name_ar', label: t('titleAr'), required: true, value: user?.name_ar },
    { name: 'name_en', label: t('titleEn'), required: true, value: user?.name_en },
    { name: 'email', label: t('email'), type: 'email', required: true, ltr: true, value: user?.email },
    { name: 'university_no', label: t('uniNo'), required: true, ltr: true, value: user?.university_no },
    { name: 'password', label: t(user ? 'newPassword' : 'password'), type: 'password', required: !user, hint: user ? t('leaveBlank') : t('passwordHint'), autocomplete: 'new-password' },
    ...(user ? [{ name: 'active', label: t('activeUser'), type: 'checkbox', value: user.active }] : []),
  ], async (values) => {
    await (user ? put(`/users/${user.id}`, values) : post('/users', values));
    toast(t('saved'));
    reload();
  });
}

const filter = { q: '', role: '', page: 1 };
export async function users() {
  const results = h('div', {});
  const load = async () => {
    const data = await get(`/users?${new URLSearchParams(filter)}`);
    const last = Math.max(1, Math.ceil(data.total / data.page_size));
    const turn = (step) => busy(async () => { filter.page += step; await load(); });
    results.replaceChildren(
      list(data.items, (u) => h('li', { class: 'row' },
        h('div', { class: 'grow' }, h('h3', {}, pick(u, 'name')), h('span', { class: 'muted small ltr' }, u.email),
          facts(u.university_no, u.last_login_at ? t('lastLogin', { d: ago(u.last_login_at) }) : t('never'))),
        tag(t(u.role)), !u.active && tag(t('disabled'), 'bad'),
        h('div', { class: 'actions' },
          button(t('edit'), () => editUser(u, load), { symbol: 'edit', 'aria-label': `${t('edit')}: ${pick(u, 'name')}` }),
          u.id !== state.user.id && button(t('remove'), () => confirmBox(pick(u, 'name'), t('confirmUser'), async () => { await del(`/users/${u.id}`); toast(t('deleted')); load(); }), { kind: 'danger', symbol: 'trash', 'aria-label': `${t('remove')}: ${pick(u, 'name')}` }))), t('noUsers')),
      last > 1 ? h('p', { class: 'actions row' }, button(t('prev'), turn(-1), { disabled: data.page <= 1 }), t('page', { n: data.page, m: last }), button(t('next'), turn(1), { disabled: data.page >= last })) : '');
  };
  let timer;
  const search = h('input', { type: 'search', placeholder: t('search'), 'aria-label': t('search'), value: filter.q, oninput: (e) => { filter.q = e.target.value; filter.page = 1; clearTimeout(timer); timer = setTimeout(() => load().catch(() => {}), 350); } });
  const role = h('select', { 'aria-label': t('role'), onchange: (e) => { filter.role = e.target.value; filter.page = 1; load().catch(() => {}); } },
    [['', t('allRoles')], ...['student', 'instructor', 'admin'].map((r) => [r, t(r)])].map(([v, label]) => h('option', { value: v }, label)));
  role.value = filter.role;
  await load();
  return [heading(t('users'), { actions: button(t('newUser'), () => editUser(null, load), { kind: 'main', symbol: 'plus' }) }), h('div', { class: 'filters' }, search, role), results];
}

export async function system(_, reload) {
  const [s, log] = await Promise.all([get('/admin/system'), get('/admin/audit')]);
  const password = { name: 'password', label: t('yourPassword'), type: 'password', required: true, autocomplete: 'current-password' };
  const makeBackup = () => formBox(t('makeBackup'), [password], async (values) => { await downloadPost('/admin/backup', values); toast(t('saved')); reload(); }, { save: t('download') });
  const restore = () => formBox(t('restore'), [
    { name: 'file', label: t('backupFile'), type: 'file', accept: '.zip,application/zip', required: true, hint: t('restoreHint') }, password,
  ], async (values, progress) => { await upload('POST', '/admin/restore', toForm(values), progress); toast(t('restored')); setTimeout(() => { location.hash = ''; location.reload(); }, 1500); }, { save: t('restore') });
  const meter = h('progress', { class: 'meter', max: s.database_limit, value: s.database_bytes, 'aria-label': t('storage') });
  const fact = (label, value) => h('li', { class: 'row' }, h('span', { class: 'grow' }, label), h('strong', { class: 'num' }, value));
  return [
    heading(t('system')),
    s.free_database_expires_at && h('p', { class: 'note block' }, t('dbExpiry', { d: dateOnly(s.free_database_expires_at) })),
    h('div', { class: 'panel' }, h('h2', {}, t('storage')), meter, facts(t('usedOf', { a: size(s.database_bytes), b: size(s.database_limit) }), t('filesUsed', { n: s.files, s: size(s.files_bytes) }))),
    h('ul', { class: 'list' }, fact(t('failedLogins'), s.failed_logins_24h), fact(t('lastBackup'), s.last_backup_at ? dateTime(s.last_backup_at) : t('noBackup'))),
    h('div', { class: 'panel after' }, h('h2', {}, t('backup')), h('p', { class: 'muted' }, t('backupHint')),
      h('div', { class: 'actions' }, button(t('makeBackup'), makeBackup, { kind: 'main', symbol: 'down' }), button(t('restore'), restore, { kind: 'danger' }))),
    block(t('auditLog'), list(log.items, (r) => h('li', { class: 'row small' },
      h('span', { class: 'grow' }, h('strong', { class: 'ltr' }, r.action), ' ', h('bdi', {}, r.detail), h('br'), h('span', { class: 'muted ltr' }, `${r.user || '—'}  ${r.ip}`)),
      h('span', { class: 'muted' }, dateTime(r.created_at))), '—')),
  ];
}
