const test = require('node:test');
const assert = require('node:assert/strict');
const {createAdminApi} = require('../app/static/admin/admin-api.js');
const {createAuthApi} = require('../app/static/admin/auth-api.js');

test('map employees and actual branch IDs without returning credentials', async()=>{
  const admin = createAdminApi({requestApi:async path=>path.endsWith('users')?{users:[
    {id:1,role:'admin',username:'admin'},
    {id:2,role:'common',username:'mariam',branch:{id:7,name:'Jeddah'},password_hash:'omit me'}
  ]}:{branches:[{id:7,name:'Jeddah'}]}});
  assert.deepEqual(await admin.staffDirectory(),{branches:{7:'Jeddah'},employees:[{id:2,username:'mariam',branch:7}]});
});
test('create sends the exact body and moves the chosen branch ID unchanged', async()=>{
  const calls=[];
  const auth=createAuthApi(async(path,options)=>{
    calls.push([path,options]);
    return new Response(JSON.stringify(path.endsWith('/csrf')?{csrf_token:'test'}:{}),{status:path.endsWith('/csrf')?200:201});
  });
  await createAdminApi(auth).saveEmployee(0,{username:'  mariam ',branch:7,password:'fake-only'});
  assert.equal(calls[1][0],'/api/users');
  assert.equal(calls[1][1].method,'POST');
  assert.equal(calls[1][1].headers['X-CSRFToken'],'test');
  assert.deepEqual(JSON.parse(calls[1][1].body),{username:'mariam',branch_id:7,password:'fake-only'});
});
test('PATCH sends only changed fields, with optional password, and skips no-op edits', async()=>{
  const calls=[];
  const admin=createAdminApi({requestApi:async(...args)=>calls.push(args)});
  const old={id:2,username:'mariam',branch:7};
  assert.equal(await admin.saveEmployee(2,{...old,password:''},old),false);
  await admin.saveEmployee(2,{...old,branch:12,password:''},old);
  await admin.saveEmployee(2,{...old,password:'new-fake-password'},old);
  assert.deepEqual(calls,[['/api/users/2',{method:'PATCH',body:{branch_id:12}}],['/api/users/2',{method:'PATCH',body:{password:'new-fake-password'}}]]);
});
test('validate all required fields before a write and handle safe API errors', async()=>{
  let calls=0;
  const admin=createAdminApi({requestApi:async()=>{
    calls++;
    throw Object.assign(new Error('private server detail'),{status:409,code:'username_taken'});
  }});
  await assert.rejects(admin.saveEmployee(0,{username:'xy',branch:7,password:'fake-only'}),/Check the username/);
  await assert.rejects(admin.saveEmployee(0,{username:'valid',branch:0,password:'fake-only'}),/Check the username/);
  await assert.rejects(admin.saveEmployee(0,{username:'valid',branch:7,password:'short'}),/Check the username/);
  assert.equal(calls,0);
  await assert.rejects(admin.saveEmployee(0,{username:'valid',branch:7,password:'fake-only'}),{message:'This username is already in use.',status:409});
});
test('a delete sends a token to the user endpoint as DELETE, not a POST',async()=>{
  const calls=[];
  const api=createAuthApi(async(path,options)=>{
    calls.push([path,options]);
    return new Response(JSON.stringify(path.endsWith('/csrf')?{csrf_token:'delete-token'}:{}));
  });
  await createAdminApi(api).deactivateEmployee(2);
  assert.deepEqual(calls.map(([p])=>p),['/api/auth/csrf','/api/users/2']);
  assert.equal(calls[1][1].method,'DELETE');
  assert.equal(calls[1][1].headers['X-CSRFToken'],'delete-token');
});
test('authentication and authorization errors retain their distinct status', async () => {
  for (const [status, code, message] of [
    [401, 'unauthorized', /Your session ended/],
    [403, 'forbidden', /Only administrators/],
  ]) {
    const admin = createAdminApi({ requestApi: async () => {
      throw Object.assign(new Error('Internal detail'), {status, code});
    }});
    await assert.rejects(admin.staffDirectory(), error => error.status === status && message.test(error.message));
  }
});
