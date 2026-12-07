// Functional test of the actual page script with a small in-memory DOM.
// No user's browser, storage or real activity records are modified.
const fs = require('fs');
const vm = require('vm');
const assert = require('assert/strict');
const path = require('path');
const root = path.dirname(__dirname);
const html = fs.readFileSync(path.join(root,'index.html'),'utf8');
const data = JSON.parse(fs.readFileSync(path.join(root,'data.json'),'utf8'));
const program = data.programs.equipment2027;
const ids = new Map();
class Element {
  constructor(tag='div') { this.tag=tag; this.children=[]; this.attrs={}; this.events={}; this.style={}; this._text=''; this.parentElement=null;
    this.classList={add:(...x)=>this.classes(...x),remove:(...x)=>this.classes(...x.map(s=>'-'+s)),toggle:(x,on)=>{const has=this.className.split(' ').includes(x);this.classes((on===undefined?!has:on)?x:'-'+x);}};
  }
  get className(){return this.attrs.class||'';}
  set className(v){this.attrs.class=v;}
  classes(...names){const c=new Set(this.className.split(' ').filter(Boolean));for(const n of names){if(n.startsWith('-'))c.delete(n.slice(1));else c.add(n);}this.className=[...c].join(' ');}
  setAttribute(k,v){this.attrs[k]=String(v);if(k==='id')ids.set(v,this);if(k==='hidden')this.hidden=true;}
  get dataset(){const attribute=k=>'data-'+String(k).replace(/[A-Z]/g,x=>'-'+x.toLowerCase());return new Proxy({}, {get:(_,k)=>this.attrs[attribute(k)],set:(_,k,v)=>{this.setAttribute(attribute(k),v);return true;}});}
  get textContent(){return this._text+this.children.map(c=>typeof c==='string'?c:c.textContent).join('');}
  get firstChild(){return this.children[0]||null;}
  set textContent(v){this._text=String(v);this.children=[];}
  append(...nodes){for(const node of nodes.flat()){if(node instanceof Element)node.parentElement=this;this.children.push(node);}}
  after(node){const p=this.parentElement;if(!p)throw Error('Missing parent');const i=p.children.indexOf(this);p.children.splice(i+1,0,node);node.parentElement=p;}
  remove(){if(this.parentElement)this.parentElement.children=this.parentElement.children.filter(x=>x!==this);}
  addEventListener(name,fn){(this.events[name]??=[]).push(fn);}
  matches(selector){return selector.split(',').some(s=>{s=s.trim();if(s.startsWith('.'))return this.className.split(' ').includes(s.slice(1));if(s.startsWith('#'))return this.attrs.id===s.slice(1);if(s.startsWith('['))return s.slice(1,-1) in this.attrs;return this.tag===s;});}
  closest(selector){for(let e=this;e;e=e.parentElement)if(e.matches(selector))return e;return null;}
  all(){return this.children.flatMap(x=>x instanceof Element?[x,...x.all()]:[]);}
  querySelectorAll(s){return this.all().filter(x=>x.matches(s));}
  querySelector(s){return this.querySelectorAll(s)[0]||null;}
}
for(const m of html.matchAll(/<([a-z0-9]+)[^>]*\sid="([^"]+)"[^>]*>/g)){const e=new Element(m[1]);e.setAttribute('id',m[2]);if(m[0].includes(' hidden'))e.hidden=true;}
const document={createElement:t=>new Element(t),getElementById:id=>ids.get(id),events:{},addEventListener(n,f){(this.events[n]??=[]).push(f);}};
const storage=new Map();
const sandbox={document,Date,Math,Number,String,Object,Array,Set,Map,JSON,Infinity,URLSearchParams,location:{search:'?date=2027-01-09'},localStorage:{getItem:k=>storage.get(k)||null,setItem:(k,v)=>storage.set(k,v)},fetch:async()=>({ok:true,json:async()=>data})};
vm.createContext(sandbox);
const scripts=[...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m=>m[1]);
for(const script of scripts)new vm.Script(script);
vm.runInContext(scripts[0],sandbox);
function changeDate(date){const input=ids.get('pickDate');input.value=date;for(const f of input.events.change)f({target:input});}
function click(element){const event={target:element,preventDefault(){}};for(const fn of element.events.click||[])fn(event);for(const fn of document.events.click||[])fn(event);}
async function main(){
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(ids.get('saveNote').textContent,'');
  assert.equal(ids.get('pickDate').value,program.start);
  assert.equal(ids.get('equipmentPlan').hidden,false);
  let strength=0,cardio=0,rest=0;
  for(const [date,session] of Object.entries(program.sessions)){
    changeDate(date);
    const blocks=ids.get('blocks');
    assert(!ids.get('title').textContent.includes('завершён'),date);
    assert(ids.get('t-morning'),date+' morning');
    assert(ids.get('t-pushups'),date+' pushups');
    assert.equal(blocks.querySelectorAll('[data-plan-date]').length,31);
    assert(!blocks.textContent.includes('неделя 5 из 4'));
    assert(!blocks.textContent.includes('Таз высоко, макушку'), 'No textual technique in equipment cycle');
    if(session.kind==='S'){
      strength++;
      const workout=blocks.children.find(x=>x instanceof Element && x.dataset.task==='workout');
      const rows=workout.children.filter(x=>x instanceof Element && x.className==='ex');
      assert.equal(rows.length,6,date+' exercise count');
      assert(ids.get('t-warmup'));assert(ids.get('t-cooldown'));
      for(const row of rows)assert(row.querySelector('[data-yt]'),date+' video');
    }else if(session.kind==='K'){
      cardio++;assert(ids.get('title').textContent.includes(String(session.minutes)));
    }else rest++;
  }
  assert.deepEqual([strength,cardio,rest],[14,9,8]);
  changeDate('2027-01-09');
  const firstVideo=ids.get('blocks').querySelector('[data-yt]');
  click(firstVideo);
  const iframe=ids.get('blocks').querySelector('iframe');
  assert(iframe.attrs.src.includes(firstVideo.dataset.yt));
  click(firstVideo);assert.equal(ids.get('blocks').querySelector('iframe'),null);
  const push=ids.get('blocks').children.find(x=>x instanceof Element && x.dataset.task==='pushups');
  click(push.all().find(x=>x.tag==='button' && x.textContent==='+10'));
  assert.deepEqual(JSON.parse(storage.get('fitplan-push'))['2027-01-09'],[10]);
  changeDate('2026-12-06');
  assert(ids.get('title').textContent.includes('Силовая C'));
  assert(ids.get('f-workout').textContent.includes('61 мин'));
  assert(ids.get('f-steps').textContent.includes('22'));
  changeDate('2027-02-08');assert(ids.get('blocks').textContent.includes('Итоги месяца'));
  changeDate('2027-02-09');assert(ids.get('title').textContent.includes('завершён'));
  click(ids.get('equipmentPlan'));assert.equal(ids.get('pickDate').value,program.start);
  changeDate('2027-02-31');assert.equal(ids.get('pickDate').value,'2027-02-31');assert(ids.get('title').textContent.includes('Силовая A'));
  console.log('PASS: all 31 dates, 14 strength / 9 cardio / 8 recovery, 6 exercises per strength session, video player, daily pushup storage, calendar navigation, cycle boundaries and December activity history');
}
main().catch(e=>{console.error(String(e.stack).slice(0,2000));process.exitCode=1;});
