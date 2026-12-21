// Small helpers that build the page. Text always goes through textContent, never innerHTML,
// so nothing a user types can run as code (XSS).
import { ApiFail } from './api.js';
import { errorText, t } from './i18n.js';

export function h(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props || {})) {
    if (value === undefined || value === null || value === false) continue;
    if (key.startsWith('on')) node.addEventListener(key.slice(2), value);
    else if (key === 'class') node.className = value;
    else if (key === 'value') node.value = value;
    else node.setAttribute(key, value === true ? '' : value);
  }
  node.append(...children.flat(3).filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

const PATHS = {
  home: 'M3 11l9-7 9 7M5 10v10h5v-6h4v6h5V10', book: 'M12 6c-2-2-5-2-9-2v14c4 0 7 0 9 2 2-2 5-2 9-2V4c-4 0-7 0-9 2zM12 6v14',
  star: 'M4 20V10M10 20V4M16 20v-8M21 20H3', horn: 'M4 10v4h3l9 5V5L7 10zM19 9a4 4 0 010 6', user: 'M12 12a4 4 0 100-8 4 4 0 000 8zM4 21c0-4 4-6 8-6s8 2 8 6',
  users: 'M9 11a3.5 3.5 0 100-7 3.5 3.5 0 000 7zM2 20c0-4 3-6 7-6s7 2 7 6M16 4a3.5 3.5 0 010 7M18 14c2.5.6 4 2.5 4 6', gear: 'M4 6h10M18 6h2M4 12h2M10 12h10M4 18h10M18 18h2M16 4v4M8 10v4M16 16v4',
  bell: 'M6 16V11a6 6 0 0112 0v5l2 2H4zM10 21h4', back: 'M15 5l-7 7 7 7', pdf: 'M6 3h8l5 5v13H6zM14 3v5h5M9 13h6M9 17h6', down: 'M12 4v11M7 11l5 5 5-5M4 20h16',
  phone: 'M7 3h10v18H7zM11 18h2', check: 'M4 12l5 5L20 6', plus: 'M12 5v14M5 12h14', edit: 'M4 20l1-5L16 4l4 4L9 19zM14 6l4 4', trash: 'M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14', send: 'M4 12l17-8-6 17-3-7z', cloud: 'M4 4l16 16M7 18h10M6.5 10A4.5 4.5 0 007 18M10 6a6 6 0 018 5 4 4 0 012 5',
};
export function icon(name, flip = false) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('class', flip ? 'i flip' : 'i');
  svg.setAttribute('aria-hidden', 'true');
  const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
  path.setAttribute('d', PATHS[name]);
  svg.append(path);
  return svg;
}

export function toast(message, bad = false) {
  const node = h('p', { class: bad ? 'bad' : '' }, message);
  const area = document.getElementById('toasts');
  area.append(node);
  while (area.children.length > 2) area.firstChild.remove();
  setTimeout(() => node.remove(), 4500);
}
export const fail = (error) => {
  if (!(error instanceof ApiFail)) console.error(error);
  toast(errorText(error.code), true);
};

export const button = (label, onclick, { kind = '', symbol, ...rest } = {}) =>
  h('button', { type: 'button', class: `btn ${kind}`, onclick, ...rest }, symbol && icon(symbol), label);

// Runs an action once: the button stays disabled until it finishes.
export const busy = (action) => async (event) => {
  const target = event.currentTarget;
  target.disabled = true;
  try { await action(event); } catch (error) { fail(error); } finally { target.disabled = false; }
};

export const empty = (text) => h('p', { class: 'empty' }, text);
export const list = (items, render, none) => (items.length ? h('ul', { class: 'list' }, items.map(render)) : empty(none));
export const block = (title, ...content) => h('section', { class: 'block' }, h('h2', {}, title), content);
export const back = (href, label = t('back')) => h('a', { class: 'back', href }, icon('back', true), label);
export const heading = (title, { sub, actions, above } = {}) =>
  h('div', { class: 'head' }, h('div', {}, above, h('h1', { dir: 'auto' }, title), sub), actions && h('div', { class: 'actions' }, actions));

function dialog(title, content) {
  const box = h('dialog', { 'aria-label': title }, h('h2', {}, title), content);
  box.addEventListener('close', () => box.remove());
  document.body.append(box);
  box.showModal();
  return box;
}
export function confirmBox(title, message, action, { label = t('remove'), danger = true } = {}) {
  const go = button(label, busy(async () => { try { await action(); } finally { box.close(); } }), { kind: danger ? 'danger' : 'main' });
  const box = dialog(title, [h('p', {}, message), h('p', { class: 'actions' }, go, button(t('cancel'), () => box.close()))]);
  box.querySelector('p').classList.add('pre');
}

// One form builder for every "add / edit" window.
// fields: { name, label, type, value, required, hint, options, min, max, rows, accept }
export function formBox(title, fields, onSave, { save = t('save') } = {}) {
  const inputs = {};
  const rows = fields.map((f) => {
    const common = { name: f.name, id: `f-${f.name}`, required: f.required, autocomplete: f.autocomplete || 'off' };
    let input;
    if (f.type === 'textarea') input = h('textarea', { ...common, rows: f.rows || 5, dir: 'auto', value: f.value ?? '' });
    else if (f.type === 'select') {
      input = h('select', common, f.options.map(([value, label]) => h('option', { value }, label)));
      if (f.value !== undefined) input.value = f.value;
    } else if (f.type === 'checkbox') {
      input = h('input', { ...common, type: 'checkbox' });
      input.checked = !!f.value;
      inputs[f.name] = input;
      return h('label', { class: 'ck' }, input, f.label);
    } else input = h('input', { ...common, type: f.type || 'text', min: f.min, max: f.max, accept: f.accept, dir: f.ltr ? 'ltr' : 'auto', value: f.type === 'file' ? undefined : f.value ?? '' });
    inputs[f.name] = input;
    return h('label', { class: 'fl' }, h('span', {}, f.label, !f.required && f.type !== 'select' && h('span', { class: 'hint' }, ` (${t('optional')})`)), input, f.hint && h('span', { class: 'hint' }, f.hint));
  });
  const message = h('p', { class: 'err', role: 'alert', hidden: true });
  const progress = h('p', { class: 'muted', hidden: true });
  const submit = h('button', { class: 'btn main' }, save);
  const form = h('form', { class: 'f', novalidate: true }, rows, message, progress,
    h('div', { class: 'actions' }, submit, button(t('cancel'), () => box.close())));

  const show = (code, field) => {
    const input = inputs[field];
    const label = fields.find((f) => f.name === field)?.label;
    message.textContent = label ? `${label}: ${errorText(code)}` : errorText(code);
    message.hidden = false;
    if (input) { input.setAttribute('aria-invalid', 'true'); input.focus(); }
  };
  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    message.hidden = true;
    Object.values(inputs).forEach((i) => i.removeAttribute('aria-invalid'));
    const missing = fields.find((f) => f.required && (f.type === 'file' ? !inputs[f.name].files.length : !inputs[f.name].value.trim()));
    if (missing) { show('required_field', missing.name); return; }
    const values = {};
    for (const f of fields) {
      const input = inputs[f.name];
      values[f.name] = f.type === 'checkbox' ? input.checked : f.type === 'file' ? input.files[0] || null : input.value;
    }
    submit.disabled = true;
    try {
      await onSave(values, (p) => { progress.hidden = false; progress.textContent = t('uploading', { p }); });
      box.close();
    } catch (error) {
      if (!(error instanceof ApiFail)) console.error(error);
      show(error.code, error.field);
    } finally { submit.disabled = false; progress.hidden = true; }
  });
  const box = dialog(title, form);
  Object.values(inputs)[0]?.focus();
}
