'use strict';

const main = document.querySelector('main');
const modal = document.querySelector('dialog');
const notice = document.querySelector('#notice');
const themeButton = document.querySelector('#theme-toggle');
const loginUrl = document.querySelector('#sign-in').href;
const auth = window.createHBntoryAuthApi();
const admin = window.createHBntoryAdminApi(auth);
let directory = { employees: [], branches: {} };
let page = 'loading';
let noticeTimer;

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

function flash(message) {
  clearTimeout(noticeTimer);
  notice.textContent = message;
  notice.hidden = false;
  noticeTimer = setTimeout(() => {
    notice.hidden = true;
  }, 2800);
}

function drawAdmin() {
  const { employees, branches } = directory;
  const view = copyTemplate('directory-template');
  const rows = view.querySelector('#employees');

  for (const employee of employees) {
    const row = copyTemplate('employee-row-template');
    row.querySelector('.initial').textContent = employee.username.slice(0, 1).toUpperCase();
    row.querySelector('[data-username]').textContent = employee.username;
    row.querySelector('[data-branch]').textContent =
      branches[employee.branch] ?? 'Unknown branch';
    row.querySelectorAll('[data-action]').forEach((button) => {
      button.dataset.value = String(employee.id);
      button.setAttribute('aria-label', button.textContent + ' ' + employee.username);
    });
    rows.append(row);
  }
  if (!employees.length) rows.append(copyTemplate('empty-directory-template'));
  view.querySelector('#panel-count').textContent = employees.length + ' employee accounts';
  main.replaceChildren(view);
}

function error(form, message) {
  const node = form.querySelector('.form-error');
  node.textContent = message;
  node.hidden = !message;
}
function openDialog(title, fields, submitLabel, handler) {
  modal.querySelector('#modal-title').textContent = title;
  modal.querySelector('#dialog-fields').replaceChildren(fields);
  const form = modal.querySelector('#employee-form');
  form.querySelector('button[type="submit"]').textContent = submitLabel;
  error(form, '');
  form.onsubmit = async (e) => {
    e.preventDefault();
    const submit = form.querySelector('button.primary');
    if (submit.disabled) return;
    submit.disabled = true;
    form.setAttribute('aria-busy', 'true');
    error(form, '');
    const closeButtons = modal.querySelectorAll('[data-action=close]');
    closeButtons.forEach((button) => {
      button.disabled = true;
    });
    try {
      await handler(form, new FormData(form));
    } catch (err) {
      if (!handleSessionError(err) && form.isConnected && modal.open) error(form, err.message);
    } finally {
      form.removeAttribute('aria-busy');
      submit.disabled = false;
      closeButtons.forEach((button) => {
        button.disabled = false;
      });
    }
  };
  modal.showModal();
}

async function finishEmployeeChange(form, message) {
  if (page !== 'admin' || !form.isConnected || !modal.open) return;
  modal.close();
  await loadDirectory(message);
}
function editEmployee(id) {
  const { employees, branches } = directory;
  const record = employees.find((p) => p.id === id);
  if (id && !record) return;
  if (!Object.keys(branches).length) {
    flash('No branches are available. An employee must have an assigned branch.');
    return;
  }
  const fields = copyTemplate('employee-fields-template');
  fields.querySelector('[name="username"]').value = record?.username ?? '';
  const select = fields.querySelector('[name="branch"]');
  select.add(new Option('Choose a branch', ''));
  for (const [branchId, branchName] of Object.entries(branches)) {
    select.add(new Option(branchName, branchId));
  }
  select.value = record ? String(record.branch) : '';
  const password = fields.querySelector('[name="password"]');
  password.required = !record;
  password.placeholder = record
    ? 'Leave blank to keep current password'
    : 'At least 8 characters';
  fields.querySelector('[data-password-label]').textContent = record
    ? 'New password (optional)'
    : 'Password';
  openDialog(
    record ? 'Edit employee' : 'Create employee',
    fields,
    record ? 'Save changes' : 'Create employee',
    async (form, fields) => {
      const changed = await admin.saveEmployee(
        id,
        {
          username: String(fields.get('username')),
          branch: Number(fields.get('branch')),
          password: String(fields.get('password') ?? ''),
        },
        record,
      );
      await finishEmployeeChange(
        form,
        changed === false
          ? 'No changes to save.'
          : record
            ? 'Employee updated.'
            : 'Employee created.',
      );
    },
  );
}
function deactivate(id) {
  const record = directory.employees.find((p) => p.id === id);
  if (!record) return;
  const fields = copyTemplate('deactivate-template');
  fields.querySelector('[data-username]').textContent = record.username;
  openDialog('Deactivate employee', fields, 'Deactivate account', async (form) => {
    await admin.deactivateEmployee(id);
    await finishEmployeeChange(form, 'Employee deactivated.');
  });
}

function drawThemeButton() {
  themeButton.textContent = dark() ? 'Light mode' : 'Dark mode';
}
drawThemeButton();

function drawStatus(message, retry = false) {
  const view = copyTemplate('directory-status-template');
  view.querySelector('[role="status"]').textContent = message;
  view.querySelector('[data-action="retry"]').hidden = !retry;
  main.replaceChildren(view);
}

function handleSessionError(err) {
  if (err?.status === 401) {
    window.location.replace(loginUrl);
    return true;
  }
  if (err?.status === 403) {
    page = 'blocked';
    if (modal.open) modal.close();
    drawStatus('Only administrators can manage employee accounts.');
    return true;
  }
  return false;
}

async function loadDirectory(success) {
  page = 'loading';
  drawStatus('Loading employee accounts…');
  try {
    directory = await admin.staffDirectory();
    page = 'admin';
    drawAdmin();
    if (success) flash(success);
  } catch (err) {
    if (!handleSessionError(err)) {
      page = 'error';
      drawStatus(
        success
          ? success + ' Could not refresh the list.'
          : 'Could not load employee accounts.',
        true,
      );
    }
  }
}

async function initialize() {
  drawStatus('Checking your session…');
  try {
    const user = await auth.currentUser();
    if (!user) return window.location.replace(loginUrl);
    if (user.role !== 'admin') {
      page = 'blocked';
      return drawStatus('Only administrators can manage employee accounts.');
    }
    await loadDirectory();
  } catch {
    drawStatus('Could not check your session.', true);
  }
}

themeButton.addEventListener('click', () => {
  setTheme(dark() ? 'light' : 'dark');
  drawThemeButton();
});
document.addEventListener('click', async (event) => {
  const target = event.target.closest('[data-action]');
  if (!target) return;
  const { action, value } = target.dataset;
  if (action === 'retry') return initialize();
  if (action === 'close') return modal.close();
  if (action === 'signout') {
    target.disabled = true;
    try {
      await auth.logout();
      return window.location.replace(loginUrl);
    } catch {
      target.disabled = false;
      flash('Could not sign out. Try again.');
    }
  }
  if (page !== 'admin') return;
  if (action === 'create') editEmployee(0);
  if (action === 'edit') editEmployee(Number(value));
  if (action === 'deactivate') deactivate(Number(value));
});
modal.addEventListener('close', () => {
  if (!modal.open) modal.querySelector('#dialog-fields').replaceChildren();
});
modal.addEventListener('cancel', (event) => {
  if (modal.querySelector('button.primary:disabled')) event.preventDefault();
});
initialize();
