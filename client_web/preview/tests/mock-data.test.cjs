const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const {test} = require('node:test');
const vm = require('node:vm');
const file = require('node:path').join(__dirname,'..','mock-data.js');
function source() {
  const context = {window:{},setTimeout};
  vm.runInNewContext(readFileSync(file,'utf8'),context);
  return context.window.HBntoryData;
}
test('role and stock changes stay in the employee branch',async()=>{
  const api=source();
  await assert.rejects(api.inventory(),/cannot use/);
  await assert.rejects(api.login('noor.h','wrongpass'),/incorrect/);
  assert.equal((await api.login('noor.h','demo1234')).role,'common');
  const initial=await api.inventory();
  assert.equal(initial.branchName,'Riyadh North');
  const sku='HB-SCN-1601';
  await assert.rejects(api.adjustStock('remove',sku,19),/Insufficient stock/);
  assert.equal((await api.adjustStock('remove',sku,18)).quantity,0);
  assert.equal((await api.adjustStock('add',sku,3)).quantity,3);
  await api.logout();
  await api.login('salem.m','demo1234');
  assert.equal((await api.inventory()).items.find(item=>item.sku===sku).quantity,6);
});
test('admin can manage employees but cannot open stock',async()=>{
  const api=source();
  await api.login('admin','demo1234');
  await assert.rejects(api.inventory(),/cannot use/);
  await api.saveEmployee(0,{username:'new.employee',branch:1,password:'example1'});
  const p=(await api.staffDirectory()).employees.find(item=>item.username==='new.employee');
  await api.saveEmployee(p.id,{username:p.username,branch:2,password:''});
  assert.equal((await api.staffDirectory()).employees.find(item=>item.id===p.id).branch,2);
  await api.deactivateEmployee(p.id);
  await assert.rejects(api.login(p.username,'demo1234'),/incorrect/);
});
test('public lookup works without a login',async()=>{
  const api=source();
  assert.equal(await api.currentUser(),null);
  assert.equal((await api.ask('Which branch has 3 USB barcode scanners?')).rows.length,2);
  await assert.rejects(api.ask('  '),/Enter a question/);
});
test('employee SKU lookup distinguishes zero stock from a missing catalog item',async()=>{
  const api=source();
  await assert.rejects(api.lookupSku('HB-CBL-2120'),/cannot use/);
  await api.login('noor.h','demo1234');
  const found=await api.lookupSku(' hb-cbl-2120 ');
  assert.equal(found.name,'USB-C Charging Cable');
  assert.equal(found.quantity,0);
  assert.equal(await api.lookupSku('HB-X-0000'),null);
  await api.adjustStock('add',found.sku,3);
  assert.equal((await api.lookupSku(found.sku)).quantity,3);
});
