importScripts('bundle.js','model.js','page_net.js')
try { importScripts('page_data.js') } catch { console.info('DeepFocus uses the baseline page model') }
const modes=['Belajar','Riset','Nonton']
const session=chrome.storage.session
const social=['youtube.com','instagram.com','facebook.com','tiktok.com']
const allowed=wide=>wide?['https://*/*']:social.map(h=>'https://*.'+h+'/*')
async function broadcast(){
 const tabs=await chrome.tabs.query({})
 await Promise.all(tabs.map(t=>chrome.tabs.sendMessage(t.id,{type:'refresh'}).catch(()=>{})))
}
async function detach(){
 await chrome.scripting.unregisterContentScripts({ids:['focus']}).catch(()=>{})
 await chrome.alarms.clear('finish');await chrome.alarms.clear('resume')
 await chrome.action.setBadgeText({text:''})
}
async function end(s){
 await detach()
 await session.clear()
 if(s)await session.set({last:{warn:s.warn,locks:s.locks,pages:s.pages,minutes:Math.round((Math.min(s.end,Date.now())-s.start)/60000)}})
 await broadcast()
}
async function command(m,sender){
 const {s,last}=await session.get(['s','last'])
 const now=Date.now()
 if(s&&now>=s.end){await end(s);return {active:false,last:(await session.get('last')).last}}
 const popup=sender.url===chrome.runtime.getURL('popup.html')
 if(m.op==='status')return {active:!!s,s,last}
 if(popup&&m.op==='forget'){await session.remove('last');return {}}
 if(popup&&m.op==='start'&&!s){
  if(!modes.includes(m.mode)||!Number.isInteger(m.minutes)||m.minutes<1||m.minutes>180)throw Error('Pilih 1–180 menit.')
  const matches=allowed(!!m.wide)
  if(!await chrome.permissions.contains({origins:matches}))throw Error('Izinkan situs yang dipilih untuk memulai.')
  await detach()
  await chrome.scripting.registerContentScripts([{id:'focus',matches,js:['watch.js'],persistAcrossSessions:false}])
  const next={start:now,end:now+m.minutes*60000,mode:m.mode,wide:!!m.wide,pause:0,until:0,warn:0,locks:0,pages:0}
  await session.set({s:next})
  await chrome.alarms.create('finish',{when:next.end})
  await chrome.action.setBadgeText({text:'ON'})
  await chrome.action.setBadgeBackgroundColor({color:'#086650'})
  const tabs=await chrome.tabs.query({url:matches})
  await Promise.all(tabs.map(t=>chrome.scripting.executeScript({target:{tabId:t.id},files:['watch.js']}).catch(()=>{})))
  await broadcast()
  return {active:true,s:next}
 }
 if(!s)return {active:false}
 if(popup&&m.op==='stop'){await end(s);return {active:false}}
 if(popup&&m.op==='pause'){
  s.pause=s.pause>now?0:Math.min(s.end,now+300000)
  if(s.pause){
   const keys=Object.keys(await session.get(null)).filter(k=>/^f[0-9]+$/.test(k))
   if(keys.length)await session.remove(keys)
  }
  await session.set({s})
  if(s.pause)await chrome.alarms.create('resume',{when:s.pause})
  else await chrome.alarms.clear('resume')
  await broadcast()
  return {active:true,s}
 }
 if(s.pause>now||!sender.tab||sender.frameId!==0)return {active:false}
 const url=new URL(sender.url),host=url.hostname.replace(/^www\./,'')
 if(url.protocol!=='https:'||(!s.wide&&!social.some(h=>host===h||host.endsWith('.'+h))))return {active:false}
 const id='f'+sender.tab.id
 if(m.op==='clear'){await session.remove(id);return {}}
 if(m.op==='move'){
  if(s.until>now)return {until:s.until}
  let f=(await session.get(id))[id]
  if(!f||f.host!==host||f.time<s.until)f={host,count:0}
  f.count++;f.time=now
  if(f.count===4)s.warn++
  if(f.count>=6){s.until=now+120000;s.locks++}
  await session.set({s,[id]:f})
  if(s.until>now)await broadcast()
  return {count:f.count,until:s.until}
 }
 if(m.op==='page'&&s.wide){
  const p=await pageAdvice(String(m.title||'').slice(0,320),host,url.pathname)
  const alert=p.score>=.75&&(p.i===3||p.i===4||(p.i===2&&s.mode!=='Nonton'))
  if(alert){s.pages++;await session.set({s})}
  return {alert,label:p.label,score:p.score}
 }
 return {}
}
// Serialize transitions so multiple tabs cannot overwrite the counters.
let chain=Promise.resolve()
function enqueue(fn){chain=chain.then(fn,fn);return chain}
chrome.runtime.onMessage.addListener((m,sender,reply)=>{
 enqueue(()=>command(m,sender)).then(reply,e=>reply({error:e.message}));return true
})
chrome.alarms.onAlarm.addListener(a=>enqueue(async()=>{
 const {s}=await session.get('s')
 if(s&&s.end<=Date.now())await end(s)
 else if(a.name==='resume')await broadcast()
}))
chrome.tabs.onRemoved.addListener(id=>session.remove('f'+id))
chrome.tabs.onUpdated.addListener((id,change)=>{
 if(change.url&&!/^https:\/\/([^/]+\.)?(youtube\.com\/shorts\/|instagram\.com\/reels?\/|facebook\.com\/reels?\/|tiktok\.com\/(?:foryou\/?)?(?:[?#]|$))/.test(change.url))session.remove('f'+id)
})
