const assert = require('node:assert/strict');
const test = require('node:test');
const path = require('node:path');

const { HBNTORY_APP_ROOT } = process.env;
if (!HBNTORY_APP_ROOT) throw new Error('Set HBNTORY_APP_ROOT to the app checkout.');
const { askStock } = require(path.resolve(HBNTORY_APP_ROOT, 'client_web/ask-api.js'));

test('askStock rejects a blank question without calling fetch', async () => {
  let calls = 0;
  const fetcher = async () => { calls += 1; };
  await assert.rejects(askStock('   ', { fetcher }), { code: 'invalid_question' });
  assert.equal(calls, 0);
});

test('askStock trims the question and returns the answer from a fake fetch', async () => {
  const fetcher = async (url, init) => {
    assert.equal(url, '/api/ask');
    assert.equal(init.method, 'POST');
    assert.equal(init.credentials, 'omit');
    assert.deepEqual(JSON.parse(init.body), { question: 'How much stock?' });
    return { ok: true, status: 200, json: async () => ({ answer: '  10 units  ' }) };
  };
  assert.equal(await askStock('  How much stock?  ', { fetcher }), '10 units');
});

test('askStock maps a fake 503 to unavailable', async () => {
  const fetcher = async () => ({ status: 503, ok: false });
  await assert.rejects(askStock('How much stock?', { fetcher }), { code: 'unavailable' });
});
