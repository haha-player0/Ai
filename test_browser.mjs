// Simulated MV3 worker and top-frame event stream. No third-party website is contacted.
import fs from 'node:fs'
import vm from 'node:vm'
import assert from 'node:assert/strict'
const src=f=>fs.readFileSync('extension/'+f+'.js','utf8')
let data={},time=300000,check,overlay,handlers={},refresh
const noop=async()=>{}, listener={addListener:()=>{}}
const popup={url:'extension:popup.html'}
const location={hostname:'www.youtube.com',origin:'https://www.youtube.com',pathname:'/shorts/a'}
const tab={url:location.origin+location.pathname,tab:{id:5},frameId:0}
const api={runtime:{getURL:x=>'extension:'+x,onMessage:listener},
 storage:{session:{get:async()=>structuredClone(data),set:async x=>Object.assign(data,structuredClone(x)),clear:async()=>{data={}},remove:async k=>[].concat(k).forEach(id=>delete data[id])}},
 scripting:{registerContentScripts:noop,unregisterContentScripts:noop,executeScript:noop},permissions:{contains:async()=>true},
 alarms:{clear:noop,create:noop,onAlarm:listener},tabs:{query:async()=>[],onRemoved:listener,onUpdated:listener},action:{setBadgeText:noop,setBadgeBackgroundColor:noop}}
const env={chrome:api,URL,Date:{now:()=>time},importScripts:()=>{},TextEncoder,Blob,Response,DecompressionStream,atob}
vm.createContext(env)
vm.runInContext(src('bundle')+'\n'+src('model')+'\n'+(fs.existsSync('extension/page_data.js')?src('page_data'):'')+'\n'+src('page_net')+'\n'+src('worker'),env)
await env.command({op:'start',minutes:25,mode:'Belajar',wide:true},popup)
assert.equal(typeof (await env.command({op:'page',title:'Project templates'}, {url:'https://example.org/templates',tab:{id:9},frameId:0})).alert,'boolean')
const doc={hidden:false,addEventListener(){},documentElement:{append:h=>overlay=h},querySelectorAll:()=>[],
 createElement:()=>({dataset:{},style:{},remove(){overlay=null},attachShadow:()=>({querySelector:()=>({after(){}})})})}
const win={document:doc,location,history:{length:2},Date:env.Date,performance:{now:()=>time},
 chrome:{runtime:{id:1,sendMessage:m=>env.enqueue(()=>env.command(m,structuredClone(tab))),onMessage:{addListener:f=>refresh=f}}},
 addEventListener:(n,f)=>handlers[n]=f,setInterval:f=>{check=f;return 1},clearInterval(){}}
vm.createContext(win)
vm.runInContext(src('watch'),win)
const settle=()=>new Promise(r=>setImmediate(r))
await settle()
function move(path,manual=true){
 if(manual)handlers.wheel({type:'wheel',deltaY:70,isTrusted:true})
 location.pathname=path;tab.url=location.origin+path;time+=320;check()
}
move('/shorts/b',false);await settle()
assert(!data.f5)
for(let i=1;i<=6;i++){
 move('/shorts/'+i);await settle()
 assert.equal(data.f5.count,i)
 if(i===4)assert.equal(overlay.dataset.kind,'warn')
}
assert.equal(overlay.dataset.kind,'lock')
move('/watch',false);await settle();assert(!overlay)
move('/shorts/new',false);await settle();assert.equal(overlay.dataset.kind,'lock')
time+=121000;check();assert(!overlay)
await env.command({op:'pause'},popup);refresh({type:'refresh'});await settle()
move('/shorts/paused');await settle();assert(!overlay)
await env.command({op:'stop'},popup)
assert.equal(data.last.locks,1);assert.equal(data.last.warn,1)
assert(!JSON.stringify(data).includes('shorts'))

// The popup is absent during every transition. Only normal page events enter watch.js.
let video, nextId=10
const probe=()=>{
 let value
 refresh({type:'probe'},null,r=>value=r)
 return value
}
async function begin(domain,path){
 await env.command({op:'start',minutes:15,mode:'Belajar',wide:false},popup)
 location.hostname=domain;location.origin='https://'+domain;location.pathname=path
 tab.url=location.origin+path;tab.tab.id=++nextId
 video='blob:0'
 win.innerHeight=800
 doc.querySelectorAll=()=>video?[{currentSrc:video,closest:()=>null,
  getBoundingClientRect:()=>({width:320,height:640,top:80,bottom:720}),paused:true}]:[]
 vm.runInContext('delete globalThis.__dfActive',win)
 vm.runInContext(src('watch'),win)
 await settle()
 assert(probe().feed)
}
const event=(type,props={})=>handlers[type]({isTrusted:true,type,...props})
const advance=async(ms=110)=>{time+=ms;check();await settle()}
for(const [domain,path,exit] of [
 ['www.youtube.com','/shorts/','/watch'],
 ['www.instagram.com','/reel/','/profile/'],
 ['www.facebook.com','/reels/','/marketplace/']
]){
 await begin(domain,path+'a')
 const key='f'+nextId
 doc.hidden=true
 event('wheel',{deltaY:80});location.pathname=path+'b';await advance()
 doc.hidden=false;await advance()
 event('wheel',{deltaY:80,isTrusted:false});location.pathname=path+'c';await advance()
 event('keydown',{key:'ArrowDown',target:{closest:()=>true}})
 location.pathname=path+'d';await advance()
 for(let i=0;i<8;i++)event('wheel',{deltaY:50})
 await advance(1300)
 location.pathname=path+'e';await advance()
 assert(!data[key])
 // Four separate changes faster than a polling cycle.
 for(let i=1;i<=4;i++){
  event('keydown',{key:'ArrowDown'})
  time+=20;location.pathname=path+i
 }
 await advance()
 assert.equal(data[key].count,4);assert.equal(overlay.dataset.kind,'warn')
 location.pathname=exit;await advance()
 assert(!data[key]);assert(!overlay);assert(!probe().feed)
 await env.command({op:'stop'},popup)
}
await begin('www.tiktok.com','/foryou')
const key='f'+nextId
event('touchstart',{touches:[{clientY:550}]})
event('touchend',{changedTouches:[{clientY:100}]})
video='blob:1';await advance()
assert.equal(data[key].count,1)
event('wheel',{deltaY:90});video=null;await advance(320)
assert(probe().loading)
video='blob:2';await advance()
assert.equal(data[key].count,2)
event('click',{target:{closest:q=>q.includes('Next video')}})
video='blob:3';await advance()
assert.equal(data[key].count,3)
event('wheel',{deltaY:90});video='blob:4';await advance()
assert.equal(overlay.dataset.kind,'warn')
await env.command({op:'pause'},popup);refresh({type:'refresh'});await settle()
assert(!data[key]);assert(!probe().watching);assert(!overlay)
time+=300001;await advance()
assert(probe().feed)
event('wheel',{deltaY:90});video='blob:5';await advance()
assert.equal(data[key].count,1)
location.pathname='/shop';await advance();assert(!probe().feed);assert(!data[key])
time+=901000;await advance()
assert(!probe().watching)
assert.equal((await env.command({op:'status'},popup)).active,false)

// Opening the popup is optional. Its status should reflect only the selected tab.
await begin('www.youtube.com','/shorts/first')
move('/shorts/second');await settle()
let activeTab=nextId,poll
const fields=new Map()
const element=id=>{if(!fields.has(id))fields.set(id,{});return fields.get(id)}
const ui={document:{getElementById:element},Date:env.Date,setInterval:f=>poll=f,
 chrome:{storage:api.storage,runtime:{sendMessage:m=>env.command(m,popup)},
 tabs:{query:async()=>[{id:activeTab}],sendMessage:async id=>id===nextId?probe():null}}}
vm.runInNewContext(src('popup'),ui)
await settle()
assert.equal(element('sensor').textContent,'Deteksi otomatis aktif · 1 perpindahan')
activeTab++;poll();await settle()
assert.match(element('sensor').textContent,/belum terpantau/)
await env.command({op:'stop'},popup)
