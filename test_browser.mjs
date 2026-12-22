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
 storage:{session:{get:async()=>structuredClone(data),set:async x=>Object.assign(data,structuredClone(x)),clear:async()=>{data={}},remove:async k=>delete data[k]}},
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
 chrome:{runtime:{id:1,sendMessage:m=>env.command(m,tab),onMessage:{addListener:f=>refresh=f}}},
 addEventListener:(n,f)=>handlers[n]=f,setInterval:f=>{check=f;return 1},clearInterval(){}}
vm.createContext(win)
vm.runInContext(src('watch'),win)
const settle=()=>new Promise(r=>setImmediate(r))
await settle()
function move(path,manual=true){
 if(manual)handlers.wheel({deltaY:70,isTrusted:true})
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
