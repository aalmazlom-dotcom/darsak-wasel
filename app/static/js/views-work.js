// Assignments: writing and submitting an answer (student), grading (instructor), grades.
import { ApiFail, del, get, put, state, syncDraft, upload } from './api.js';
import { ago, dateTime, pick, t } from './i18n.js';
import { checkPdf, facts, go, isStudent, isTeacher, maxHint, pdfActions, tag, toForm } from './shared.js';
import { drafts } from './store.js';
import { back, block, busy, button, confirmBox, fail, formBox, h, heading, icon, list, toast } from './ui.js';

const localInput = (date) => new Date(date.getTime() - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16);

export function editAssignment(courseId, a, done) {
  const inAWeek = new Date(Date.now() + 7 * 86400000);
  inAWeek.setHours(22, 0, 0, 0);
  formBox(t(a ? 'editAssignment' : 'newAssignment'), [
    { name: 'title', label: t('title'), required: true, value: a?.title },
    { name: 'instructions', label: t('instructions'), type: 'textarea', value: a?.instructions },
    { name: 'due_at', label: t('due'), type: 'datetime-local', required: true, ltr: true, value: localInput(a ? new Date(a.due_at) : inAWeek) },
    { name: 'max_grade', label: t('maxGrade'), type: 'number', min: 1, max: 1000, required: true, value: a?.max_grade ?? 10 },
    { name: 'allow_late', label: t('allowLate'), type: 'checkbox', value: a?.allow_late },
    { name: 'file', label: t('attachment'), type: 'file', accept: 'application/pdf,.pdf', hint: maxHint() },
    ...(a?.file ? [{ name: 'remove_file', label: `${t('removeAttachment')}: ${a.file.name}`, type: 'checkbox' }] : []),
  ], async (values, progress) => {
    checkPdf(values.file, ApiFail);
    const due = new Date(values.due_at);
    if (Number.isNaN(due.getTime())) throw new ApiFail('invalid_date', 'due_at');
    values.due_at = due.toISOString();
    const result = await upload(a ? 'PUT' : 'POST', a ? `/assignments/${a.id}` : `/courses/${courseId}/assignments`, toForm(values), progress);
    toast(t('saved'));
    done(result);
  });
}

export async function assignment([id], reload) {
  const a = await get(`/assignments/${id}`);
  const parts = [
    back(`#/courses/${a.course.id}/assignments`, pick(a.course, 'title')),
    heading(a.title, {
      sub: facts(t('dueAt', { d: dateTime(a.due_at) }), new Date(a.due_at) > Date.now() && ago(a.due_at), `${t('maxGrade')}: ${a.max_grade}`, a.allow_late && t('lateAllowed')),
      actions: isTeacher() && [
        button(t('edit'), () => editAssignment(a.course.id, a, reload), { symbol: 'edit' }),
        button(t('remove'), () => confirmBox(t('remove'), t('confirmAssignment'), async () => { await del(`/assignments/${id}`); toast(t('deleted')); go(`#/courses/${a.course.id}/assignments`); }), { kind: 'danger', symbol: 'trash' })],
    }),
    (a.instructions || a.file) && h('div', { class: 'panel' }, h('h2', {}, t('instructions')), h('p', { class: 'pre', dir: 'auto' }, a.instructions), pdfActions(a.file)),
  ];
  if (isStudent()) parts.push(await answerArea(a, reload));
  else if (isTeacher()) parts.push(await gradingArea(a, reload));
  else parts.push(h('p', { class: 'note' }, t('onlyTeacher')));
  return parts;
}

// ---------- student ----------
const answerView = (s) => h('div', { class: 'panel' }, h('h2', {}, t('myAnswer')),
  facts(t('submittedAt', { d: dateTime(s.submitted_at) }), s.late && tag(t('stLate'), 'bad')),
  s.answer_text && h('p', { class: 'pre', dir: 'auto' }, s.answer_text), pdfActions(s.file, { keep: false }));

async function answerArea(a, reload) {
  const s = a.submission;
  if (s?.status === 'graded') {
    return [
      h('div', { class: 'panel' }, h('h2', {}, t('grade')), h('p', { class: 'mark num' }, s.grade, ' ', h('span', { class: 'muted small' }, t('outOf', { n: a.max_grade }))),
        h('h3', {}, t('feedback')), h('p', { class: 'pre', dir: 'auto' }, s.feedback || t('noFeedback'))),
      answerView(s)];
  }
  if (!a.open) return [h('p', { class: 'note bad' }, t('closedNote')), s?.status === 'submitted' && h('div', { class: 'block' }, answerView(s))];

  const user = state.user.id;
  const sent = s?.status === 'submitted';
  const local = await drafts.get(user, a.id);
  // The phone's copy wins while it holds changes the platform has not received.
  const useLocal = local && (local.dirty || local.file || sent);
  const draft = useLocal ? { ...local } : { text: s?.answer_text || '', file: null, at: 0, dirty: false };
  let removeServerFile = false;

  const text = h('textarea', { class: 'answer', id: 'answer', dir: 'auto', maxlength: 50000, value: draft.text });
  const status = h('p', { class: 'hint', role: 'status' }, t('draftHint'));
  const picker = h('input', { type: 'file', id: 'answer-file', accept: 'application/pdf,.pdf' });
  const chosen = h('div', {});
  const progress = h('p', { class: 'muted', hidden: true });

  const paintFile = () => {
    chosen.replaceChildren();
    if (draft.file) chosen.append(h('div', { class: 'row' }, h('strong', { class: 'grow' }, icon('pdf'), ' ', draft.file.name), button(t('removeFile'), () => { draft.file = null; picker.value = ''; keep(); paintFile(); })), h('p', { class: 'hint' }, t('draftFile')));
    else if (s?.file && !removeServerFile) chosen.append(h('div', { class: 'row' }, h('strong', { class: 'grow' }, icon('pdf'), ' ', s.file.name), button(t('removeFile'), () => { removeServerFile = true; paintFile(); })), pdfActions(s.file, { keep: false }));
  };
  const keep = () => drafts.put(user, a.id, { ...draft });
  let localTimer, serverTimer;
  const sync = async () => {
    if (sent) return; // after submitting, changes are sent only with the submit button
    const ok = await syncDraft(a.id);
    const now = await drafts.get(user, a.id);
    if (now) draft.dirty = now.dirty;
    status.textContent = t(ok && !draft.dirty ? 'draftSynced' : 'draftLocal');
  };
  const store = async () => { clearTimeout(localTimer); await keep(); };
  text.addEventListener('input', () => {
    Object.assign(draft, { text: text.value, at: Date.now(), dirty: true });
    clearTimeout(localTimer); clearTimeout(serverTimer);
    localTimer = setTimeout(async () => { await store(); status.textContent = t('draftLocal'); }, 250);
    serverTimer = setTimeout(sync, 2500);
  });
  // Leaving the page or switching apps saves at once.
  document.addEventListener('visibilitychange', function leave() {
    if (!text.isConnected) document.removeEventListener('visibilitychange', leave);
    else if (document.hidden && draft.dirty) store();
  });
  picker.addEventListener('change', () => {
    const file = picker.files[0];
    if (!file) return;
    try { checkPdf(file, ApiFail); } catch (error) { fail(error); picker.value = ''; return; }
    Object.assign(draft, { file, at: Date.now() });
    keep(); paintFile();
  });

  const send = busy(async () => {
    draft.text = text.value;
    if (!draft.text.trim() && !draft.file && !(s?.file && !removeServerFile)) throw new ApiFail('empty_answer');
    clearTimeout(serverTimer);
    await store();
    if (!navigator.onLine) { toast(t('submitOffline'), true); return; }
    confirmBox(t(sent ? 'resubmit' : 'submit'), t('confirmSubmit'), async () => {
      try {
        await upload('POST', `/assignments/${a.id}/submission`, toForm({ answer_text: draft.text, file: draft.file, remove_file: removeServerFile || null }),
          (p) => { progress.hidden = false; progress.textContent = t('uploading', { p }); });
      } catch (error) {
        progress.hidden = true;
        if (error.code === 'network') { toast(t('submitOffline'), true); return; }
        throw error;
      }
      await drafts.remove(user, a.id);
      toast(t('submitted'));
      reload();
    }, { label: t(sent ? 'resubmit' : 'submit'), danger: false });
  });
  const discard = () => confirmBox(t('discard'), t('confirmDiscard'), async () => {
    clearTimeout(localTimer); clearTimeout(serverTimer);
    if (!sent) await del(`/assignments/${a.id}/draft`);
    await drafts.remove(user, a.id);
    toast(t('deleted'));
    reload();
  });

  const discardButton = button(t('discard'), discard, { kind: 'danger', hidden: sent ? !useLocal : !s && !local });
  const allowDiscard = () => { discardButton.hidden = false; };
  text.addEventListener('input', allowDiscard);
  picker.addEventListener('change', allowDiscard);

  paintFile();
  if (draft.dirty && !sent) sync();
  return h('div', { class: 'panel' },
    h('h2', {}, t('myAnswer')),
    sent && h('p', { class: 'note ok' }, t('submittedAt', { d: dateTime(s.submitted_at) })),
    h('label', { class: 'fl', for: 'answer' }, t('answerHere')), text, status,
    h('label', { class: 'fl', for: 'answer-file' }, t('orPdf'), h('span', { class: 'hint' }, ` (${maxHint()})`)), picker, chosen, progress,
    h('div', { class: 'actions' }, button(t(sent ? 'resubmit' : 'submit'), send, { kind: 'main', symbol: 'send' }), discardButton));
}

// ---------- instructor ----------
async function gradingArea(a, reload) {
  const { items } = await get(`/assignments/${a.id}/submissions`);
  const order = { submitted: 0, graded: 1 };
  items.sort((x, y) => (order[x.submission?.status] ?? 2) - (order[y.submission?.status] ?? 2));
  return block(t('submissions'), list(items, ({ student, submission: s }) => {
    const name = pick(student, 'name');
    const head = h('div', { class: 'row' }, h('div', { class: 'grow' }, h('h3', {}, name), h('span', { class: 'muted small num' }, student.university_no)),
      s?.late && tag(t('stLate'), 'bad'),
      !s ? tag(t('stNone')) : s.status === 'graded' ? tag(`${s.grade} ${t('outOf', { n: a.max_grade })}`, 'ok') : tag(t('stSubmitted'), 'wait'));
    if (!s) return h('li', {}, head);
    const mark = h('input', { type: 'number', min: 0, max: a.max_grade, step: '0.25', inputmode: 'decimal', value: s.grade ?? '' });
    const feedback = h('textarea', { rows: 3, dir: 'auto', value: s.feedback });
    const form = h('form', { class: 'f', novalidate: true },
      h('label', { class: 'fl' }, h('span', {}, `${t('grade')} (${t('outOf', { n: a.max_grade })})`), mark),
      h('label', { class: 'fl' }, h('span', {}, t('feedback')), feedback),
      h('button', { class: 'btn main', 'aria-label': `${t('saveGrade')}: ${name}` }, t('saveGrade')));
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      const save = form.querySelector('button');
      save.disabled = true;
      try {
        await put(`/submissions/${s.id}/grade`, { grade: mark.value, feedback: feedback.value });
        toast(t('gradeSaved'));
        reload();
      } catch (error) { fail(error); } finally { save.disabled = false; }
    });
    return h('li', { class: 'work' }, head, facts(t('submittedAt', { d: dateTime(s.submitted_at) })),
      s.answer_text && h('p', { class: 'pre', dir: 'auto' }, s.answer_text), pdfActions(s.file, { keep: false }), form);
  }, t('noStudents')));
}

export async function grades() {
  const { items } = await get('/grades');
  return [heading(t('grades')), list(items, (g) => h('li', {}, h('a', { class: 'rowlink row', href: `#/assignments/${g.id}` },
    h('div', { class: 'grow' }, h('h3', { dir: 'auto' }, g.title), facts(pick(g.course, 'title'), dateTime(g.graded_at))),
    h('span', { class: 'mark num' }, g.grade, ' ', h('span', { class: 'muted small' }, t('outOf', { n: g.max_grade }))))), t('noGrades'))];
}
