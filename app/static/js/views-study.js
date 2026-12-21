// Home, courses, announcements, notifications and the account page.
import { ApiFail, del, get, logout, post, put, setCsrf, state, upload } from './api.js';
import { ago, pick, t } from './i18n.js';
import { announcementItem, assignmentItem, checkPdf, courseCounts, facts, go, isAdmin, isStudent, isTeacher, maxHint, pdfActions, tag, toForm } from './shared.js';
import { drafts } from './store.js';
import { back, block, busy, button, confirmBox, empty, formBox, h, heading, list, toast } from './ui.js';
import { editAssignment } from './views-work.js';

export async function home() {
  const data = await get('/dashboard');
  const names = { courses: 'statCourses', to_submit: 'statToSubmit', graded: 'statGraded', students: 'statStudents', to_grade: 'statToGrade', instructors: 'statInstructors', files: 'statFiles' };
  return [
    heading(t('hello', { name: pick(state.user, 'name') }), { sub: h('p', { class: 'muted' }, t(state.user.role)) }),
    h('dl', { class: 'figures' }, Object.entries(data.stats).map(([k, v]) => h('div', {}, h('dt', {}, t(names[k])), h('dd', { class: 'num' }, v)))),
    data.assignments && block(t(isStudent() ? 'dueSoon' : 'toGradeList'), list(data.assignments, (a) => assignmentItem(a), t(isStudent() ? 'noneDue' : 'noneToGrade'))),
    data.lectures && block(t('latestLectures'), list(data.lectures, (x) => h('li', {}, h('a', { class: 'rowlink row', href: `#/courses/${x.course_id}/lectures` },
      h('div', { class: 'grow' }, h('h3', { dir: 'auto' }, x.title), facts(x.code, t('weekN', { n: x.week }))), h('span', { class: 'muted small' }, ago(x.created_at)))), t('noLectures'))),
    block(t('latestNews'), list(data.announcements, (a) => announcementItem(a), t('noAnnouncements'))),
  ];
}

// ---------- courses ----------
async function editCourse(course, reload) {
  const { items } = await get('/instructors');
  formBox(t(course ? 'editCourse' : 'newCourse'), [
    { name: 'code', label: t('code'), required: true, value: course?.code, ltr: true },
    { name: 'title_ar', label: t('titleAr'), required: true, value: course?.title_ar },
    { name: 'title_en', label: t('titleEn'), required: true, value: course?.title_en },
    { name: 'instructor_id', label: t('teacher'), type: 'select', value: course?.instructor.id, options: items.map((u) => [u.id, pick(u, 'name')]) },
    { name: 'semester', label: t('semester'), value: course?.semester },
    { name: 'description', label: t('description'), type: 'textarea', value: course?.description },
    { name: 'active', label: t('activeCourse'), type: 'checkbox', value: course ? course.active : true },
  ], async (values) => {
    await (course ? put(`/courses/${course.id}`, values) : post('/courses', values));
    toast(t('saved'));
    reload();
  });
}

export async function courses(_, reload) {
  const { items } = await get('/courses');
  return [
    heading(t('courses'), { actions: isAdmin() && button(t('newCourse'), busy(() => editCourse(null, reload)), { kind: 'main', symbol: 'plus' }) }),
    items.length ? h('div', { class: 'courses' }, items.map((c) => h('a', { class: 'course', href: `#/courses/${c.id}/lectures` },
      h('span', { class: 'code ltr' }, c.code), h('h2', {}, pick(c, 'title')),
      h('span', { class: 'muted small' }, pick(c.instructor, 'name')), !c.active && h('span', {}, tag(t('hiddenCourse'), 'wait')), facts(courseCounts(c))))) : empty(t('noCourses')),
  ];
}

export async function course([id, tab = 'lectures'], reload) {
  const tabs = { lectures, assignments, announcements: courseNews, ...(isStudent() ? {} : { students }) };
  if (!tabs[tab]) throw new ApiFail('not_found');
  const [info, content] = await Promise.all([get(`/courses/${id}`), tabs[tab](id, reload)]);
  return [
    back('#/courses', t('courses')),
    heading(pick(info, 'title'), {
      above: h('span', { class: 'tag' }, info.code),
      sub: [facts(pick(info.instructor, 'name'), info.semester), h('p', { class: 'pre muted', dir: 'auto' }, info.description)],
      actions: isAdmin() && [
        button(t('edit'), busy(() => editCourse(info, reload)), { symbol: 'edit' }),
        button(t('remove'), () => confirmBox(t('remove'), t('confirmCourse'), async () => { await del(`/courses/${id}`); toast(t('deleted')); go('#/courses'); }), { kind: 'danger', symbol: 'trash' })],
    }),
    h('nav', { class: 'tabs', 'aria-label': pick(info, 'title') }, Object.keys(tabs).map((k) => h('a', { href: `#/courses/${id}/${k}`, 'aria-current': k === tab ? 'page' : null }, t(k)))),
    content,
  ];
}

function editLecture(courseId, lecture, reload) {
  formBox(t(lecture ? 'editLecture' : 'newLecture'), [
    { name: 'title', label: t('title'), required: true, value: lecture?.title },
    { name: 'week', label: t('week'), type: 'number', min: 1, max: 30, required: true, value: lecture?.week ?? 1 },
    { name: 'description', label: t('description'), type: 'textarea', rows: 3, value: lecture?.description },
    { name: 'file', label: t(lecture ? 'pdfReplace' : 'pdf'), type: 'file', accept: 'application/pdf,.pdf', required: !lecture, hint: maxHint() },
  ], async (values, progress) => {
    checkPdf(values.file, ApiFail);
    await upload(lecture ? 'PUT' : 'POST', lecture ? `/lectures/${lecture.id}` : `/courses/${courseId}/lectures`, toForm(values), progress);
    toast(t('saved'));
    reload();
  });
}
async function lectures(id, reload) {
  const { items } = await get(`/courses/${id}/lectures`);
  return [
    isTeacher() && h('p', { class: 'actions' }, button(t('newLecture'), () => editLecture(id, null, reload), { kind: 'main', symbol: 'plus' })),
    list(items, (x) => h('li', {},
      h('span', { class: 'tag' }, t('weekN', { n: x.week })), h('h3', { dir: 'auto' }, x.title),
      x.description && h('p', { class: 'muted pre', dir: 'auto' }, x.description),
      pdfActions(x.file),
      isTeacher() && h('div', { class: 'actions' },
        button(t('edit'), () => editLecture(id, x, reload), { symbol: 'edit', 'aria-label': `${t('edit')}: ${x.title}` }),
        button(t('remove'), () => confirmBox(t('remove'), t('confirmLecture'), async () => { await del(`/lectures/${x.id}`); toast(t('deleted')); reload(); }), { kind: 'danger', symbol: 'trash', 'aria-label': `${t('remove')}: ${x.title}` }))), t('noLectures')),
  ];
}
async function assignments(id) {
  const { items } = await get(`/courses/${id}/assignments`);
  return [
    isTeacher() && h('p', { class: 'actions' }, button(t('newAssignment'), () => editAssignment(id, null, (a) => go(`#/assignments/${a.id}`)), { kind: 'main', symbol: 'plus' })),
    list(items, (a) => assignmentItem(a, false), t('noAssignments')),
  ];
}
async function students(id, reload) {
  const { items } = await get(`/courses/${id}/students`);
  const enroll = () => formBox(t('enroll'), [{ name: 'numbers', label: t('uniNo'), type: 'textarea', rows: 3, required: true, hint: t('enrollHint') }], async (values) => {
    const result = await post(`/courses/${id}/students`, values);
    toast(t('enrolled', { n: result.added }));
    if (result.not_found.length) toast(t('notFound', { x: result.not_found.join('، ') }), true);
    reload();
  }, { save: t('add') });
  return [
    h('p', { class: 'actions' }, button(t('enroll'), enroll, { kind: 'main', symbol: 'plus' })),
    list(items, (u) => h('li', { class: 'row' }, h('div', { class: 'grow' }, h('h3', {}, pick(u, 'name')), h('span', { class: 'muted small num' }, u.university_no)),
      button(t('unenroll'), () => confirmBox(pick(u, 'name'), t('confirmUnenroll'), async () => { await del(`/courses/${id}/students/${u.id}`); toast(t('saved')); reload(); }, { label: t('unenroll') }), { kind: 'danger', 'aria-label': `${t('unenroll')}: ${pick(u, 'name')}` })), t('noStudents')),
  ];
}

// ---------- announcements ----------
function editAnnouncement(item, courseId, courseList, reload) {
  formBox(t(item ? 'editAnnouncement' : 'newAnnouncement'), [
    ...(courseList ? [{ name: 'course_id', label: t('course'), type: 'select', options: courseList.map((c) => [c.id, `${c.code} · ${pick(c, 'title')}`]) }] : []),
    { name: 'title', label: t('title'), required: true, value: item?.title },
    { name: 'body', label: t('bodyText'), type: 'textarea', required: true, value: item?.body },
  ], async (values) => {
    if (courseId) values.course_id = courseId;
    await (item ? put(`/announcements/${item.id}`, values) : post('/announcements', values));
    toast(t('saved'));
    reload();
  });
}
const newsActions = (reload) => (a) => a.mine && h('div', { class: 'actions' },
  button(t('edit'), () => editAnnouncement(a, null, null, reload), { symbol: 'edit', 'aria-label': `${t('edit')}: ${a.title}` }),
  button(t('remove'), () => confirmBox(t('remove'), t('confirmAnnouncement'), async () => { await del(`/announcements/${a.id}`); toast(t('deleted')); reload(); }), { kind: 'danger', symbol: 'trash', 'aria-label': `${t('remove')}: ${a.title}` }));

async function courseNews(id, reload) {
  const { items } = await get(`/announcements?course=${id}`);
  return [
    isTeacher() && h('p', { class: 'actions' }, button(t('newAnnouncement'), () => editAnnouncement(null, Number(id), null, reload), { kind: 'main', symbol: 'plus' })),
    list(items, (a) => announcementItem(a, newsActions(reload)), t('noAnnouncements')),
  ];
}
export async function announcements(_, reload) {
  const { items } = await get('/announcements');
  const create = async () => {
    const mine = isTeacher() ? (await get('/courses')).items : null;
    if (mine && !mine.length) toast(t('noCourses'), true); else editAnnouncement(null, null, mine, reload);
  };
  return [
    heading(t('announcements'), { actions: !isStudent() && button(t('newAnnouncement'), busy(create), { kind: 'main', symbol: 'plus' }) }),
    list(items, (a) => announcementItem(a, newsActions(reload)), t('noAnnouncements')),
  ];
}

// ---------- notifications ----------
export async function notifications(_, reload) {
  const { items, unread } = await get('/notifications');
  return [
    heading(t('notifications'), { actions: unread > 0 && button(t('markRead'), busy(async () => { await put('/notifications/read'); reload(); }), { symbol: 'check' }) }),
    list(items, (n) => h('li', { class: n.read ? 'row' : 'row unread' },
      h('a', { class: 'grow', href: n.link }, `${t(`n_${n.kind}`)}: `, h('bdi', {}, n.title)),
      h('span', { class: 'muted small' }, ago(n.created_at)),
      button(t('remove'), busy(async () => { await del(`/notifications/${n.id}`); reload(); }), { kind: 'danger', 'aria-label': `${t('remove')}: ${n.title}` })), t('noNotifications')),
  ];
}

// ---------- account ----------
export async function account() {
  const u = state.user;
  const change = () => formBox(t('changePassword'), [
    { name: 'current_password', label: t('currentPassword'), type: 'password', required: true, autocomplete: 'current-password' },
    { name: 'password', label: t('newPassword'), type: 'password', required: true, hint: t('passwordHint'), autocomplete: 'new-password' },
  ], async (values) => { setCsrf((await put('/me/password', values)).csrf); toast(t('passwordChanged')); });
  const leave = async () => {
    const finish = async () => { await logout(); location.hash = ''; location.reload(); };
    if ((await drafts.unsynced(u.id)).length) confirmBox(t('signOut'), t('unsyncedLogout'), finish, { label: t('signOut') });
    else await finish();
  };
  return [
    heading(t('account')),
    h('div', { class: 'panel' }, h('h2', {}, pick(u, 'name')), facts(t(u.role), u.university_no), h('p', { class: 'ltr' }, u.email)),
    h('p', { class: 'actions' }, button(t('changePassword'), change), button(t('signOut'), busy(leave), { kind: 'danger' })),
    h('p', { class: 'muted small' }, t('sharedPhone')),
  ];
}
