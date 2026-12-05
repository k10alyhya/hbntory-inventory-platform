'use strict';

// Preview data only. Replace this adapter when the Flask API is ready.
(() => {
  const branches = ['Riyadh North', 'Riyadh South', 'Jeddah Center'];
  const catalog = [
    {sku:'HB-SCN-1601', name:'Barcode Scanner USB', icon:'SC'},
    {sku:'HB-MIC-5201', name:'USB Classroom Microphone', icon:'MI'},
    {sku:'HB-MOU-1042', name:'Wireless Mouse', icon:'MO'},
    {sku:'HB-DCK-3012', name:'USB-C Docking Station', icon:'DK'},
    {sku:'HB-KEY-2088', name:'Mechanical Keyboard', icon:'KB'},
    {sku:'HB-LAP-1001', name:'Laptop', icon:'LP'},
    {sku:'HB-CBL-2120', name:'USB-C Charging Cable', icon:'CB'}
  ];
  const stock = [
    Object.fromEntries(catalog.map((p,i)=>[p.sku,[18,7,24,3,11,0,0][i]])),
    {[catalog[0].sku]:6,[catalog[5].sku]:4},
    {[catalog[2].sku]:5}
  ];
  let employees = [
    {id:1, username:'noor.h', branch:0},
    {id:2, username:'salem.m', branch:1},
    {id:3, username:'lina.s', branch:2}
  ];
  const inactiveNames = new Set();
  let nextId = 4;
  function lookupResult(question) {
    const query=question.toLowerCase();
    if(/\b(unavailable|simulate error)\b/.test(query)) return {title:'Stock information is temporarily unavailable.', detail:'Demo service error. Try again or ask another question.', rows:[]};
    const aliases=[/barcode|scanner/,/microphone|\bmic\b/,/mouse/,/dock/,/keyboard/,/laptop/,/charging cable|usb-c cable/];
    const products=catalog.filter((p,i)=>query.includes(p.sku.toLowerCase())||aliases[i].test(query));
    if(products.length>1){
      const demand=products.map(p=>{
        const token=p.sku.toLowerCase();
        const i=query.indexOf(token);
        const prefix=i<0?'':query.slice(Math.max(0,i-15),i);
        return {p,qty:Number(prefix.match(/(\d+)\s*(?:x\s*)?$/)?.[1]??1)};
      });
      const matches=branches.flatMap((name,i)=>demand.every(({p,qty})=>(stock[i][p.sku]??0)>=qty)?[{name,value:'Full list'}]:[]);
      return {title:matches.length?'A branch can cover this list.':'No single demo branch covers this list.',detail:demand.map(({p,qty})=>qty+' × '+p.name).join(' · '),rows:matches};
    }
    if(products.length===1) {
      const p=products[0];
      const qty=Number(query.match(/(?:^|\s)(\d+)(?=\s)/)?.[1]??1);
      const detail=p.name+' · '+p.sku;
      if(/tell me|about|detail/.test(query)) return {title:p.name,detail:'Demo catalog · '+p.sku,rows:[]};
      const matches=branches.flatMap((name,i)=>{
        const value=stock[i][p.sku]??0; return value>=qty?[{name,value:value+' units'}]:[];
      });
      return {title:matches.length===2?'Two branches have enough stock.':matches.length?matches.length+' '+(matches.length===1?'branch has':'branches have')+' enough stock.':'No demo branch has enough stock.',detail,rows:matches};
    }
    const ids=branches.flatMap((name,i)=>query.includes(name.toLowerCase())?[i]:[]);
    if(!ids.length&&query.includes('riyadh')) ids.push(0,1);
    if(!ids.length&&query.includes('jeddah')) ids.push(2);
    if(ids.length) return {title:'Available demo stock',detail:ids.map(i=>branches[i]).join(' · '),
      rows:ids.flatMap(i=>catalog.filter(p=>stock[i][p.sku]>0).map(p=>({name:branches[i]+' · '+p.name,value:stock[i][p.sku]+' units'})))};
    return {title:'No matching product or branch found.',detail:'Try a demo product such as HB-SCN-1601 or a branch such as Riyadh North.',rows:[]};
  }

  let activeUser = null;
  const fail = message => { throw new Error(message); };
  function requireRole(role) {
    if (activeUser?.role !== role) fail('You cannot use this demo action.');
  }
  const copy = item => ({...item});
  window.HBntoryData = Object.freeze({
    async login(username,password) {
      const name = username.trim().toLowerCase();
      const employee = employees.find(p=>p.username===name);
      if (password!=='demo1234'||(name!=='admin'&&!employee)) fail('Username or demo password is incorrect.');
      activeUser = name==='admin'?{role:'admin'}:{role:'common',branch:employee.branch};
      return copy(activeUser);
    },
    async logout() { activeUser = null; },
    async currentUser() { return activeUser ? copy(activeUser) : null; },
    async inventory() {
      requireRole('common');
      return {branchName:branches[activeUser.branch], items:catalog.map(p=>({...p,quantity:stock[activeUser.branch][p.sku]??0}))};
    },
    async lookupSku(value) {
      requireRole('common');
      const sku=value.trim().toUpperCase();
      const product=catalog.find(p=>p.sku===sku);
      if (!product) return null;
      return {...product,quantity:stock[activeUser.branch][sku]??0};
    },
    async adjustStock(action,sku,quantity) {
      requireRole('common');
      if (!['add','remove'].includes(action)||!catalog.some(p=>p.sku===sku)||!Number.isSafeInteger(quantity)||quantity<=0) fail('Enter a valid product and a positive whole number.');
      const branchStock=stock[activeUser.branch];
      const old=branchStock[sku]??0;
      if (action==='remove'&&quantity>old) fail('Insufficient stock. Only '+old+' units are available.');
      const next=old+(action==='add'?quantity:-quantity);
      if (!Number.isSafeInteger(next)) fail('That quantity is too large.');
      branchStock[sku]=next;
      return {sku,quantity:next};
    },
    async staffDirectory() {
      requireRole('admin');
      return {employees:employees.map(copy),branches:[...branches]};
    },
    async saveEmployee(id,fields) {
      requireRole('admin');
      const current=employees.find(p=>p.id===id);
      const username=fields.username.trim().toLowerCase();
      const branch=fields.branch;
      if (id&&!current) fail('Employee not found.');
      if (username.length<3||username.length>30||!Number.isInteger(branch)||!branches[branch]) fail('Enter a valid username and branch.');
      if ((!current||fields.password)&&fields.password.length<8) fail('Use a demo password of at least 8 characters.');
      if (username==='admin'||inactiveNames.has(username)||employees.some(p=>p.username===username&&p.id!==id)) fail('This username is already in use.');
      if (current) Object.assign(current,{username,branch});
      else employees.push({id:nextId++,username,branch});
    },
    async deactivateEmployee(id) {
      requireRole('admin');
      const current=employees.find(p=>p.id===id);
      if (!current) fail('Employee not found.');
      inactiveNames.add(current.username);
      employees=employees.filter(p=>p.id!==id);
    },
    async ask(question) {
      const value=question.trim();
      if (!value||value.length>500) fail('Enter a question between 1 and 500 characters.');
      await new Promise(resolve=>setTimeout(resolve,280));
      return lookupResult(value);
    }
  });

})();
