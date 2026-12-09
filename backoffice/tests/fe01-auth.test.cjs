const test = require('node:test');
const assert = require('node:assert/strict');
const { createAuthApi } = require('../app/static/backoffice/auth-api.js');

const employee = { id:2, username:'noor.h', role:'common', branch:{id:1,name:'Riyadh'} };
const admin = { id:1, username:'admin', role:'admin', branch:null };

function fakeServer(...steps) {
  const calls = [];
  const api = createAuthApi(async (url, options) => {
    calls.push({ url: url.replace('/api/auth/', ''), ...options });
    assert.equal(options.credentials, 'same-origin');
    assert.equal(options.cache, 'no-store');
    if (!steps.length) throw new Error('Unexpected request: ' + url);
    const [body, status = 200] = steps.shift();
    return new Response(JSON.stringify(body), {status});
  });
  return { api, calls };
}
const csrf = token => [{ csrf_token: token }];
const failedCsrf = [{ error:'csrf_failed' },400];

test('login sends JSON and current CSRF token and refreshes the token', async () => {
  const { api,calls } = fakeServer(csrf('before'),[{user:employee}],csrf('after'));
  await api.prepare();
  assert.deepEqual(await api.login('noor.h','demo-only'),employee);
  assert.deepEqual(calls.map(x=>x.url),['csrf','login','csrf']);
  assert.equal(calls[1].method,'POST');
  assert.equal(calls[1].headers['X-CSRFToken'],'before');
  assert.equal(calls[1].headers['Content-Type'],'application/json');
  assert.deepEqual(JSON.parse(calls[1].body),{username:'noor.h',password:'demo-only'});
});
test('on expired CSRF only, refresh then retry once', async () => {
  const { api,calls } = fakeServer(csrf('old'),failedCsrf,csrf('new'),[{user:admin}],csrf('after'));
  assert.deepEqual(await api.login('admin','demo-only'),admin);
  assert.deepEqual(calls.map(x=>x.url),['csrf','login','csrf','login','csrf']);
  assert.equal(calls[3].headers['X-CSRFToken'],'new');
});
test('stop on second CSRF error', async () => {
  const { api,calls } = fakeServer(csrf('old'),failedCsrf,csrf('new'),failedCsrf);
  await assert.rejects(api.login('admin','demo-only'),{status:400,code:'csrf_failed'});
  assert.equal(calls.length,4);
});
test('bad password has its own error and is not retried', async () => {
  const { api,calls } = fakeServer(csrf('token'),[{error:'invalid_credentials'},401]);
  await assert.rejects(api.login('noor.h','wrong'),{code:'INVALID_CREDENTIALS'});
  assert.deepEqual(calls.map(x=>x.url),['csrf','login']);
});
test('me reads the documented user envelope and a logged-out 401', async () => {
  const { api,calls } = fakeServer([{user:employee}],[{user:admin}],[{error:'unauthorized'},401]);
  assert.deepEqual(await api.currentUser(),employee);
  assert.deepEqual(await api.currentUser(),admin);
  assert.equal(await api.currentUser(),null);
  assert.deepEqual(calls.map(x=>x.url),['me','me','me']);
});
test('me fails closed on an unknown role, missing branch, or outage', async () => {
  const { api } = fakeServer([{user:{...employee,role:'owner'}}],[{user:{...employee,branch:null}}],[{},503]);
  await assert.rejects(api.currentUser(),/Invalid user role or branch/);
  await assert.rejects(api.currentUser(),/Invalid user role or branch/);
  await assert.rejects(api.currentUser(),{status:503});
});
test('logout posts the token after login, refreshes it, and me returns signed out', async () => {
  const { api,calls } = fakeServer(csrf('first'),[{user:employee}],csrf('signed-in'),[{message:'Logged out'}],csrf('signed-out'),[{},401]);
  await api.login('noor.h','demo-only');
  await api.logout();
  assert.equal(await api.currentUser(),null);
  assert.equal(calls[3].url,'logout');
  assert.equal(calls[3].method,'POST');
  assert.equal(calls[3].headers['X-CSRFToken'],'signed-in');
  assert.equal(calls[4].url,'csrf');
});
test('a post-auth token refresh failure does not falsify the result and next POST refreshes first', async () => {
  const { api,calls } = fakeServer(csrf('first'),[{user:employee}],[{},503],csrf('recovered'),[{message:'Logged out'}],csrf('signed-out'));
  assert.deepEqual(await api.login('noor.h','demo-only'),employee);
  await api.logout();
  assert.equal(calls[4].headers['X-CSRFToken'],'recovered');
});


test('me rejects a bare user object that does not match the contract', async () => {
  const { api } = fakeServer([employee]);
  await assert.rejects(api.currentUser(), /Invalid session response/);
});
