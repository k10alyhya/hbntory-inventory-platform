const test = require('node:test');
const assert = require('node:assert/strict');
const {askStock} = require('../ask-api.js');
const reply = (data, status=200) => new Response(JSON.stringify(data), {status});

test('calls /api/ask anonymously and returns only the answer text', async () => {
  const calls = [];
  const fetcher = async (path, options) => {
    calls.push([path,JSON.parse(options.body)]);
    assert.equal(options.method,'POST');
    assert.equal(options.credentials,'omit');
    return reply({answer:'  No stock data for this branch.  ',tools_used:['ignore me']});
  };
  assert.equal(await askStock('  First question ',{fetcher}),'No stock data for this branch.');
  await askStock('Second question',{fetcher});
  assert.deepEqual(calls,[['/api/ask',{question:'First question'}],['/api/ask',{question:'Second question'}]]);
});

test('invalid input sends no request', async () => {
  const fetcher=()=>assert.fail('no request expected');
  for (const q of ['', '   ', 'X'.repeat(501)]) await assert.rejects(askStock(q,{fetcher}),{code:'invalid_question'});
});

test('handles outage and blank answer', async () => {
  for (const [status,data,code] of [[503,{},'unavailable'],[200,{answer:'  '},'no_answer']]) {
    await assert.rejects(askStock('stock?',{fetcher:async()=>reply(data,status)}),{code});
  }
});

function hanging(_path,{signal}) {
  return new Promise((_,reject)=>signal.addEventListener('abort',()=>reject(new Error('aborted')),{once:true}));
}
test('wait has a timeout', async () => {
  await assert.rejects(askStock('stock?',{fetcher:hanging,timeout:5}),{code:'timeout'});
});
test('a new query may cancel the old request', async () => {
  const active = new AbortController();
  const pending = askStock('old',{fetcher:hanging,signal:active.signal});
  active.abort();
  await assert.rejects(pending,{code:'cancelled'});
});

test('accepts 500 characters and does not send session credentials', async () => {
  const question = 'x'.repeat(500);
  const fetcher = async (path, options) => {
    assert.equal(path, '/api/ask');
    assert.equal(options.credentials, 'omit');
    assert.equal(options.cache, 'no-store');
    assert.equal(options.headers.Authorization, undefined);
    assert.deepEqual(JSON.parse(options.body), {question});
    return reply({answer:'No matching stock.'});
  };
  assert.equal(await askStock(question, {fetcher}), 'No matching stock.');
});

test('a server validation error is different from a service outage', async () => {
  const fetcher = async () => reply({error:'invalid_question'}, 400);
  await assert.rejects(askStock('stock?', {fetcher}), {code:'invalid_question'});
});

test('an already cancelled request does not reach the service', async () => {
  const controller = new AbortController();
  controller.abort();
  const fetcher = () => assert.fail('no request expected');
  await assert.rejects(
    askStock('stock?', {fetcher, signal:controller.signal}), {code:'cancelled'}
  );
});
