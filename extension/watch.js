(()=>{
 if(globalThis.__dfActive){globalThis.__dfActive();return}
 const send=m=>chrome.runtime.sendMessage(m).catch(()=>({}))
 let s=null,host=null,box=null,prev=null,gesture=0,seen='',loop,previousY,epoch=0,missingSince=null
 const domain=location.hostname.replace(/^www\./,'')
 const is=h=>domain===h||domain.endsWith('.'+h)
 function feed(){
  const path=location.pathname
  let found
  if(is('youtube.com'))found=path.match(/^\/shorts\/([\w-]+)/)
  if(is('instagram.com')||is('facebook.com'))found=path.match(/^\/reels?\/([\w-]+)/)
  if(found)return found[1]
  if((is('tiktok.com')&&/^\/(?:foryou\/?)?$/.test(path))||((is('instagram.com')||is('facebook.com'))&&/^\/reels?\/?$/.test(path))){
   const v=[...document.querySelectorAll('video')].find(v=>{const b=v.getBoundingClientRect();return b.width>100&&b.height>100&&b.top<innerHeight*.5&&b.bottom>innerHeight*.5})
   // Keep the previous item while a virtualized feed swaps video elements.
   const link=v?.closest('article,[data-e2e="recommend-list-item-container"]')?.querySelector('a[href*="/video/"],a[href*="/reel/"],a[href*="/reels/"]')
   return link?.href?.split(/[?#]/)[0]||v?.currentSrc||undefined
  }
  return null
 }
 function hide(){host?.remove();host=box=null}
 function overlay(type,title,detail){
  hide()
  host=document.createElement('div')
  const lock=type==='lock'
  host.style.cssText='all:initial!important;position:fixed!important;z-index:2147483647!important;display:grid!important;place-items:center!important;'+(lock?'inset:0!important;background:#092b29f7!important;':'right:16px!important;bottom:18px!important;')
  const root=host.attachShadow({mode:'closed'})
  root.innerHTML='<style>section{font:16px/1.5 system-ui;background:white;color:#123830;max-width:min(345px,78vw);padding:22px;border-radius:18px;box-shadow:0 7px 42px #0003;border:1px solid #b6d7d0}b{color:#04745c}h2{font-size:21px;line-height:1.2}button{padding:11px;color:white;border:0;border-radius:10px;font:600 15px system-ui;background:#086650;margin:4px;cursor:pointer}button+button{background:#ebf3ef;color:#154236}</style><section role="alert"><b>◉ DeepFocus</b><h2></h2><p></p><button>Kembali</button></section>'
  root.querySelector('h2').textContent=title;box=root.querySelector('p');box.textContent=detail
  const back=root.querySelector('button')
  back.textContent=history.length>1?'Kembali':'Keluar dari halaman'
  back.onclick=()=>{if(history.length>1)history.back();else location.assign('about:blank')}
  if(!lock){
   const b=document.createElement('button')
   b.textContent=type==='warn'?'Lanjut sekali':'Abaikan'
   b.onclick=hide;back.after(b)
  }
  host.dataset.kind=type;document.documentElement.append(host)
 }
 const active=()=>s&&s.end>Date.now()&&s.pause<=Date.now()
 function input(e){
  if(!e.isTrusted||!active()||document.hidden||s.until>Date.now())return
  if(e.target?.closest?.('input,textarea,[contenteditable=true],[role=dialog]'))return
  if(e.ctrlKey||e.metaKey||e.altKey)return
  if(e.type==='click'&&!e.target?.closest?.(
   '#navigation-button-down,#navigation-button-up,[data-e2e="arrow-right"],[data-e2e="arrow-left"],button[aria-label="Next video" i],button[aria-label="Previous video" i],[role="button"][aria-label="Video berikutnya" i],[role="button"][aria-label="Video sebelumnya" i]'
  ))return
  if(e.type==='keydown'&&!['ArrowDown','ArrowUp','PageUp','PageDown'].includes(e.key))return
  if(e.type==='wheel'&&Math.abs(e.deltaY)<8)return
  // Flush a pending navigation before a second gesture arrives between polls.
  if(e.type!=='touchend')check()
  if(!prev)return
  if(e.type==='touchstart'){previousY=e.touches[0]?.clientY;return}
  if(e.type==='touchend'&&!(Math.abs(previousY-e.changedTouches[0]?.clientY)>40))return
  gesture=performance.now()+1250
 }
 function check(){
  if(!active()){hide();gesture=0;return}
  if(document.hidden)return
  const item=feed()
  if(item===undefined&&prev){
   missingSince??=performance.now()
   if(performance.now()-missingSince<1250&&s.until<=Date.now())return
  }
  missingSince=null
  if(item||(item===undefined&&s.until>Date.now())){
   seen=''
   if(s.until>Date.now()){
    if(host?.dataset.kind!=='lock')overlay('lock','Saatnya kembali fokus','')
    box.textContent='Feed dijeda '+Math.ceil((Math.min(s.until,s.end)-Date.now())/1000)+' detik. Halaman lain tetap bisa dipakai.'
    document.querySelectorAll('video').forEach(v=>{if(!v.paused)v.pause()})
   }else if(host?.dataset.kind==='lock'||host?.dataset.kind==='page')hide()
   if(item&&prev&&item!==prev&&gesture>performance.now()&&s.until<=Date.now()){
    const token=epoch
    send({op:'move'}).then(r=>{
     if(token!==epoch||!active()||feed()===null)return
     if(r.until>Date.now()){s.until=r.until;check()}
     else if(r.count===4)overlay('warn','Sudah empat kali berpindah','Berhenti dulu? Dua perpindahan lagi akan menjeda feed selama dua menit.')
    })
   }
   if(item!==prev)gesture=0
   prev=item
  }else{
   if(prev){prev=null;gesture=0;hide();send({op:'clear'})}
   // Mixed-use platforms are not classified by app name, including profiles and shops.
   if(!s.wide||['youtube.com','instagram.com','facebook.com','tiktok.com'].some(is))return
   const key=location.origin+location.pathname
   if(seen!==key&&document.title){
    seen=key;hide();const token=epoch
    send({op:'page',title:document.title.slice(0,320)}).then(r=>{
     if(token===epoch&&active()&&seen===key&&r.alert)overlay('page','Masih sesuai tujuan?','Perkiraan kategori · '+r.label+'. Halaman tetap bisa Anda lanjutkan.')
    })
   }
  }
 }
 async function refresh(){
  const token=++epoch
  clearInterval(loop);hide();missingSince=null;previousY=undefined;prev=null;gesture=0;seen=''
  const result=await send({op:'status'})
  if(token!==epoch)return
  s=result.active?result.s:null
  if(!s)return
  check();loop=setInterval(()=>{if(!chrome.runtime?.id||s.end<=Date.now()){clearInterval(loop);hide();s=null}else check()},100)
 }
 globalThis.__dfActive=refresh
 for(const event of ['wheel','touchstart','touchend','keydown','click'])addEventListener(event,input,{capture:true,passive:true})
 document.addEventListener('visibilitychange',()=>{gesture=0;if(!document.hidden)check()})
 chrome.runtime.onMessage.addListener((m,_,reply)=>{
  if(m.type==='refresh')refresh()
  if(m.type==='probe'){
   const item=active()?feed():null
   reply({feed:!!item,loading:item===undefined,watching:!!active()})
  }
 })
 refresh()
})()
