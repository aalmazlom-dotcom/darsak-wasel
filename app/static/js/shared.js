// Pieces used by several pages.
import { state } from './api.js';
import { ago, count, dateTime, pick, size, t } from './i18n.js';
import { files } from './store.js';
import { button, busy, h, icon, toast } from './ui.js';

export const isStudent = () => state.user.role === 'student';
export const isTeacher = () => state.user.role === 'instructor';
export const isAdmin = () => state.user.role === 'admin';
export const go = (hash) => { location.hash = hash; };
export const tag = (text, kind = '') => h('span', { class: `tag ${kind}` }, text);
export const facts = (...items) => h('div', { class: 'facts' }, items.flat().filter(Boolean).map((x) => h('span', {}, x)));

// Open / download / keep a PDF on the device.
export function pdfActions(file, { keep = true } = {}) {
  if (!file) return null;
  const url = `/api/v1/files/${file.id}`;
  const guard = async (event) => {
    if (!state.offline && navigator.onLine) return;
    const href = event.currentTarget.href;
    event.preventDefault();
    if (await files.has(file.id)) window.open(href, '_blank', 'noopener'); else toast(t('notKept'), true);
  };
  const box = h('div', { class: 'actions' },
    h('a', { class: 'btn', href: url, target: '_blank', rel: 'noopener', onclick: guard, 'aria-label': `${t('open')}: ${file.name}` }, icon('pdf'), t('open')),
    h('a', { class: 'btn', href: `${url}?download=1`, download: file.name, onclick: guard, 'aria-label': `${t('download')}: ${file.name}` }, icon('down'), `${t('download')} · ${size(file.size)}`));
  if (keep && files.supported) {
    const toggle = button(t('keepOffline'), busy(async () => {
      const kept = await files.has(file.id);
      if (kept) await files.remove(file.id);
      else await files.keep(file.id).catch(() => toast(t('notKept'), true));
      const nowKept = await files.has(file.id);
      if (nowKept !== kept) toast(t(nowKept ? 'keepDone' : 'keepRemoved'));
      paint(nowKept);
    }), { symbol: 'phone' });
    const paint = (kept) => {
      toggle.replaceChildren(icon(kept ? 'check' : 'phone'), t(kept ? 'kept' : 'keepOffline'));
      toggle.setAttribute('aria-pressed', kept);
    };
    files.has(file.id).then(paint);
    box.append(toggle);
  }
  return box;
}

export function statusTag(a) {
  if (a.my_status === 'graded') return tag(`${a.my_grade} ${t('outOf', { n: a.max_grade })}`, 'ok');
  if (a.my_status === 'submitted') return tag(t('stSubmitted'), 'ok');
  if (!a.open) return tag(t('stClosed'), 'bad');
  if (a.my_status === 'draft') return tag(t('stDraft'), 'wait');
  return tag(t('stNone'), 'wait');
}
export const toGradeTag = (a) => (a.to_grade ? tag(t('nToGrade', { n: a.to_grade }), 'wait') : tag(t('allGraded')));

export const assignmentItem = (a, showCourse = true) => h('li', {}, h('a', { class: 'rowlink row', href: `#/assignments/${a.id}` },
  h('div', { class: 'grow' }, h('h3', { dir: 'auto' }, a.title),
    facts(showCourse && pick(a.course, 'title'), dateTime(a.due_at), new Date(a.due_at) > Date.now() && ago(a.due_at))),
  isStudent() ? statusTag(a) : isTeacher() ? toGradeTag(a) : null));

export const announcementItem = (a, actions) => h('li', {}, h('div', { class: 'row' },
  h('h3', { class: 'grow', dir: 'auto' }, a.title), tag(a.course ? a.course.code : t('wholeUni'))),
  h('p', { class: 'pre', dir: 'auto' }, a.body),
  h('div', { class: 'row' }, h('span', { class: 'muted small grow' }, [a.author && pick(a.author, 'name'), ago(a.created_at)].filter(Boolean).join(' · ')), actions?.(a)));

export const courseCounts = (c) => [count('nLectures', c.lectures), count('nAssignments', c.assignments), !isStudent() && count('nStudents', c.students)];

// Object -> FormData, for forms that carry a PDF.
export function toForm(values) {
  const form = new FormData();
  for (const [key, value] of Object.entries(values)) if (value !== null && value !== undefined) form.append(key, value);
  return form;
}
export function checkPdf(file, ApiFail) {
  if (!file) return;
  if (!/\.pdf$/i.test(file.name)) throw new ApiFail('not_a_pdf', 'file');
  if (file.size > state.maxPdf) throw new ApiFail('file_too_large', 'file');
}
export const maxHint = () => t('maxSize', { n: Math.round(state.maxPdf / 1048576) });
