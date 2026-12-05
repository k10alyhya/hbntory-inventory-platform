'use strict';

const nav = document.querySelector('#nav');
const main = document.querySelector('main');
const footer = document.querySelector('footer');
const modal = document.querySelector('dialog');
const notice = document.querySelector('#notice');
const dataSource = window.HBntoryData;
let user = null;
let filter = '';
let inventory = {branchName:'',items:[]};
let directory = {branches:[],employees:[]};
let routeVersion = 0;
let noticeTimer;
let page = 'login';
const demoQuestion = 'Which branch has 3 USB barcode scanners?';

function safe(value) {
  return String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'})[c]);
}
const dark = () => document.documentElement.dataset.theme === 'dark';
const getTheme = () => { try { return localStorage.getItem('hbntory.theme'); } catch { return null; } };
function setTheme(value) {
  document.documentElement.dataset.theme = value;
  try { localStorage.setItem('hbntory.theme',value); } catch {}
}
setTheme(getTheme() === 'dark' ? 'dark' : 'light');

const icon = (name,screen=page) => '<img src="assets/'+screen+(dark()?'-dark':'')+'-'+name+'.svg" alt="">';
const btn = (label,action,cls='',value='') => '<button class="btn '+cls+'" type="button" data-action="'+action+'" data-value="'+safe(value)+'">'+label+'</button>';
const logo = '<span class="logo" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>';
const isStaff = () => user && user.role === 'common';
const itemCount = sku => inventory.items.find(p=>p.sku===sku)?.quantity??0;
const show = () => user ? (isStaff() ? 'stock' : 'admin') : 'login';

function flash(message) {
  clearTimeout(noticeTimer);
  notice.textContent = message;
  notice.hidden = false;
  noticeTimer = setTimeout(()=>{ notice.hidden = true; },2800);
}

function drawNav() {
  nav.classList.toggle('plain',page==='login');
  const role = page==='stock' ? 'Employee' : 'Administrator';
  const theme = '<button type="button" data-action="theme" class="theme" aria-label="Switch to '+(dark()?'light':'dark')+' mode"><span class="theme-icons">'+icon('toggle-icon')+(dark()?'':icon('moon-inset'))+'</span>'+(dark()?'Light':'Dark')+' mode</button>';
  const publicView = page==='lookup';
  const workspace = page==='stock'||page==='admin';
  nav.innerHTML = '<a class="brand" href="'+(publicView?'#lookup':'#staff')+'">'+logo+'HBntory</a>'+
    (workspace?'<span class="divider micro">Backoffice</span>':'')+
    '<span class="spread"></span>'+theme+
    (workspace?'<span class="pill hide-small">'+role+'</span><button class="linkbtn" data-action="signout">Sign out</button>':
      '<a class="micro hide-small" href="'+(publicView?'#staff':'#lookup')+'">'+(publicView?'Staff portal':'Public lookup')+'</a>'+
      '<span class="micro hide-small">'+(publicView?'Product availability':'Staff portal')+'</span>');
}

async function route() {
  const version=++routeVersion;
  page = location.hash === '#lookup' ? 'lookup' : show();
  filter = '';
  if(modal.open) modal.close();
  drawNav();
  if(page==='stock'||page==='admin'){
    main.innerHTML='<p class="sub" role="status">Loading workspace…</p>';
    try{
      if(page==='stock'){
        const result=await dataSource.inventory();
        if(version!==routeVersion) return;
        inventory=result; drawStock();
      }else{
        const result=await dataSource.staffDirectory();
        if(version!==routeVersion) return;
        directory=result; drawAdmin();
      }
    }catch{
      if(version!==routeVersion) return;
      main.innerHTML='<p class="form-error" role="alert">Could not load this workspace.</p>';
    }
  }else if(page==='lookup') drawLookup();
  else drawLogin();
  const labels={stock:'Staff workspace',admin:'Access management',lookup:'Public product lookup',login:'Staff access'};
  footer.innerHTML='<span>HBNTORY / '+labels[page].toUpperCase()+'</span><span>INVENTORY SYSTEM</span>';
  document.title='HBntory · '+labels[page];
}

function drawLogin() {
  main.innerHTML='<section class="login"><div class="login-hero"><div class="eyebrow">01 / Staff access</div>'+
    '<h1>Everything<br>in its place.</h1><p>Manage branch inventory from one workspace.</p>'+
    '<div class="shelves" aria-hidden="true">'+Array.from({length:4},()=>'<div class="shelf"><i></i><i></i><i></i></div>').join('')+'</div>'+
    '<strong class="micro" style="color:inherit">HBNTORY / BACKOFFICE</strong></div>'+
    '<section class="glass login-form"><div class="eyebrow">Backoffice</div><h2>Staff sign-in</h2><p>Use the account created by your administrator.</p>'+
    '<form id="login-form" class="form-grid"><label class="field-group">Username<input required name="username" class="field" autocomplete="off" placeholder="Enter your username"></label>'+
    '<label class="field-group">Password<input required name="password" class="field" type="password" autocomplete="off" placeholder="Enter demo password" minlength="8"></label>'+
    '<p class="form-error" role="alert" hidden></p><button class="btn primary">Sign in</button></form>'+
    '<small class="quiet">Demo: <b>noor.h</b> or <b>admin</b> / <b>demo1234</b>. No real credentials.</small><small><a href="#lookup">Open public lookup</a></small></section></section>';
  const form=document.querySelector('#login-form');
  form.onsubmit = async event => {
    event.preventDefault();
    const fields=new FormData(form);
    const submit=form.querySelector('button[type="submit"],button:not([type])');
    if(submit.disabled) return;
    submit.disabled=true;
    try{
      user=await dataSource.login(String(fields.get('username')),String(fields.get('password')));
      if(!form.isConnected) return;
      await route(); main.focus();
    }catch(err){ if(form.isConnected) error(form,err.message); }
    finally{ submit.disabled=false; }
  };
}

function panel(title,sub,tools,heads,id) {
  return '<section class="panel"><div class="panel-top"><div><h2>'+title+'</h2><p class="sub">'+sub+'</p></div>'+tools+
    '</div><div class="scroll" tabindex="0" role="region" aria-label="'+title+' table"><table><thead><tr>'+
    heads.map(h=>'<th scope="col">'+h+'</th>').join('')+
    '</tr></thead><tbody id="'+id+'"></tbody></table></div><div class="panel-bottom" id="panel-count"></div></section>';
}
function drawStock() {
  main.innerHTML='<section class="hero"><div><div class="eyebrow">01 / Employee workspace</div><h1>Branch inventory</h1>'+
    '<p>Look up a product or adjust the stock in your assigned branch.</p></div><aside class="glass branch"><div class="eyebrow row">'+
    icon('status-dot')+' Assigned branch</div><div class="row"><strong>'+safe(inventory.branchName)+'</strong><small class="micro">Demo</small></div></aside></section>'+
    panel('Current stock','Available items in your branch','<div class="tools"><form id="stock-lookup" class="search">'+icon('icon-search')+
      '<input id="stock-search" aria-label="Find by product name or SKU" placeholder="Find by product name or SKU" type="search" maxlength="80">'+
      '<button class="sku-submit" type="submit">Check SKU</button></form>'+
      btn('+ Add stock','add','primary')+'</div>',['Product','SKU','On hand','Actions'],'items');
  const form=document.querySelector('#stock-lookup');
  const search=document.querySelector('#stock-search');
  const submit=form.querySelector('button');
  search.value=filter;
  let requested=false;
  function filterStock() {
    filter=search.value;
    submit.disabled=requested||!filter.trim();
    drawStockRows();
  }
  search.oninput=filterStock;
  form.onsubmit=async event=>{
    event.preventDefault();
    const value=search.value.trim();
    if(!value||requested) return;
    requested=true; submit.disabled=true;
    try{
      const product=await dataSource.lookupSku(value);
      if(form.isConnected&&search.value.trim()===value) showSkuResult(value,product);
    }catch{
      if(form.isConnected&&search.value.trim()===value) showSkuResult(value,null,true);
    }finally{
      requested=false;submit.disabled=!search.value.trim();
    }
  };
  filterStock();
}
function drawStockRows() {
  const visible=inventory.items.filter(p=>p.quantity>0&&(p.name+' '+p.sku).toLowerCase().includes(filter.trim().toLowerCase()));
  document.querySelector('#items').innerHTML=visible.map(p=>
    '<tr><td><span class="row"><span class="initial">'+safe(p.icon)+'</span><strong>'+safe(p.name)+'</strong></span></td><td class="quiet">'+safe(p.sku)+
    '</td><td class="qty">' +safe(p.quantity)+'</td><td><div class="row">'+btn('+ Add','add','',p.sku)+btn('− Remove','remove','',p.sku)+'</div></td></tr>'
  ).join('')||'<tr><td class="empty" colspan="4"><strong>'+(filter?'No products match this search.':'No stock in this branch yet.')+'</strong>'+
    (filter?'Try another product name or SKU.':'Select Add stock to record your first delivery.')+'</td></tr>';
  document.querySelector('#panel-count').innerHTML='<span>'+visible.length+' products / Sample data</span><span>'+safe(inventory.branchName)+' branch only</span>';
}

function drawAdmin() {
  const {employees,branches}=directory;
  main.innerHTML='<section class="hero"><div><div class="eyebrow">02 / Admin workspace</div><h1>User management</h1>'+
    '<p>Create employee accounts and manage their branch assignments.</p></div></section>'+
    panel('Employee accounts','Manage staff access. Stock is handled by branch employees.',btn('+ Create employee','create','primary'),
      ['Username','Assigned branch','Account status','Actions'],'employees');
  document.querySelector('#employees').innerHTML=employees.map(p=>
    '<tr><td><span class="row"><span class="initial">'+safe(p.username[0].toUpperCase())+'</span><strong>'+safe(p.username)+'</strong></span></td>'+
    '<td>'+safe(branches[p.branch])+'</td><td><span class="state">Enabled</span></td><td><div class="row">'+
    btn('Edit user','edit','',p.id)+btn('Deactivate','deactivate','',p.id)+'</div></td></tr>'
  ).join('')||'<tr><td class="empty" colspan="4"><strong>No active employees.</strong> Create an employee account to get started.</td></tr>';
  document.querySelector('#panel-count').textContent=employees.length+' employee accounts / Sample data';
}

function error(form,message) {
  const node=form.querySelector('.form-error');
  node.textContent=message;
  node.hidden=!message;
}
function openDialog(label,title,body,submit,handler) {
  modal.innerHTML='<button class="linkbtn close" type="button" data-action="close" aria-label="Close dialog">×</button>'+
    '<span class="pill">'+label+'</span><h2 id="modal-title">'+title+'</h2><form class="form-grid">'+body+
    '<p class="form-error" role="alert" hidden></p><div class="dialog-actions">'+btn('Cancel','close')+
    '<button class="btn primary">'+submit+'</button></div></form>';
  const form=modal.querySelector('form');
  form.onsubmit=async e=>{
    e.preventDefault();
    const submit=form.querySelector('button.primary');
    if(submit.disabled) return;
    submit.disabled=true;
    const closeButtons=modal.querySelectorAll('[data-action=close]');
    closeButtons.forEach(button=>{button.disabled=true;});
    try{ await handler(form,new FormData(form)); }
    catch(err){ if(form.isConnected&&modal.open) error(form,err.message); }
    finally{ submit.disabled=false;closeButtons.forEach(button=>{button.disabled=false;}); }
  };
  modal.showModal();
}
function showSkuResult(value,product,unavailable=false) {
  const title=product?'Product found':unavailable?'Catalog unavailable':'SKU not found';
  const body=product?
    '<p class="sub">'+safe(product.name)+' · '+safe(product.sku)+'</p>'+
    '<div class="summary sku-quantity"><section><strong>Available at '+safe(inventory.branchName)+'</strong>'+
    '<small class="quiet">'+(product.quantity===0?'Not listed in Current stock':'Listed in Current stock')+'</small></section>'+
    '<strong class="sku-units">'+safe(product.quantity)+(product.quantity===1?' unit':' units')+'</strong></div>':
    '<p class="sub">'+(unavailable?'Could not check this SKU right now. Try again shortly.':
      'No catalog product matches <strong>'+safe(value.toUpperCase())+'</strong>. Enter the exact SKU to check.')+'</p>';
  modal.innerHTML='<section class="sku-result"><span class="pill">SKU lookup</span>'+
    '<button class="linkbtn close" type="button" data-action="close" aria-label="Close dialog">×</button>'+
    '<h2 id="modal-title">'+title+'</h2>'+body+
    '<div class="dialog-actions'+(product?'':' single-action')+'">'+btn('Close','close')+
    (product?btn('+ Add stock','sku-restock','primary',product.sku):'')+'</div></section>';
  modal.showModal();
}

function adjust(operation,sku) {
  const add=operation==='add';
  const opts=inventory.items.map(p=>'<option value="'+safe(p.sku)+'"'+(p.sku===sku?' selected':'')+'>'+safe(p.sku)+' · '+safe(p.name)+'</option>').join('');
  openDialog('Stock change',add?'Add stock':'Remove stock',
    '<label class="field-group">Product / SKU<select class="field" name="sku">'+opts+'</select></label>'+
    '<label class="field-group">Quantity to '+(add?'add':'remove')+'<input class="field" type="number" min="1" step="1" name="qty" value="1" required></label>'+
    '<div class="summary" aria-live="polite"><div>Current quantity <b id="qty-current"></b></div><div>After adjustment <b id="qty-next"></b></div></div>'+
    '<small class="quiet">This changes stock for '+safe(inventory.branchName)+' only.</small>',add?'Confirm addition':'Confirm removal',async(form,fields)=>{
      const result=await dataSource.adjustStock(operation,fields.get('sku'),Number(fields.get('qty')));
      if(page!=='stock'||!form.isConnected) return;
      inventory.items=inventory.items.map(p=>p.sku===result.sku?{...p,quantity:result.quantity}:p);
      modal.close(); drawStockRows(); flash(add?'Stock added.':'Stock removed.');
    });
  const form=modal.querySelector('form');
  function preview() {
    const old=itemCount(form.elements.sku.value);
    const n=form.elements.qty.valueAsNumber;
    const total=old+(add?n:-n);
    document.querySelector('#qty-current').textContent=old+' units';
    document.querySelector('#qty-next').textContent=Number.isSafeInteger(n)&&n>0&&Number.isSafeInteger(total)&&total>=0?total+' units':'—';
    error(form,'');
  }
  form.oninput=preview;preview();
}
function editEmployee(id) {
  const {employees,branches}=directory;
  const record=employees.find(p=>p.id===id);
  if(id&&!record) return;
  const opts=branches.map((name,i)=>'<option value="'+i+'"'+(i===record?.branch?' selected':'')+'>'+safe(name)+'</option>').join('');
  openDialog('Account access',record?'Edit employee':'Create employee',
    '<label class="field-group">Username<input class="field" name="username" required minlength="3" maxlength="30" value="'+safe(record?.username)+'"></label>'+
    '<label class="field-group">Assigned branch<select class="field" name="branch">'+opts+'</select></label>'+
    '<label class="field-group">'+(record?'New password (optional)':'Demo password')+
    '<input class="field" type="password" autocomplete="off" name="password" minlength="8" placeholder="'+(record?'Leave blank to keep current password':'At least 8 characters')+'"'+(record?'':' required')+'></label>'+
    '<small class="quiet">Demo only. Password fields are validated but never saved.</small>',record?'Save changes':'Create employee',async(form,fields)=>{
      await dataSource.saveEmployee(id,{
        username:String(fields.get('username')), branch:Number(fields.get('branch')), password:String(fields.get('password')??'')
      });
      const result=await dataSource.staffDirectory();
      if(page!=='admin'||!form.isConnected) return;
      directory=result;modal.close();drawAdmin();flash(record?'Employee updated.':'Employee created.');
    });
}
function deactivate(id) {
  const record=directory.employees.find(p=>p.id===id);
  if(!record) return;
  openDialog('Account access','Deactivate employee','<p class="sub">Deactivate <strong>'+safe(record.username)+'</strong>? Branch stock will not change.</p>',
    'Deactivate account',async(form)=>{
      await dataSource.deactivateEmployee(id);
      const result=await dataSource.staffDirectory();
      if(page!=='admin'||!form.isConnected) return;
      directory=result;modal.close();drawAdmin();flash('Employee deactivated.');
    });
}

function drawAnswer(result) {
  document.querySelector('#answer').innerHTML='<span class="eyebrow">Answer / demo data</span><h2>'+safe(result.title)+'</h2><p class="sub">'+safe(result.detail)+'</p>'+
    result.rows.map(r=>'<div class="row answer-row"><strong class="row">'+icon('status-dot','lookup')+safe(r.name)+'</strong><span class="state">'+safe(r.value)+'</span></div>').join('')+
    '<small class="quiet">Answers use the sample stock available when you ask.</small>';
}
function drawLookup() {
  main.innerHTML='<section class="lookup"><span class="pill">Public product lookup</span><h1>Find it before you go.</h1>'+
    '<p>Ask about a product or check which branch has it in stock.</p><div class="ornament" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></div>'+
    '<div class="lookup-main"><form id="lookup-form" class="search">'+icon('icon-search','lookup')+
    '<input name="question" aria-label="Your product or stock question" required maxlength="500" value="'+demoQuestion+'">'+
    '<button class="btn primary">Check stock</button></form><div class="chips">'+
    btn('What is in stock in Riyadh?','sample','','What is in stock in Riyadh?')+
    btn('Tell me about a product','sample','','Tell me about HB-MIC-5201')+
    btn('Which branch fits my list?','sample','','Which branch fits 2 HB-SCN-1601 and 1 HB-MIC-5201?')+
    '</div><div class="answer" id="answer" aria-live="polite"></div><small><a href="#staff">Staff sign-in</a></small></div></section>';
  const form = document.querySelector('#lookup-form');
  let queryVersion=0;
  form.onsubmit = async event=>{
    event.preventDefault();
    const version=++queryVersion;
    const answer=document.querySelector('#answer');
    answer.innerHTML='<p>Checking demo stock…</p>';
    try{
      const result=await dataSource.ask(form.elements.question.value);
      if(form.isConnected&&version===queryVersion) drawAnswer(result);
    }catch(err){
      if(form.isConnected&&version===queryVersion) drawAnswer({title:err.message,detail:'Try another question.',rows:[]});
    }
  };
  form.requestSubmit();
}
function refreshTheme() {
  const button=nav.querySelector('[data-action="theme"]');
  const focused=document.activeElement===button;
  setTheme(dark()?'light':'dark');
  drawNav();
  if(focused) nav.querySelector('[data-action="theme"]').focus();
  main.querySelectorAll('img[src*="icon-search"],img[src*="status-dot"]').forEach(image=>{
    const path=image.getAttribute('src'); const base=path.replace(/-dark(?=-icon-search|-status-dot)/,'');
    image.src=dark()?base.replace(/(?=-icon-search|-status-dot)/,'-dark'):base;
  });
}
document.addEventListener('click',async event=>{
  const target=event.target.closest('[data-action]');
  if(!target) return;
  const {action,value}=target.dataset;
  if(action==='theme') refreshTheme();
  else if(action==='signout'){
    target.disabled=true;
    try{await dataSource.logout();user=null;await route();main.focus();}
    catch{flash('Could not sign out. Try again.');target.disabled=false;}
  }
  else if(action==='close') modal.close();
  else if(action==='sample'&&page==='lookup'){
    const form=document.querySelector('#lookup-form');form.elements.question.value=value;form.requestSubmit();
  } else if(page==='stock'&&isStaff()&&action==='sku-restock'){
    modal.close();
    adjust('add',value);
  } else if(page==='stock'&&isStaff()&&(action==='add'||action==='remove')) adjust(action,value);
  else if(page==='admin'&&user?.role==='admin'){
    if(action==='create') editEmployee(0);
    else if(action==='edit') editEmployee(Number(value));
    else if(action==='deactivate') deactivate(Number(value));
  }
});
modal.addEventListener('cancel',event=>{if(modal.querySelector('button.primary:disabled'))event.preventDefault();});
document.querySelector('.skip').addEventListener('click',event=>{event.preventDefault();main.focus();});
window.addEventListener('hashchange',route);
dataSource.currentUser().then(current=>{user=current;}).catch(()=>{user=null;}).finally(route);
