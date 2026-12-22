// The frozen two-hidden-layer network uses vocabulary lookup and separate TF-IDF normalization.
let pageParams
async function neuralPage(title,host,path){
 if(!pageParams)pageParams=Promise.all(PAGE_NET.weights.map(unpack)).then(weights=>({
  weights,dict:PAGE_NET.vocab.map(([ids])=>new Map(ids.map((k,i)=>[k,i]))) }))
 const {weights,dict}=await pageParams
 const parts=path.toLowerCase().split('/').slice(0,5).filter(t=>PAGE_NET.routes.includes(t))
 const x=[encodeInput(title,host),...parts.map(t=>'path'+t)].join(' ').trim()
 const tokens=x.split(/\s+/).filter(Boolean)
 const words=x.match(/[\p{L}\p{N}_]{2,}/gu)||[]
 const sets=[new Map(),new Map()]
 function include(k,t){
  const id=dict[k].get(indexOfGram(t,4294967296))
  if(id!==undefined)sets[k].set(id,(sets[k].get(id)||0)+1)
 }
 words.forEach((w,i)=>{include(0,w);if(i)include(0,words[i-1]+' '+w)})
 for(const token of tokens){
  const w=Array.from(' '+token+' ')
  for(let l=3;l<=5;l++){
   for(let i=0;i<=Math.max(0,w.length-l);i++)include(1,w.slice(i,i+l).join(''))
   if(l>=w.length)break
  }
 }
 let values=new Map(),offset=0
 sets.forEach((counts,k)=>{
  const [,idf]=PAGE_NET.vocab[k]
  let norm=0
  counts.forEach((n,i)=>{const v=(1+Math.log(n))*idf[i];norm+=v*v;counts.set(i,v)})
  counts.forEach((n,i)=>values.set(i+offset,n/Math.sqrt(norm)))
  offset+=idf.length
 })
 let a
 weights.forEach((layer,k)=>{
  a=PAGE_NET.bias[k].slice()
  values.forEach((n,i)=>{for(let j=0;j<a.length;j++)a[j]+=n*layer[i*a.length+j]})
  values=a.map(Math.tanh)
 })
 const i=a.indexOf(Math.max(...a))
 const score=1/a.reduce((s,n)=>s+Math.exp((n-a[i])/PAGE_NET.temperature),0)
 return {i,score,label:DF.labels.halaman[i]}
}

// Retain the original calibrated domain prior where it actually has training support.
async function pageAdvice(title,host,path){
 if(typeof PAGE_NET==='undefined')return classify('halaman',title,host)
 const freq=DF.specs.halaman.hosts[host]
 if(Array.isArray(freq)&&freq.reduce((s,n)=>s+n,0)>=3&&!['youtube.com','facebook.com','instagram.com','tiktok.com'].includes(host))return classify('halaman',title,host)
 return neuralPage(title,host,path)
}
