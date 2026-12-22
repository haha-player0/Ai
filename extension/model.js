// Portable inference for the packaged public model. The service worker never fetches remote code.
const encoder=new TextEncoder(), cache=new Map()
function indexOfGram(token,width){
 const bytes=encoder.encode(token),n=bytes.length,mul=Math.imul
 let h=0
 for(let i=0;i<n;i+=4){
  let k=bytes[i]|bytes[i+1]<<8|bytes[i+2]<<16|bytes[i+3]<<24
  k=mul(k,0xcc9e2d51);k=mul(k<<15|k>>>17,0x1b873593)
  h^=k
  if(i+3<n)h=(mul(h<<13|h>>>19,5)+0xe6546b64)|0
 }
 h^=n;h=mul(h^h>>>16,0x85ebca6b);h=mul(h^h>>>13,0xc2b2ae35)
 return Math.abs(h^h>>>16)%width
}
async function unpack([shape,scale,b64]){
 const bytes=Uint8Array.from(atob(b64),c=>c.charCodeAt(0))
 const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'))
 const v=new Int8Array(await new Response(stream).arrayBuffer())
 if(v.length!==shape.reduce((a,b)=>a*b))throw Error('Bobot rusak')
 return Float64Array.from(v,x=>x*scale)
}
function encodeInput(t,host){
 const words=(t.toLowerCase().replace(/https?:\/\/\S+|www\.\S+|\S+@\S+|@[\w.]+|\b[\w.-]+\.(?:com|id|net|org|io|co|edu)(?:\/\S*)?/g,' tautan ')
 .replace(/\b(?:[01]?\d|2[0-3])[:.]\d{2}\b/g,' penandajam ').replace(/\+?\d[\d -]{5,}\d|\d+/g,' angka ')
 .match(/[\p{L}\p{N}_]+/gu)||[]).map(w=>Object.hasOwn(DF.base,w)?DF.base[w]:w)
 const body=words.join(' ').replaceAll('hari ini','hariini').split(' ').filter(w=>!DF.stop.includes(w)).join(' ')
 const tags=new Set(Object.entries(DF.groups).filter(([k,v])=>v.split(' ').some(w=>body.split(' ').includes(w))).map(([k])=>k))
 if(/\b(tidak|bukan|belum|jangan|ga|nggak|gak) (terlalu )?(urgent|mendesak|darurat|perlu buru|usah buru)\b/.test(body)){tags.delete('critical');tags.add('later')}
 if(/\b(angka (menit|detik|mnt|menitlagi)|sebentar lagi|last call|bentar lagi)\b/.test(body))tags.add('critical')
 if(tags.has('campaign'))tags.delete('critical')
 const cues=[...tags].sort().map(k=>'cue'+k).join(' ')
 return [body,cues,cues,host.split('.').filter(w=>!['id','co','org','net','com','www','app','io'].includes(w)).join(' ')].join(' ').trim()
}
function vector(x,width,idf){
 const counts=new Map()
 function add(str,offset=0){const k=indexOfGram(str,width)+offset;counts.set(k,(counts.get(k)||0)+1)}
 const words=x.split(/\s+/).filter(w=>Array.from(w).length>=2)
 words.forEach((w,i)=>{add(w);if(i)add(words[i-1]+' '+w)})
 for(const token of x.split(/\s+/)){
  const w=Array.from(' '+token+' ')
  for(let len=3;len<=5;len++){
   for(let i=0;i<=Math.max(0,w.length-len);i++)add(w.slice(i,i+len).join(''),width)
   if(len>=w.length)break
  }
 }
 const norms=[0,0]
 counts.forEach((n,i)=>{let v=Math.log1p(n)*idf[i];counts.set(i,v);norms[+(i>=width)]+=v*v})
 counts.forEach((v,i)=>counts.set(i,v*(i>=width ? .65 : 1)/(Math.sqrt(norms[+(i>=width)])||1)))
 return counts
}
function hint(x){
 const p=[/\b(cueacademic|learn|beginners?|courses?|lesson|lectures?|textbooks?|syllabus|oer)\b/,/\b(cueoffice|workflows?|kanban|tasks?|workspaces?)\b/,/\b(cuemedia|streaming|episodes?|trailers?)\b/,/\b(cuefeed|retweet|pinboard|tweets?|newsfeed)\b/,/\b(cuestore|checkout|shopping|shop|cart|buy)\b/,/\b(cueutility|faq|support|bantuan)\b/]
 const hits=p.map((r,i)=>r.test(x)?i:-1).filter(i=>i>=0)
 if(hits.includes(5)&&/\b(faq|help center|support|pusat bantuan)\b/.test(x))return 5
 return hits.length===1?hits[0]:-1
}
async function classify(task,text,host=''){
 const x=encodeInput(text,host)
 if(!x)return {label:'Tidak dikenal',score:0,i:-1}
 const id=task==='pesan'&&new Set(x.split(' ').filter(w=>DF.en.includes(w))).size<2?'indonesia':task
 const m=DF.specs[id]
 if(!cache.has(id))cache.set(id,Promise.all([unpack(m.idf),unpack(m.coef)]))
 const [idf,coef]=await cache.get(id),v=vector(x,m.width,idf)
 let z=m.bias.map((b,i)=>{v.forEach((n,k)=>b+=n*coef[i*2*m.width+k]);return b/m.temp})
 const max=Math.max(...z);z=z.map(n=>Math.exp(n-max))
 const sum=a=>a.reduce((a,b)=>a+b,0)
 const total=sum(z);z=z.map(n=>n/total)
 const counts=Object.hasOwn(m.hosts,host)?m.hosts[host]:null
 if(counts&&sum(counts)>=3&&!['youtube.com','facebook.com','instagram.com','tiktok.com'].includes(host))z=z.map((n,i)=>(n+m.strength*counts[i]/sum(counts))/(1+m.strength))
 if(m.intent){const h=hint(x);if(h>=0)z=z.map((n,i)=>(n+(i===h?m.intent:0))/(1+m.intent))}
 let i=m.cutoff&&z[0]>=m.cutoff?0:z.indexOf(Math.max(...z))
 if(task==='pesan'&&incident(x))i=0
 return {i,label:DF.labels[task][i],score:z[i]}
}
function incident(x){
 if(/\b(simulasi|latihan|risiko|pencegahan|bukan keadaan darurat|tidak mendesak)\b/.test(x))return false
 if(/\b(ambulans|pingsan|sesak|terjebak|pendarahan|kecelakaan|dibajak|igd|petugas medis|kritis|terluka)\b/.test(x))return true
 if(/\b(akun|password|sandi|rekening|kartu|transaksi|penarikan)\b/.test(x)&&/\b(tidak (saya |aku )?(kenali?|lakukan|minta)|mencurigakan|diganti orang|tanpa izin)\b/.test(x))return true
 if(x.includes('cuecampaign'))return false
 if(/\b(kurir|driver|pengemudi|ojek)\b/.test(x)&&/\b(salah alamat|salah lokasi|tidak ketemu|menunggu|sudah sampai|sudah tiba)\b/.test(x))return true
 const soon=/\b(angka|satu|dua|tiga|empat|lima|sepuluh|one|two|three|five|ten) (menit|mnt|minutes?|detik|seconds?)\b/
 return (soon.test(x)&&/\b(berangkat|mulai|dimulai|batal|gantiin|start|starts|leaves|tutup|kumpul|ditutup|deadline)\b/.test(x))||
 (/\b(ujian|sidang|kelas|rapat|wawancara)\b/.test(x)&&/\b(dimajukan|pindah|dipindahkan|dibatalkan)\b/.test(x)&&/\b(sekarang|langsung|segera|sudah|udah|menit)\b/.test(x))
}
