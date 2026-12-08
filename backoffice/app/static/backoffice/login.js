'use strict';

const nav = document.querySelector('#nav');
const main = document.querySelector('main');
const footer = document.querySelector('footer');
const notice = document.querySelector('#notice');
const auth = window.createHBntoryAuthApi();
const { assets: assetPath, login, admin, employee } = document.currentScript.dataset;
const paths = { login, admin, stock: employee };
let user = null;
let noticeTimer;
let page = 'login';
let sessionCheckFailed = false;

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

const icon = (name,screen=page) => '<img src="'+assetPath+screen+(dark()?'-dark':'')+'-'+name+'.svg" alt="">';
const logo = '<span class="logo" aria-hidden="true"><i></i><i></i><i></i><i></i><i></i></span>';
const isStaff = () => user?.role === 'common';
const validSession = session => session?.role === 'common' || session?.role === 'admin';
const show = () => isStaff() ? 'stock' : user?.role === 'admin' ? 'admin' : 'login';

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
  const workspace = page==='stock'||page==='admin';
  nav.innerHTML = '<a class="brand" href="'+(paths[page] || '#staff')+'">'+logo+'HBntory</a>'+
    (workspace?'<span class="divider micro">Backoffice</span>':'')+
    '<span class="spread"></span>'+theme+
    (workspace?'<span class="pill hide-small">'+role+'</span><button class="linkbtn" data-action="signout">Sign out</button>':
      '<span class="micro hide-small">Staff access</span>');
}

async function route() {
  page = show();
  const destination = paths[page];
  if (destination && location.pathname !== destination && (!sessionCheckFailed || user)) {
    location.replace(destination);
    return;
  }
  drawNav();
  if(page==='stock'||page==='admin'){
    const employee = page==='stock';
    main.innerHTML='<section class="glass login-form"><div class="eyebrow">BACKOFFICE / STAFF</div>'+
      '<h1>'+(employee?'Staff workspace':'Access management')+'</h1>'+
      '<p>'+(employee?'Assigned branch: '+safe(user.branch.name):'Signed in as administrator.')+'</p>'+
      '<p>'+(employee?'The inventory page is not available here yet.':'The employee directory is not available here yet.')+'</p></section>';
  }else drawLogin();
  const labels={stock:'Staff workspace',admin:'Access management',login:'Staff access'};
  footer.innerHTML='<span>HBNTORY / '+labels[page].toUpperCase()+'</span><span>INVENTORY SYSTEM</span>';
  document.title='HBntory · '+labels[page];
}

function drawLogin() {
  main.innerHTML='<section class="login"><div class="login-hero"><div class="eyebrow">01 / Staff access</div>'+
    '<h1>Everything<br>in its place.</h1><p>Manage branch inventory from one workspace.</p>'+
    '<div class="shelves" aria-hidden="true">'+Array.from({length:4},()=>'<div class="shelf"><i></i><i></i><i></i></div>').join('')+'</div>'+
    '<strong class="micro" style="color:inherit">HBNTORY / BACKOFFICE</strong></div>'+
    '<section class="glass login-form"><div class="eyebrow">Backoffice</div><h2>Staff sign-in</h2><p>Use the account created by your administrator.</p>'+
    '<form id="login-form" class="form-grid"><label class="field-group">Username<input required name="username" class="field" autocomplete="username" placeholder="Enter your username"></label>'+
    '<label class="field-group">Password<input required name="password" class="field" type="password" autocomplete="current-password" placeholder="Enter your password"></label>'+
    '<p id="login-error" class="form-error" role="alert" hidden></p><button class="btn primary" type="submit">Sign in</button></form><p id="login-status" class="quiet login-status" role="status"></p>'+
    '</section></section>';
  const form=document.querySelector('#login-form');
  const submit=form.querySelector('button[type="submit"]');
  const status=document.querySelector('#login-status');
  const inputs=[form.elements.username,form.elements.password];
  if(sessionCheckFailed) status.textContent='Could not check your session. You can try signing in.';
  let pending=false;
  function showError(message) {
    error(form,message);
    for(const input of inputs) {
      if(message) input.setAttribute('aria-describedby','login-error');
      else input.removeAttribute('aria-describedby');
    }
  }
  form.addEventListener('input',()=>{ if(!pending) showError(''); });
  form.onsubmit = async event => {
    event.preventDefault();
    if(pending) return;
    const username=form.elements.username.value.trim();
    const password=form.elements.password.value;
    if(!username) {
      showError('Enter your username.');
      form.elements.username.focus();
      return;
    }
    pending=true;
    showError('');
    submit.disabled=true;
    for(const input of inputs) input.readOnly=true;
    form.setAttribute('aria-busy','true');
    submit.textContent='Signing in…';
    status.textContent='Checking sign-in…';
    let failed=false;
    try {
      const session=await auth.login(username,password);
      if(!validSession(session)) throw new Error('Unrecognized account role');
      user=session;
      sessionCheckFailed=false;
      await route();
      main.focus();
    } catch(err) {
      if(!form.isConnected) return;
      failed=true;
      showError(err?.code==='INVALID_CREDENTIALS'
        ? 'Username or password is incorrect.' : 'Could not sign in. Try again.');
      form.elements.password.value='';
    } finally {
      pending=false;
      for(const input of inputs) input.readOnly=false;
      submit.disabled=false;
      submit.textContent='Sign in';
      form.removeAttribute('aria-busy');
      status.textContent='';
      if(failed&&form.isConnected) form.elements.password.focus();
    }
  };
}

function error(form,message) {
  const alert = form.querySelector('.form-error');
  alert.textContent = message;
  alert.hidden = !message;
}
function refreshTheme() {
  setTheme(dark()?'light':'dark');
  drawNav();
  nav.querySelector('[data-action="theme"]').focus();
}
document.addEventListener('click',async event=>{
  const target=event.target.closest('[data-action]');
  if(!target) return;
  const {action}=target.dataset;
  if(action==='theme') refreshTheme();
  else if(action==='signout'){
    if(target.disabled) return;
    target.disabled=true;
    target.textContent='Signing out…';
    try{await auth.logout();user=null;await route();main.focus();flash('Signed out.');}
    catch{flash('Could not sign out. Try again.');target.disabled=false;target.textContent='Sign out';}
  }
});
document.querySelector('.skip').addEventListener('click',event=>{event.preventDefault();main.focus();});
main.innerHTML='<p class="sub" role="status">Checking session…</p>';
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
