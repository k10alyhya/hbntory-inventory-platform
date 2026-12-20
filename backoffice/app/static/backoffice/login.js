'use strict';

const nav = document.querySelector('#nav');
const main = document.querySelector('main');
const footerSection = document.querySelector('#footer-section');
const notice = document.querySelector('#notice');
const auth = window.createHBntoryAuthApi();
const { assets: assetPath, login, admin, employee } = document.currentScript.dataset;
const paths = { login, admin, stock: employee };
let user = null;
let noticeTimer;
let page = 'login';
let sessionCheckFailed = false;

function copyTemplate(id) {
  return document.getElementById(id).content.cloneNode(true);
}
const dark = () => document.documentElement.dataset.theme === 'dark';
const getTheme = () => {
  try {
    return localStorage.getItem('hbntory.theme');
  } catch {
    return null;
  }
};
function setTheme(value) {
  document.documentElement.dataset.theme = value;
  try {
    localStorage.setItem('hbntory.theme', value);
  } catch {}
}
setTheme(getTheme() === 'dark' ? 'dark' : 'light');

const isStaff = () => user?.role === 'common';
const validSession = (session) => session?.role === 'common' || session?.role === 'admin';
const show = () => (isStaff() ? 'stock' : user?.role === 'admin' ? 'admin' : 'login');

function flash(message) {
  clearTimeout(noticeTimer);
  notice.textContent = message;
  notice.hidden = false;
  noticeTimer = setTimeout(() => {
    notice.hidden = true;
  }, 2800);
}

function drawNav() {
  nav.classList.toggle('plain', page === 'login');
  const fragment = copyTemplate('backoffice-nav-template');
  const workspace = page !== 'login';
  const theme = fragment.querySelector('[data-action="theme"]');
  const nextTheme = dark() ? 'Light' : 'Dark';

  fragment.querySelector('.brand').href = paths[page];
  theme.setAttribute('aria-label', 'Switch to ' + nextTheme.toLowerCase() + ' mode');
  theme.querySelector('[data-theme-label]').textContent = nextTheme + ' mode';
  theme.querySelector('[data-toggle-icon]').src =
    assetPath + page + (dark() ? '-dark' : '') + '-toggle-icon.svg';
  const moonInset = theme.querySelector('[data-moon-inset]');
  if (dark()) moonInset.remove();
  else moonInset.src = assetPath + page + '-moon-inset.svg';

  if (workspace) {
    fragment.querySelector('[data-role]').textContent = isStaff()
      ? 'Employee'
      : 'Administrator';
    fragment.querySelector('[data-login-only]').remove();
  } else {
    fragment.querySelectorAll('[data-workspace]').forEach((element) => element.remove());
  }
  nav.replaceChildren(fragment);
}

async function route() {
  page = show();
  const destination = paths[page];
  if (destination && location.pathname !== destination && (!sessionCheckFailed || user)) {
    location.replace(destination);
    return;
  }
  drawNav();
  const labels = {
    stock: 'Staff workspace',
    admin: 'Access management',
    login: 'Staff access',
  };
  if (page === 'login') {
    drawLogin();
  } else {
    const fragment = copyTemplate('staff-landing-template');
    const employee = isStaff();
    fragment.querySelector('[data-workspace-heading]').textContent = labels[page];
    fragment.querySelector('[data-workspace-detail]').textContent = employee
      ? 'Assigned branch: ' + user.branch.name
      : 'Signed in as administrator.';
    const note = fragment.querySelector('[data-workspace-note]');
    if (note)
      note.textContent = employee
        ? 'The inventory page is not available here yet.'
        : 'The employee directory is not available here yet.';
    main.replaceChildren(fragment);
  }
  if (page === 'stock' && document.getElementById('employee-inventory-link')) {
    main
      .querySelector('[data-workspace-note]')
      .replaceWith(copyTemplate('employee-inventory-link'));
  }
  footerSection.textContent = 'HBNTORY / ' + labels[page].toUpperCase();
  document.title = 'HBntory · ' + labels[page];
}

function drawLogin() {
  main.replaceChildren(copyTemplate('staff-login-template'));
  const form = document.querySelector('#login-form');
  const submit = form.querySelector('button[type="submit"]');
  const status = document.querySelector('#login-status');
  const inputs = [form.elements.username, form.elements.password];
  if (sessionCheckFailed)
    status.textContent = 'Could not check your session. You can try signing in.';
  let pending = false;
  function showError(message) {
    error(form, message);
    for (const input of inputs) {
      if (message) input.setAttribute('aria-describedby', 'login-error');
      else input.removeAttribute('aria-describedby');
    }
  }
  form.addEventListener('input', () => {
    if (!pending) showError('');
  });
  form.onsubmit = async (event) => {
    event.preventDefault();
    if (pending) return;
    const username = form.elements.username.value.trim();
    const password = form.elements.password.value;
    if (!username) {
      showError('Enter your username.');
      form.elements.username.focus();
      return;
    }
    pending = true;
    showError('');
    submit.disabled = true;
    for (const input of inputs) input.readOnly = true;
    form.setAttribute('aria-busy', 'true');
    submit.textContent = 'Signing in…';
    status.textContent = 'Checking sign-in…';
    let failed = false;
    try {
      const session = await auth.login(username, password);
      if (!validSession(session)) throw new Error('Unrecognized account role');
      user = session;
      sessionCheckFailed = false;
      await route();
      main.focus();
    } catch (err) {
      if (!form.isConnected) return;
      failed = true;
      showError(
        err?.code === 'INVALID_CREDENTIALS'
          ? 'Username or password is incorrect.'
          : 'Could not sign in. Try again.',
      );
      form.elements.password.value = '';
    } finally {
      pending = false;
      for (const input of inputs) input.readOnly = false;
      submit.disabled = false;
      submit.textContent = 'Sign in';
      form.removeAttribute('aria-busy');
      status.textContent = '';
      if (failed && form.isConnected) form.elements.password.focus();
    }
  };
}

function error(form, message) {
  const alert = form.querySelector('.form-error');
  alert.textContent = message;
  alert.hidden = !message;
}
function refreshTheme() {
  setTheme(dark() ? 'light' : 'dark');
  drawNav();
  nav.querySelector('[data-action="theme"]').focus();
}
document.addEventListener('click', async (event) => {
  const target = event.target.closest('[data-action]');
  if (!target) return;
  const { action } = target.dataset;
  if (action === 'theme') refreshTheme();
  else if (action === 'signout') {
    if (target.disabled) return;
    target.disabled = true;
    target.textContent = 'Signing out…';
    try {
      await auth.logout();
      user = null;
      await route();
      main.focus();
      flash('Signed out.');
    } catch {
      flash('Could not sign out. Try again.');
      target.disabled = false;
      target.textContent = 'Sign out';
    }
  }
});
document.querySelector('.skip').addEventListener('click', (event) => {
  event.preventDefault();
  main.focus();
});
main.replaceChildren(copyTemplate('session-check-template'));
async function restoreSession() {
  try {
    user = await auth.currentUser();
  } catch {
    sessionCheckFailed = true;
  }
  await auth.prepare().catch(() => {});
  await route();
}
restoreSession();
