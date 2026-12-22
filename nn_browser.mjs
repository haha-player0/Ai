import fs from 'node:fs'
import vm from 'node:vm'
for(const file of ['bundle','model','page_data','page_net'])vm.runInThisContext(fs.readFileSync('extension/'+file+'.js','utf8'))
const rows=JSON.parse(fs.readFileSync(0,'utf8'))
const out=[]
for(const [t,h,url] of rows){
 const a=await classify('halaman',t,h),b=await neuralPage(t,h,new URL(url).pathname)
 const c=await pageAdvice(t,h,new URL(url).pathname);out.push([a.i,a.score,b.i,b.score,c.i,c.score])
}
console.log(JSON.stringify(out))
