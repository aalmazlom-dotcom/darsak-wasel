// Every visible text: [Arabic, English].
const T = {
  app: ['درسك واصل', 'Darsak Wasel'],
  tagline: ['محاضراتك وواجباتك معك، حتى عندما ينقطع الاتصال.', 'Your lectures and assignments stay with you, even when the connection drops.'],
  otherLang: ['English', 'العربية'],
  // sign-in
  signIn: ['تسجيل الدخول', 'Sign in'], signOut: ['تسجيل الخروج', 'Sign out'],
  email: ['البريد الجامعي', 'University e-mail'], password: ['كلمة المرور', 'Password'],
  // navigation
  home: ['الرئيسية', 'Home'], courses: ['المساقات', 'Courses'], grades: ['علاماتي', 'My grades'],
  announcements: ['الإعلانات', 'Announcements'], notifications: ['الإشعارات', 'Notifications'],
  navNews: ['الإعلانات', 'News'],
  account: ['حسابي', 'Account'], users: ['المستخدمون', 'Users'], system: ['النظام', 'System'], back: ['رجوع', 'Back'],
  // roles
  admin: ['مدير النظام', 'Administrator'], instructor: ['دكتور جامعي', 'Instructor'], student: ['طالب', 'Student'],
  allRoles: ['كل الأدوار', 'All roles'], role: ['الدور', 'Role'],
  // common actions
  save: ['حفظ', 'Save'], cancel: ['إلغاء', 'Cancel'], edit: ['تعديل', 'Edit'], remove: ['حذف', 'Delete'],
  add: ['إضافة', 'Add'], search: ['بحث بالاسم أو البريد أو الرقم', 'Search name, e-mail or number'], retry: ['إعادة المحاولة', 'Try again'],
  next: ['التالي', 'Next'], prev: ['السابق', 'Previous'], page: ['صفحة {n} من {m}', 'Page {n} of {m}'],
  saved: ['تم الحفظ', 'Saved'], deleted: ['تم الحذف', 'Deleted'], open: ['فتح', 'Open'], download: ['تحميل', 'Download'],
  title: ['العنوان', 'Title'], description: ['الوصف', 'Description'], optional: ['اختياري', 'optional'],
  uploading: ['جارٍ الرفع… {p}%', 'Uploading… {p}%'],
  // home
  hello: ['أهلاً، {name}', 'Hello, {name}'],
  statCourses: ['المساقات', 'Courses'], statToSubmit: ['واجبات للتسليم', 'To submit'], statGraded: ['واجبات مصححة', 'Graded'],
  statStudents: ['الطلاب', 'Students'], statToGrade: ['بانتظار التصحيح', 'Waiting for grading'], statInstructors: ['المدرّسون', 'Instructors'], statFiles: ['ملفات PDF', 'PDF files'],
  dueSoon: ['واجبات قادمة', 'Upcoming assignments'], toGradeList: ['واجبات بانتظار التصحيح', 'Assignments waiting for grading'],
  latestLectures: ['أحدث المحاضرات', 'Latest lectures'], latestNews: ['آخر الإعلانات', 'Latest announcements'],
  noneDue: ['لا توجد واجبات بانتظارك الآن.', 'Nothing to submit right now.'], noneToGrade: ['صححت كل ما وصلك.', 'You have graded everything you received.'],
  // courses
  noCourses: ['لا توجد مساقات بعد.', 'No courses yet.'], newCourse: ['مساق جديد', 'New course'], editCourse: ['تعديل المساق', 'Edit course'],
  code: ['رمز المساق', 'Course code'], titleAr: ['الاسم بالعربية', 'Arabic name'], titleEn: ['الاسم بالإنجليزية', 'English name'],
  semester: ['العام أو الفصل', 'Year or semester'], teacher: ['مدرّس المساق', 'Course instructor'], activeCourse: ['ظاهر للطلاب', 'Visible to students'], hiddenCourse: ['مخفي عن الطلاب', 'Hidden from students'],
  nLectures: ['{n} محاضرات', '{n} lectures'], nAssignments: ['{n} واجبات', '{n} assignments'], nStudents: ['{n} طلاب', '{n} students'],
  confirmCourse: ['سيُحذف المساق مع محاضراته وواجباته وتسليمات الطلاب وعلاماتهم نهائياً.', 'The course, its lectures, assignments, submissions and grades will be deleted permanently.'],
  // lectures
  lectures: ['المحاضرات', 'Lectures'], newLecture: ['محاضرة جديدة', 'New lecture'], editLecture: ['تعديل المحاضرة', 'Edit lecture'],
  week: ['الأسبوع', 'Week'], weekN: ['الأسبوع {n}', 'Week {n}'], noLectures: ['لم تُرفع محاضرات بعد.', 'No lectures uploaded yet.'],
  pdf: ['ملف PDF', 'PDF file'], pdfReplace: ['استبدال ملف PDF', 'Replace the PDF'], maxSize: ['PDF فقط، حتى {n} ميغابايت', 'PDF only, up to {n} MB'],
  keepOffline: ['حفظ دون إنترنت', 'Save offline'], kept: ['محفوظ على الجهاز', 'Saved on device'], keepDone: ['حُفظ الملف على جهازك', 'File saved on your device'], keepRemoved: ['أُزيل الملف من جهازك', 'File removed from your device'],
  confirmLecture: ['ستُحذف المحاضرة وملفها نهائياً.', 'The lecture and its file will be deleted permanently.'],
  notKept: ['هذا الملف غير محفوظ على جهازك، ويحتاج فتحه إلى الإنترنت.', 'This file is not saved on your device; opening it needs the internet.'],
  // assignments
  assignments: ['الواجبات', 'Assignments'], newAssignment: ['واجب جديد', 'New assignment'], editAssignment: ['تعديل الواجب', 'Edit assignment'],
  instructions: ['نص الواجب', 'Instructions'], due: ['موعد التسليم', 'Due date'], dueAt: ['التسليم: {d}', 'Due: {d}'], maxGrade: ['العلامة الكاملة', 'Maximum grade'],
  allowLate: ['السماح بالتسليم المتأخر', 'Allow late submissions'], lateAllowed: ['يُقبل التسليم المتأخر', 'Late work accepted'], attachment: ['ملف مرفق', 'Attachment'], removeAttachment: ['إزالة الملف المرفق', 'Remove the attachment'],
  noAssignments: ['لا توجد واجبات بعد.', 'No assignments yet.'], outOf: ['من {n}', 'out of {n}'],
  confirmAssignment: ['سيُحذف الواجب مع تسليمات الطلاب وعلاماتهم نهائياً.', 'The assignment, its submissions and grades will be deleted permanently.'],
  stNone: ['لم يُسلَّم', 'Not submitted'], stDraft: ['مسودة', 'Draft'], stSubmitted: ['تم التسليم', 'Submitted'], stGraded: ['مصحح', 'Graded'], stClosed: ['انتهى الموعد', 'Closed'], stLate: ['متأخر', 'Late'],
  nToGrade: ['{n} بانتظار التصحيح', '{n} to grade'], allGraded: ['لا شيء للتصحيح', 'Nothing to grade'],
  // answering
  myAnswer: ['حلّي', 'My answer'], answerHere: ['اكتب حلك هنا', 'Write your answer here'], orPdf: ['أو أرفق الحل بصيغة PDF', 'Or attach your answer as a PDF'],
  removeFile: ['إزالة الملف', 'Remove file'], submit: ['تسليم الواجب', 'Submit assignment'], resubmit: ['تسليم نسخة معدّلة', 'Submit changes'],
  discard: ['حذف المسودة', 'Discard draft'], confirmDiscard: ['ستُحذف المسودة من جهازك ومن المنصة.', 'The draft will be deleted from your device and from the platform.'],
  confirmSubmit: ['يمكنك تعديل الحل وإعادة تسليمه حتى يحين الموعد أو يصححه الدكتور.', 'You can change and resubmit it until the due date or until it is graded.'],
  submitted: ['سُلّم الواجب', 'Assignment submitted'], submittedAt: ['سُلّم في {d}', 'Submitted on {d}'],
  draftHint: ['يُحفظ ما تكتبه تلقائياً على جهازك.', 'What you write is saved on your device automatically.'],
  draftLocal: ['محفوظ على جهازك، ويُزامَن عند عودة الاتصال.', 'Saved on your device. It will sync when the connection returns.'],
  draftSynced: ['محفوظ على جهازك وعلى المنصة.', 'Saved on your device and on the platform.'],
  draftFile: ['الملف المختار محفوظ على هذا الجهاز فقط حتى تسلّم الواجب.', 'The chosen file stays on this device only until you submit.'],
  submitOffline: ['لا يوجد اتصال. حُفظ حلك على جهازك؛ سلّمه عند عودة الإنترنت.', 'No connection. Your answer is saved on this device; submit it when you are back online.'],
  draftsSynced: ['تمت مزامنة المسودات المحفوظة', 'Saved drafts have been synced'],
  closedNote: ['انتهى موعد التسليم ولم يعد التعديل متاحاً.', 'The due date has passed, so changes are no longer possible.'],
  feedback: ['ملاحظات الدكتور', 'Instructor feedback'], noFeedback: ['لا توجد ملاحظات.', 'No feedback.'],
  // grading
  submissions: ['تسليمات الطلاب', 'Student submissions'], noStudents: ['لا يوجد طلاب مسجلون في المساق.', 'No students are enrolled in this course.'],
  grade: ['العلامة', 'Grade'], saveGrade: ['حفظ العلامة', 'Save grade'], gradeSaved: ['حُفظت العلامة ووصل إشعار للطالب', 'Grade saved and the student was notified'],
  noGrades: ['لم تُصحح أي واجبات بعد.', 'Nothing has been graded yet.'], onlyTeacher: ['تسليمات الطلاب وعلاماتهم متاحة لمدرّس المساق فقط.', 'Submissions and grades are available only to the course instructor.'],
  // announcements & notifications
  newAnnouncement: ['إعلان جديد', 'New announcement'], editAnnouncement: ['تعديل الإعلان', 'Edit announcement'], bodyText: ['نص الإعلان', 'Text'], wholeUni: ['لكل الجامعة', 'Whole university'],
  noAnnouncements: ['لا توجد إعلانات.', 'No announcements.'], confirmAnnouncement: ['سيُحذف الإعلان نهائياً.', 'The announcement will be deleted permanently.'], course: ['المساق', 'Course'],
  noNotifications: ['لا توجد إشعارات.', 'No notifications.'], markRead: ['تعليم الكل كمقروء', 'Mark all as read'],
  n_new_lecture: ['محاضرة جديدة', 'New lecture'], n_new_assignment: ['واجب جديد', 'New assignment'], n_new_submission: ['وصل تسليم جديد', 'New submission'], n_graded: ['صُحّح واجبك', 'Your work was graded'], n_announcement: ['إعلان', 'Announcement'],
  // users
  newUser: ['مستخدم جديد', 'New user'], editUser: ['تعديل المستخدم', 'Edit user'], uniNo: ['الرقم الجامعي', 'University number'], activeUser: ['الحساب فعّال', 'Account active'], disabled: ['موقوف', 'Disabled'],
  newPassword: ['كلمة المرور الجديدة', 'New password'], passwordHint: ['8 أحرف على الأقل، تجمع بين الحروف والأرقام', 'At least 8 characters, with letters and digits'], leaveBlank: ['اتركها فارغة للإبقاء على الحالية', 'Leave empty to keep the current one'],
  confirmUser: ['سيُحذف الحساب نهائياً.', 'The account will be deleted permanently.'], noUsers: ['لا توجد نتائج.', 'No results.'], lastLogin: ['آخر دخول: {d}', 'Last sign-in: {d}'], never: ['لم يدخل بعد', 'Never signed in'],
  students: ['الطلاب', 'Students'], enroll: ['تسجيل طلاب', 'Enrol students'], enrollHint: ['اكتب الأرقام الجامعية، وافصل بينها بمسافة أو فاصلة', 'Enter university numbers separated by spaces or commas'], enrolled: ['سُجّل {n}', '{n} enrolled'], notFound: ['أرقام غير موجودة: {x}', 'Unknown numbers: {x}'], unenroll: ['إزالة من المساق', 'Remove from course'], confirmUnenroll: ['لن يتمكن الطالب من فتح المساق. تبقى تسليماته وعلاماته محفوظة.', 'The student will lose access to the course. Submissions and grades are kept.'],
  // account
  changePassword: ['تغيير كلمة المرور', 'Change password'], currentPassword: ['كلمة المرور الحالية', 'Current password'], passwordChanged: ['تغيّرت كلمة المرور، وسُجّل الخروج من الأجهزة الأخرى', 'Password changed; other devices were signed out'],
  sharedPhone: ['سجّل الخروج إذا كان الجهاز مشتركاً: تُحذف منه الصفحات والملفات المحفوظة.', 'Sign out if you share this device: saved pages and files are removed from it.'],
  unsyncedLogout: ['لديك مسودات لم تصل إلى المنصة بعد. ستبقى على هذا الجهاز لحسابك وتجدها عند دخولك مرة أخرى.', 'Some drafts have not reached the platform yet. They stay on this device for your account until you sign in again.'],
  // system
  storage: ['مساحة قاعدة البيانات', 'Database storage'], usedOf: ['{a} من {b}', '{a} of {b}'], failedLogins: ['محاولات دخول فاشلة خلال 24 ساعة', 'Failed sign-ins in 24 hours'], lastBackup: ['آخر نسخة احتياطية', 'Last backup'], noBackup: ['لم تُنزَّل نسخة بعد', 'None downloaded yet'],
  dbExpiry: ['قاعدة بيانات Render المجانية تنتهي بعد 30 يوماً، أي في {d} تقريباً. نزّل نسخة احتياطية قبل ذلك وانقلها إلى قاعدة دائمة (الخطوات في README).', 'The free Render database expires after 30 days, around {d}. Download a backup before then and move to a permanent database (steps in the README).'],
  backup: ['النسخ الاحتياطي', 'Backup'], backupHint: ['ملف واحد فيه كل البيانات وملفات PDF. احفظه في مكان آمن لأنه يحتوي العلامات والحسابات.', 'One file with all data and PDFs. Keep it somewhere safe: it contains grades and accounts.'],
  makeBackup: ['تنزيل نسخة احتياطية', 'Download backup'], restore: ['استعادة نسخة', 'Restore backup'], restoreHint: ['تحل النسخة محل جميع البيانات الحالية، ثم يُطلب من الجميع تسجيل الدخول.', 'The backup replaces all current data, then everyone must sign in again.'], backupFile: ['ملف النسخة (ZIP)', 'Backup file (ZIP)'], yourPassword: ['كلمة مرورك للتأكيد', 'Your password, to confirm'], restored: ['استُعيدت النسخة. سجّل الدخول من جديد.', 'Backup restored. Please sign in again.'],
  auditLog: ['سجل العمليات', 'Activity log'], filesUsed: ['{n} ملفات، {s}', '{n} files, {s}'],
  // connection
  offline: ['لا يوجد اتصال. تظهر لك آخر نسخة محفوظة.', 'You are offline. This is the last saved copy.'], waking: ['الخادم يستيقظ، قد يستغرق ذلك دقيقة…', 'The server is waking up; this can take a minute…'], updated: ['وصلت نسخة أحدث من المنصة', 'A newer version is available'],
  loadFailed: ['تعذّر فتح الصفحة لعدم وجود اتصال ولا نسخة محفوظة منها.', 'This page needs a connection; there is no saved copy of it.'],
  // error codes sent by the server
  e_network: ['لا يوجد اتصال بالخادم. لم يُحفظ التغيير، حاول مرة أخرى.', 'The server cannot be reached. The change was not saved; try again.'],
  e_invalid_credentials: ['البريد أو كلمة المرور غير صحيحة.', 'Wrong e-mail or password.'], e_too_many_attempts: ['محاولات كثيرة. انتظر 15 دقيقة ثم حاول.', 'Too many attempts. Wait 15 minutes and try again.'],
  e_login_required: ['انتهت الجلسة. سجّل الدخول من جديد.', 'Your session ended. Please sign in again.'], e_forbidden: ['لا تملك صلاحية لهذه العملية.', 'You do not have permission for this.'], e_not_found: ['العنصر غير موجود أو غير متاح لك.', 'This item does not exist or is not available to you.'],
  e_required_field: ['هذا الحقل مطلوب.', 'This field is required.'], e_invalid_field: ['القيمة غير صحيحة.', 'This value is not valid.'], e_too_long: ['النص أطول من المسموح.', 'This text is too long.'], e_invalid_date: ['التاريخ غير صحيح.', 'This date is not valid.'], e_due_in_past: ['اختر موعداً في المستقبل.', 'Choose a date in the future.'],
  e_weak_password: ['اختر 8 أحرف على الأقل تجمع بين الحروف والأرقام.', 'Use at least 8 characters with letters and digits.'], e_wrong_password: ['كلمة المرور غير صحيحة.', 'Wrong password.'],
  e_not_a_pdf: ['هذا الملف ليس PDF صالحاً.', 'This file is not a valid PDF.'], e_unsafe_pdf: ['رُفض الملف لأنه يحتوي أوامر تنفيذية. صدّره PDF عادياً ثم أعد رفعه.', 'The file was rejected because it contains active content. Export it as a plain PDF and upload again.'], e_file_too_large: ['حجم الملف أكبر من المسموح.', 'The file is too large.'],
  e_deadline_passed: ['انتهى موعد التسليم.', 'The due date has passed.'], e_already_graded: ['صُحّح الواجب ولا يمكن تعديله.', 'This work is graded and can no longer change.'], e_already_submitted: ['سبق تسليم هذا الواجب.', 'This assignment is already submitted.'], e_empty_answer: ['اكتب حلاً أو أرفق ملف PDF.', 'Write an answer or attach a PDF.'],
  e_invalid_grade: ['اكتب علامة بين صفر والعلامة الكاملة.', 'Enter a grade between zero and the maximum.'], e_not_submitted: ['لم يسلّم الطالب بعد.', 'The student has not submitted yet.'], e_max_below_grades: ['توجد علامات أعلى من هذه القيمة.', 'Some grades are already higher than this.'],
  e_duplicate_user: ['البريد أو الرقم الجامعي مستخدم من قبل.', 'This e-mail or university number is already in use.'], e_duplicate_course: ['رمز المساق مستخدم من قبل.', 'This course code is already in use.'], e_cannot_change_self: ['لا يمكنك إيقاف حسابك أو حذفه.', 'You cannot disable or delete your own account.'], e_user_has_records: ['للحساب مساقات أو تسليمات. أوقف الحساب بدلاً من حذفه.', 'This account has courses or submissions. Disable it instead of deleting it.'],
  e_invalid_backup: ['ملف النسخة غير صالح. لم تتغير البيانات.', 'The backup file is not valid. Nothing was changed.'], e_other: ['حدث خطأ غير متوقع. حاول مرة أخرى.', 'Something went wrong. Please try again.'],
};

export let lang = 'ar';
try { lang = localStorage.getItem('dw-lang') === 'en' ? 'en' : 'ar'; } catch { /* private mode */ }

export function setLang(value) {
  lang = value;
  try { localStorage.setItem('dw-lang', value); } catch { /* private mode */ }
  applyLang();
}
export function applyLang() {
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === 'ar' ? 'rtl' : 'ltr';
}
export function t(key, values = {}) {
  const pair = T[key];
  if (!pair) return key;
  return pair[lang === 'ar' ? 0 : 1].replace(/\{(\w+)\}/g, (_, name) => values[name] ?? '');
}
export const has = (key) => key in T;
export const errorText = (code) => t(has(`e_${code}`) ? `e_${code}` : 'e_other');

// "1 lectures" reads badly, so counts get proper forms in both languages.
const NOUNS = {
  nLectures: [['محاضرة واحدة', 'محاضرتان', 'محاضرات', 'محاضرة'], ['lecture', 'lectures']],
  nAssignments: [['واجب واحد', 'واجبان', 'واجبات', 'واجباً'], ['assignment', 'assignments']],
  nStudents: [['طالب واحد', 'طالبان', 'طلاب', 'طالباً'], ['student', 'students']],
};
export function count(key, n) {
  const [ar, en] = NOUNS[key];
  if (lang === 'en') return `${n} ${n === 1 ? en[0] : en[1]}`;
  if (n === 1) return ar[0];
  if (n === 2) return ar[1];
  const rest = n % 100;
  return `${n} ${n === 0 || (rest >= 3 && rest <= 10) ? ar[2] : ar[3]}`;
}

const locale = () => (lang === 'ar' ? 'ar-EG-u-nu-latn' : 'en-GB');
export const pick = (item, field) => item[`${field}_${lang}`] || item[`${field}_ar`];
export const dateTime = (iso) => new Intl.DateTimeFormat(locale(), { weekday: 'short', day: 'numeric', month: 'long', hour: 'numeric', minute: '2-digit' }).format(new Date(iso));
export const dateOnly = (iso) => new Intl.DateTimeFormat(locale(), { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date(iso));
export function ago(iso) {
  const seconds = (new Date(iso) - Date.now()) / 1000;
  const format = new Intl.RelativeTimeFormat(locale(), { numeric: 'auto' });
  for (const [unit, size] of [['day', 86400], ['hour', 3600], ['minute', 60]])
    if (Math.abs(seconds) >= size) return format.format(Math.trunc(seconds / size), unit);
  return format.format(0, 'minute');
}
export function size(bytes) {
  const mb = bytes / 1048576;
  const [value, unit] = mb >= 1 ? [mb.toFixed(mb < 10 ? 1 : 0), lang === 'ar' ? 'م.ب' : 'MB'] : [Math.max(1, Math.round(bytes / 1024)), lang === 'ar' ? 'ك.ب' : 'KB'];
  return `${value} ${unit}`;
}
