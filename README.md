# درسك واصل | Darsak Wasel

منصة تعليمية جامعية خفيفة تساعد طلاب الجامعات في غزة على متابعة محاضراتهم وواجباتهم رغم ضعف الإنترنت وانقطاع الكهرباء.

*A lightweight university learning platform that keeps working on weak or interrupted connections. Flask REST API, PostgreSQL, plain HTML/CSS/JavaScript, Docker, deployed on Render.*

**Designed & Developed by Eng. Ali Al-Mazloum**

---

## 1. النشر على Render

**قبل البدء:** يسمح Render بقاعدة بيانات مجانية واحدة لكل حساب. إذا أنشأت واحدة سابقاً فاحذفها أولاً.

1. فكّ ضغط الملف، ثم أنشئ مستودعاً جديداً على GitHub وارفع **محتويات** المجلد (يجب أن يظهر `render.yaml` في الصفحة الأولى للمستودع، لا داخل مجلد).
2. افتح <https://dashboard.render.com> وسجّل الدخول بحساب GitHub.
3. اختر **New ← Blueprint**، ثم اختر المستودع.
4. يطلب Render قيمتين تختارهما بنفسك (8 أحرف على الأقل، حروف وأرقام):
   - `ADMIN_PASSWORD`: كلمة مرور المدير.
   - `DEMO_PASSWORD`: كلمة مرور حسابات الدكتور والطالب التجريبية.
5. اضغط **Apply** وانتظر حتى تصبح الحالة **Live**. الرابط العام يظهر أعلى صفحة الخدمة: `https://darsak-wasel-xxxx.onrender.com`

تُنشأ الجداول والبيانات التجريبية تلقائياً عند أول تشغيل.

<details>
<summary>إذا طلب Render بطاقة دفع في خطوة Blueprint</summary>

خطة `render.yaml` مجانية بالكامل، لكن بعض المستخدمين أبلغوا عن ظهور هذا الطلب. الطريق اليدوي المجاني:

1. **New ← Postgres**: المنطقة Frankfurt، الإصدار 16، الخطة **Free**. انسخ **Internal Database URL**.
2. **New ← Web Service**: اختر المستودع، اللغة **Docker**، المنطقة Frankfurt، الخطة **Free**.
3. أضف المتغيرات: `APP_ENV=production` و`DATABASE_URL` (الرابط المنسوخ) و`SECRET_KEY` (زر Generate) و`ADMIN_PASSWORD` و`DEMO_PASSWORD`.
4. اجعل Health Check Path يساوي `/healthz` ثم انشر.
</details>

### الحسابات التجريبية

| الدور | البريد | كلمة المرور |
|---|---|---|
| مدير النظام | `admin@darsak.example` | قيمة `ADMIN_PASSWORD` |
| دكتور جامعي | `doctor@darsak.example` | قيمة `DEMO_PASSWORD` |
| طالب | `student@darsak.example` | قيمة `DEMO_PASSWORD` |

توجد أيضاً حسابات `instructor2` و`instructor3` ومن `student2` إلى `student12`. كلمات المرور غير مكتوبة في الكود عمداً، لأن المستودع قد يكون عاماً. أرسلها للدكتورة برسالة خاصة.

---

## 2. قيود الخطة المجانية (مهم)

| القيد | أثره | ما الذي يعالجه |
|---|---|---|
| قاعدة بيانات Render المجانية **تنتهي بعد 30 يوماً** من إنشائها، ثم تُحذف بعد مهلة 14 يوماً | يتوقف الموقع وتضيع البيانات | انقلها إلى قاعدة دائمة (القسم 3) |
| تنام الخدمة بعد 15 دقيقة دون زيارات | أول فتح يستغرق نحو دقيقة | افتح الرابط قبل العرض بدقيقتين |
| سعة قاعدة البيانات 1 غيغابايت | تشمل ملفات PDF | صفحة **النظام** تعرض المساحة المستخدمة |
| القرص المحلي مؤقت | تُمحى الملفات عند كل إعادة تشغيل | ملفات PDF محفوظة داخل PostgreSQL لا على القرص |
| لا نسخ احتياطي لقاعدة Render المجانية | لا يمكن الاسترجاع من Render | نسخ تلقائي يومي عبر GitHub Actions (القسم 4) |
| 750 ساعة تشغيل مجانية شهرياً لكل حساب | تكفي خدمة واحدة | — |

**لا يستخدم المشروع أي خدمة مدفوعة.** يصبح الدفع مطلوباً فقط إذا اخترت بنفسك ترقية قاعدة Render، أو منع نوم الخدمة، أو جدولة نسخ احتياطي على Render.

## 3. جعل البيانات دائمة ومجانية (اختياري، 5 دقائق)

تقدم [Neon](https://neon.com) قاعدة PostgreSQL مجانية بلا مدة انتهاء ولا بطاقة دفع، بسعة 1 غيغابايت.

1. من صفحة **النظام** في المنصة: **تنزيل نسخة احتياطية**.
2. أنشئ مشروعاً في Neon (منطقة Frankfurt) وانسخ رابط الاتصال `postgresql://...`.
3. في Render: خدمة `darsak-wasel` ← **Environment** ← أضف `EXTERNAL_DATABASE_URL` بقيمة الرابط، ثم احفظ وأعد النشر.
4. ادخل بحساب المدير ← **النظام** ← **استعادة نسخة** واختر الملف.

إذا أردت بيانات دائمة من اليوم الأول، فنفّذ الخطوتين 2 و3 بعد النشر مباشرة.

## 4. النسخ الاحتياطي والمراقبة

### نسخ تلقائي يومي (Automatic backup)

الملف `.github/workflows/backup.yml` يعمل كل يوم الساعة 01:37 UTC على خوادم GitHub:

1. ينسخ قاعدة البيانات السحابية كاملة، ومعها ملفات PDF.
2. يستعيد النسخة في قاعدة مؤقتة ويتحقق من سلامة كل ملف PDF.
3. يشفّرها (AES-256) ويحفظها **دون تاريخ انتهاء** في صفحة **Releases**.
4. يعرض تقرير الاستخدام، ويفشل عمداً إذا امتلأت 80% من المساحة المجانية ليصل تنبيه بالبريد.

يحتاج إلى سرّين في **Settings ← Secrets and variables ← Actions**:

- `BACKUP_DATABASE_URL`: رابط قاعدة البيانات في Neon.
- `BACKUP_PASSPHRASE`: كلمة تشفير طويلة (20 حرفاً فأكثر). ضياعها يعني تعذّر فتح النسخ.

لاستعادة نسخة تلقائية:

```bash
gpg --output backup.dump --decrypt darsak-wasel-2026-12-21.dump.gpg
pg_restore --clean --if-exists --no-owner --dbname "postgresql://..." backup.dump
```

في المستودعات العامة قد يوقف GitHub الجدولة بعد 60 يوماً دون أي تعديل، ويمكن إعادة تفعيلها من صفحة Actions.

### نسخ يدوي ومراقبة

- **نسخة احتياطية:** ملف ZIP واحد فيه كل الجداول وملفات PDF. نزّله أسبوعياً، واحفظه في مكان خاص لأنه يحتوي العلامات وكلمات المرور المشفّرة.
- **الاستعادة:** تتم في عملية واحدة؛ إما أن تنجح كاملة أو لا يتغير شيء.
- **المراقبة:** يفحص Render المسار `/healthz` (الموقع وقاعدة البيانات)، وتظهر الأخطاء في تبويب **Logs**. وتعرض صفحة **النظام** المساحة ومحاولات الدخول الفاشلة وسجل العمليات وموعد انتهاء القاعدة المجانية.

## 5. التكلفة وتنبيه الميزانية (Budget Alert)

التكلفة الشهرية الحالية: **0$**، دون بطاقة دفع. طبقات التنبيه:

1. **GitHub Budget:** من <https://github.com/settings/billing> ← **Budgets and alerts** ← **New budget**، مع تفعيل **Stop usage when budget limit is reached** و**Receive budget threshold alerts**. يصل بريد عند 75% و90% و100%.
2. **تنبيه الاستخدام اليومي:** يفشل ملف `backup.yml` عند امتلاء 80% من مساحة Neon المجانية، فيرسل GitHub بريداً.
3. **Render وNeon:** دون بطاقة دفع تتوقف الخدمة عند تجاوز الحد المجاني ولا تُخصم مبالغ. لا توفر Render تنبيه ميزانية عاماً، وتنبيهات الإنفاق في Neon للخطط المدفوعة فقط.

لوحات الاستخدام: Render ← **Billing**، وNeon ← صفحة المشروع، وصفحة **النظام** داخل المنصة.

## 6. الحماية

| الخطر | الحماية | المكان |
|---|---|---|
| كلمات المرور | scrypt مع salt، و5 محاولات خاطئة ثم انتظار 15 دقيقة | `app/security.py` |
| الصلاحيات (RBAC) | فحص الدور وملكية العنصر في كل طلب؛ المدير نفسه لا يفتح حلول الطلاب ولا يغيّر العلامات | `require`, `app/services.py` |
| ملفات PDF | لا رابط عاماً للملف؛ يُفحص الإذن عند كل فتح، ويُفحص المحتوى عند الرفع | `app/api/files.py` |
| SQL Injection | استعلامات SQLAlchemy بمعاملات منفصلة | كل الخادم |
| XSS | النص يُعرض نصاً فقط، مع Content-Security-Policy بلا سكربت مضمّن | `static/js/ui.js` |
| CSRF | رمز سري لكل جلسة مع SameSite | `check_csrf` |
| HTTPS | شهادة Render، وتحويل تلقائي، وHSTS، وكوكي Secure وHttpOnly | `app/security.py` |
| الأسرار | متغيرات بيئة فقط، ويرفض الخادم العمل دون `SECRET_KEY` قوي | `app/config.py` |

نتائج الاختبارات المنفذة: [`docs/TEST_RESULTS.md`](docs/TEST_RESULTS.md)

## 7. العمل دون إنترنت

- تفتح المنصة فوراً من الهاتف بعد أول زيارة، وتعرض آخر نسخة من كل صفحة فُتحت سابقاً.
- زر **حفظ دون إنترنت** يحفظ ملف المحاضرة على الجهاز.
- يُحفظ حل الواجب أثناء الكتابة، ثم يُزامَن نصه عند عودة الاتصال والمنصة مفتوحة. التسليم النهائي يحتاج إلى الضغط على زر التسليم مع وجود إنترنت.

## 8. REST API

المسار الأساسي `/api/v1`. كل طلب POST وPUT وDELETE يحتاج إلى ترويسة `X-CSRF-Token` من `GET /session`.

| المورد | GET | POST | PUT | DELETE |
|---|---|---|---|---|
| `/session` | الحساب الحالي | دخول | | خروج |
| `/users` ، `/users/{id}` | قائمة | إضافة | تعديل | حذف |
| `/courses` ، `/courses/{id}` | قائمة / مساق | إضافة | تعديل | حذف |
| `/courses/{id}/students` ، `…/{student}` | الطلاب | تسجيل | | إزالة |
| `/courses/{id}/lectures` ، `/lectures/{id}` | قائمة | رفع | تعديل | حذف |
| `/courses/{id}/assignments` ، `/assignments/{id}` | قائمة / واجب | إنشاء | تعديل | حذف |
| `/assignments/{id}/draft` | | | حفظ مسودة | حذف |
| `/assignments/{id}/submission` ، `…/submissions` | تسليمات الطلاب | تسليم | | |
| `/submissions/{id}/grade` ، `/grades` | علاماتي | | تصحيح | |
| `/announcements` ، `/announcements/{id}` | قائمة | نشر | تعديل | حذف |
| `/notifications` ، `/notifications/{id}` | قائمة | | تعليم كمقروء | حذف |
| `/files/{id}` | فتح أو تحميل PDF | | | |
| `/admin/system` ، `/admin/audit` ، `/admin/backup` ، `/admin/restore` | مراقبة | نسخ / استعادة | | |

## 9. التشغيل على جهازك

يحتاج إلى Python 3.13 وPostgreSQL.

```bash
python -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt

# القيم مشروحة في .env.example
export APP_ENV=development SECRET_KEY=any-random-text-longer-than-32-characters
export DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/darsak_wasel
export ADMIN_PASSWORD=choose-one-1 DEMO_PASSWORD=choose-one-2

python manage.py init
flask --app wsgi run --port 8000     # http://localhost:8000
```

في Windows PowerShell اكتب `$env:APP_ENV="development"` بدلاً من `export`، وهكذا لكل متغير.

الاختبارات (على قاعدة **فارغة** مستقلة لأنها تمسح محتواها):

```bash
TEST_DATABASE_URL=postgresql://USER:PASSWORD@localhost:5432/empty_test_db python -m pytest tests
```

## 10. بنية المشروع

```
app/            الخادم: models (الجداول)، security، services، backup، api/ (نقاط REST)
app/static/     الواجهة: css، js، fonts، img
app/templates/  صفحة HTML الوحيدة
seed/           البيانات التجريبية وملفات PDF للمحاضرات
tests/          اختبارات الوظائف والأمان والنسخ الاحتياطي
manage.py       إنشاء الجداول ثم تشغيل الخادم
render.yaml, Dockerfile, gunicorn.conf.py   إعدادات النشر
```

**نسيت كلمة مرور المدير؟** في Render ← Environment ضع قيمة جديدة في `ADMIN_PASSWORD`، وأضف `ADMIN_PASSWORD_RESET=true`، ثم انشر وادخل واحذف المتغير الأخير.

---

© 2026 Darsak Wasel. Designed & Developed by Eng. Ali Al-Mazloum. All rights reserved.
الخط Readex Pro مرخّص برخصة SIL Open Font License (`app/static/fonts/OFL-LICENSE.txt`). جميع الأشخاص في البيانات التجريبية خياليون.
