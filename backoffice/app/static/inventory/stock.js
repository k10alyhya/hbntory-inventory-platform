'use strict';

const auth = window.createHBntoryAuthApi();
const stock = window.createHBntoryStockApi(auth);
const $ = (id) => document.getElementById(id);
const lookup = $('lookup');
const form = $('adjust-form');
const dialog = $('adjust');
let branch = null;
let items = [];
let action;
let lookupVersion = 0;
let adjusting = false;

function element(tag, value, className) {
  const node = document.createElement(tag);
  node.textContent = value;
  if (className) node.className = className;
  return node;
}

function renderItems() {
  const term = $('sku').value.trim().toLowerCase();
  const matches = items.filter((item) =>
    (item.sku + ' ' + (item.name || '')).toLowerCase().includes(term),
  );
  $('items').replaceChildren();
  for (const item of matches) {
    const row = document.createElement('tr');
    const actions = document.createElement('td');
    for (const [operation, label] of [
      ['add', '+ Add'],
      ['remove', '− Remove'],
    ]) {
      const button = element('button', label, 'btn');
      button.type = 'button';
      button.setAttribute('aria-label', label + ' ' + item.sku);
      button.onclick = () => openAdjust(operation, item.sku);
      actions.append(button);
    }
    row.append(
      element('td', item.name || 'Product details unavailable'),
      element('td', item.sku),
      element('td', String(item.quantity), 'qty'),
      actions,
    );
    $('items').append(row);
  }
  if (!matches.length) {
    const row = document.createElement('tr');
    const cell = element(
      'td',
      term ? 'No products match this search.' : 'No stock in this branch yet.',
      'empty',
    );
    cell.colSpan = 4;
    row.append(cell);
    $('items').append(row);
  }
  $('count').textContent = matches.length + (matches.length === 1 ? ' product' : ' products');
}

async function refreshStock() {
  const data = await stock.listStock();
  if (data.branch.id !== branch.id) throw new Error('Assigned branch changed. Sign in again.');
  items = data.items;
  renderItems();
  $('workspace').hidden = false;
  $('status').textContent = data.namesAvailable
    ? ''
    : 'The catalog is unavailable. Quantities are still shown.';
}

function handleAccess(err) {
  if (err?.status === 401) {
    window.location.replace('/backoffice/login');
    return true;
  }
  if (err?.status === 403) {
    if (dialog.open) dialog.close();
    $('workspace').hidden = true;
    $('status').textContent = 'Only branch employees can manage stock.';
    return true;
  }
  return false;
}

function showResult(message) {
  $('sku-result').textContent = message;
  $('sku-result').hidden = !message;
}

function skuMessage(result) {
  if (result.state === 'not_found') return 'SKU not found in the product catalog.';
  if (result.state === 'catalog_unavailable')
    return 'Product details unavailable. Recorded quantity: ' + result.quantity + '.';
  if (result.quantity === 0)
    return result.name + ' is in the catalog, but this branch has 0 in stock.';
  return result.name + ' · ' + result.quantity + ' in stock.';
}

$('sku').addEventListener('input', () => {
  ++lookupVersion;
  showResult('');
  renderItems();
});
lookup.addEventListener('submit', async (event) => {
  event.preventDefault();
  const version = ++lookupVersion;
  const sku = $('sku').value.trim();
  if (!sku) return showResult('Enter a SKU.');
  showResult('Checking SKU…');
  try {
    const result = await stock.checkSku(sku);
    if (version === lookupVersion) showResult(skuMessage(result));
  } catch (err) {
    if (!handleAccess(err) && version === lookupVersion)
      showResult('Could not check the SKU. Try again.');
  }
});

function openAdjust(operation, sku = '') {
  action = operation;
  form.reset();
  form.elements.sku.value = sku;
  form.elements.sku.readOnly = Boolean(sku);
  $('adjust-title').textContent = operation === 'add' ? 'Add stock' : 'Remove stock';
  $('adjust-error').hidden = true;
  dialog.showModal();
}
$('add').onclick = () => openAdjust('add');
$('cancel').onclick = () => dialog.close();
dialog.addEventListener('cancel', (event) => {
  if (adjusting) event.preventDefault();
});
form.addEventListener('submit', async (event) => {
  event.preventDefault();
  if (adjusting) return;
  const submit = form.querySelector('button[type=submit]');
  adjusting = submit.disabled = $('cancel').disabled = true;
  $('adjust-error').hidden = true;
  try {
    const updated = await stock.adjust(
      form.elements.sku.value.trim(),
      action,
      Number(form.elements.quantity.value),
    );
    dialog.close();
    ++lookupVersion;
    const notice = updated.sku + ' updated · ' + updated.quantity + ' on hand.';
    showResult(notice);
    try {
      await refreshStock();
    } catch (err) {
      if (!handleAccess(err))
        $('status').textContent = 'Saved, but the stock list could not refresh.';
    }
  } catch (err) {
    if (!handleAccess(err)) {
      const messages = {
        insufficient_stock: 'There is not enough stock to remove that quantity.',
        product_not_found: 'SKU not found in the product catalog.',
        invalid_quantity: 'Enter a whole quantity from 1 to 1,000,000.',
      };
      $('adjust-error').textContent =
        (Object.hasOwn(messages, err.code) && messages[err.code]) ||
        (err.status === 503
          ? 'Service unavailable. Try again later.'
          : 'Could not update stock. Check the SKU and quantity.');
      $('adjust-error').hidden = false;
    }
  } finally {
    adjusting = submit.disabled = $('cancel').disabled = false;
  }
});

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('theme').textContent = theme === 'dark' ? 'Light mode' : 'Dark mode';
  try {
    localStorage.setItem('hbntory.theme', theme);
  } catch {}
}
let theme = 'light';
try {
  if (localStorage.getItem('hbntory.theme') === 'dark') theme = 'dark';
} catch {}
setTheme(theme);
$('theme').onclick = () =>
  setTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
$('signout').onclick = async () => {
  $('signout').disabled = true;
  try {
    await auth.logout();
    window.location.replace('/backoffice/login');
  } catch {
    $('status').textContent = 'Could not sign out. Try again.';
    $('signout').disabled = false;
  }
};

async function initialize() {
  try {
    const user = await auth.currentUser();
    if (!user) return window.location.replace('/backoffice/login');
    if (user.role !== 'common') {
      $('branch').textContent = 'Not available';
      $('status').textContent = 'Only branch employees can manage stock.';
      return;
    }
    branch = user.branch;
    $('branch').textContent = branch.name;
    await refreshStock();
  } catch (err) {
    if (!handleAccess(err)) {
      if (!branch) $('branch').textContent = 'Not available';
      $('status').textContent = 'Could not load branch stock. Refresh and try again.';
    }
  }
}
initialize();
