const $=id=>document.getElementById(id)
const sites=['youtube.com','instagram.com','facebook.com','tiktok.com'].map(h=>'https://*.'+h+'/*')
let current=null,busy=false
async function sensor(){
 const [tab]=await chrome.tabs.query({active:true,currentWindow:true})
 if(!tab?.id)return 'Tidak ada tab aktif'
 const probe=await chrome.tabs.sendMessage(tab.id,{type:'probe'},{frameId:0}).catch(()=>null)
 if(!probe?.watching)return 'Tab belum terpantau · cek izin atau muat ulang situs yang didukung'
 if(probe.loading)return 'Menunggu video feed'
 if(!probe.feed)return 'Tidak ada feed pendek terdeteksi'
 const id='f'+tab.id
 const f=(await chrome.storage.session.get(id))[id]
 const count=f&&f.time>=current?.until?f.count:0
 return 'Deteksi otomatis aktif · '+count+' perpindahan'
}
const fmt=t=>Math.floor(t/60)+':'+String(t%60).padStart(2,'0')
function tick(){
 if(!current)return
 const s=current,n=Date.now()
 if(n>=s.end){current=null;refresh();return}
 $('activity').textContent=s.mode+' · '+(s.pause>n?'Istirahat '+fmt(Math.ceil((s.pause-n)/1000)):'Fokus aktif')
 $('clock').textContent=fmt(Math.ceil((s.end-n)/1000))
 $('counter').textContent=s.warn+' peringatan · '+s.locks+' jeda feed · '+s.pages+' pengingat halaman'
 $('pause').textContent=s.pause>n?'Lanjut fokus':'Istirahat 5 menit'
 $('status').textContent=(s.wide?'Video pendek dan halaman HTTPS. ':'Video pendek saja. ')+(s.until>n?'Feed dibatasi '+Math.ceil((s.until-n)/1000)+' detik.':'Popup boleh ditutup.')
}
async function request(data){
 const r=await chrome.runtime.sendMessage(data)
 if(!r||r.error)throw Error(r?.error||'Tidak dapat menghubungi ekstensi.')
 return r
}
async function refresh(){
 const {s,last}=await request({op:'status'})
 current=s
 $('setup').hidden=!!s;$('live').hidden=!s
 $('last').textContent=last?'Sesi terakhir · '+last.minutes+' menit, '+last.warn+' peringatan, '+last.locks+' jeda feed, '+last.pages+' pengingat halaman.':''
 tick()
 $('sensor').textContent=!s?'':s.pause>Date.now()?'Deteksi dijeda':s.until>Date.now()?'Jeda feed aktif':await sensor()
}
function bind(id,fn){
 $(id).onclick=async()=>{
  if(busy)return
  busy=true;$(id).disabled=true;$('error').textContent=''
  try{await fn();await refresh()}catch(e){$('error').textContent=e.message}
  finally{busy=false;$(id).disabled=false}
 }
}
$('wide').onchange=()=>$('privacy').hidden=!$('wide').checked
bind('start',async()=>{
 if(!$('minutes').reportValidity())return
 const wide=$('wide').checked
 if(!await chrome.permissions.request({origins:wide?['https://*/*']:sites}))throw Error('Izin tidak diberikan. Sesi belum dimulai.')
 await request({op:'start',mode:$('mode').value,minutes:Number($('minutes').value),wide})
})
for(const op of ['stop','pause'])bind(op,()=>request({op}))
bind('forget',async()=>{
 await request({op:'stop'});await request({op:'forget'})
 const {origins}=await chrome.permissions.getAll()
 if(origins?.length)await chrome.permissions.remove({origins})
 $('wide').checked=false;$('privacy').hidden=true
})
bind('check',async()=>{
 const t=$('message').value.trim()
 if(!t)throw Error('Masukkan pesan terlebih dahulu.')
 const r=await classify('pesan',t)
 const allow=$('priority').checked||r.score<.55||r.i===0||current?.pause>Date.now()||/\b(segera|darurat|mendesak|emergency|urgent|sekarang|menit|igd|ambulans|kecelakaan|sesak|pingsan|kebakaran|dibajak|terkunci|pendarahan|terjebak|kritis|terluka)\b/i.test(t)
 $('answer').textContent=r.label+' · '+(allow?'Baca sekarang':'Bisa ditunda')+' · skor '+Math.round(100*r.score)+'%'
})
$('erase').onclick=()=>{$('message').value='';$('answer').textContent='';$('priority').checked=false}
refresh().catch(e=>$('error').textContent=e.message)
setInterval(()=>{
 if(current&&!busy)refresh().catch(()=>{$('sensor').textContent='Status belum tersedia'})
},1000)
