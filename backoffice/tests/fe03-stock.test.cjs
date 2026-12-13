const test = require('node:test');
const assert = require('node:assert/strict');
const {createStockApi} = require('../app/static/inventory/stock-api.js');
const {createAuthApi} = require('../app/static/inventory/auth-api.js');

const sku = 'HB-CBL-2120';
const err = (status, code) => Object.assign(new Error(code), {status, code});
const mocked = (value) => createStockApi({requestApi: async () => {
  if (value instanceof Error) throw value;
  return value;
}});

test('loads the assigned branch without sending a branch ID', async () => {
  const api = createStockApi({requestApi: async (...args) => {
    assert.deepEqual(args, ['/api/stock']);
    return {branch: {id: 2, name: 'Jeddah'}, names_available: false, items: [{sku, quantity: 3, name: null}]};
  }});
  assert.deepEqual(await api.listStock(), {
    branch: {id: 2, name: 'Jeddah'}, namesAvailable: false, items: [{sku, quantity: 3, name: null}],
  });
});

test('a known SKU can have zero stock', async () => {
  const api = mocked({sku, quantity: 0, name: 'Cable', name_available: true});
  assert.deepEqual(await api.checkSku(sku), {sku, quantity: 0, name: 'Cable', state: 'found'});
});

test('an unknown SKU is distinct from zero stock', async () => {
  assert.deepEqual(await mocked(err(404, 'product_not_found')).checkSku(sku), {state: 'not_found'});
});

test('a catalog outage preserves the quantity but cannot verify the product', async () => {
  const api = mocked({sku, quantity: 0, name: null, name_available: false});
  assert.deepEqual(await api.checkSku(sku), {sku, quantity: 0, name: null, state: 'catalog_unavailable'});
});

test('rejects invalid adjustments before making requests', async () => {
  const api = createStockApi({requestApi: () => assert.fail('Must not request')});
  for (const quantity of [0, -1, 1.5, '2', Infinity]) {
    await assert.rejects(api.adjust(sku, 'remove', quantity), /positive whole number/);
  }
});

test('preserves errors for unavailable catalog, insufficient stock, and expired session', async () => {
  for (const [status, code] of [[503, 'product_api_unavailable'], [409, 'insufficient_stock'], [401, 'unauthorized'], [403, 'forbidden']]) {
    const error = err(status, code);
    await assert.rejects(mocked(error).adjust(sku, 'remove', 1), value => value === error);
  }
});

test('writes with the shared CSRF client and accepts exact depletion', async () => {
  const result = (v) => new Response(JSON.stringify(v), {headers:{'Content-Type':'application/json'}});
  const calls = [];
  const auth = createAuthApi(async (path, options) => {
    calls.push([path, options]);
    if (path === '/api/auth/csrf') return result({csrf_token: 'test-token'});
    return result({sku, quantity: 0});
  });
  const api = createStockApi(auth);
  assert.deepEqual(await api.adjust(sku, 'remove', 4), {sku, quantity: 0});
  assert.equal(calls[1][0], '/api/stock/HB-CBL-2120/remove');
  assert.equal(calls[1][1].method, 'POST');
  assert.equal(calls[1][1].headers['X-CSRFToken'], 'test-token');
  assert.deepEqual(JSON.parse(calls[1][1].body), {quantity: 4});
});

test('rejects malformed stock data instead of displaying it', async () => {
  await assert.rejects(mocked({sku, quantity: -1, name_available: true}).checkSku(sku), /Invalid stock response/);
});
