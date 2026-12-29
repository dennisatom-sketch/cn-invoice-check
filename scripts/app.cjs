const {chromium}=require('playwright'),fs=require('fs'),cp=require('child_process'),path=require('path'),crypto=require('crypto')
const {url,fill}=require('./form.cjs')
const src=path.resolve(process.argv[2]),dir=path.join(path.dirname(src),'官网记录-'+crypto.createHash('sha256').update(fs.readFileSync(src)).digest('hex').slice(0,10))
fs.mkdirSync(dir,{recursive:true,mode:0o700})
function sync(){return JSON.parse(cp.execFileSync(process.env.PY||'python3',[path.join(__dirname,'ledger.py'),src,dir],{encoding:'utf8'}))}
const tickets=sync(),file=r=>path.join(dir,r.no+'.json')
const todo=tickets.filter(r=>!fs.existsSync(file(r)))
console.log('结果目录',dir,'待处理',todo.length)
async function main(){
 if(!todo.length)return
 const b=await chromium.launch({channel:'chrome',headless:false,args:['--window-size=1240,900']})
 try{
 const ctx=await b.newContext({viewport:null}),p=await ctx.newPage()
 p.setDefaultTimeout(6000)
 const cursor=path.join(dir,'当前进度.txt')
 let saved=''; let pos=Math.max(0,todo.findIndex(t=>t.no===(fs.existsSync(cursor)?fs.readFileSync(cursor,'utf8').trim():'')))
 while(todo.length){
  const ticket=todo[pos]
  fs.writeFileSync(cursor,ticket.no)
  console.log('正在填写尾号',ticket.no.slice(-4))
  await p.goto(url,{waitUntil:'domcontentloaded',timeout:30000})
  await fill(p,ticket)
  const options=['信息一致','已作废','已红冲','不一致','查无此票','其他／待复核','下一张 →','退出助手','← 上一张']
  const choice=await p.evaluate(({ticket,options,index,total,remaining,saved})=>{
   const host=document.createElement('div')
   host.style.cssText='position:fixed;left:8px;bottom:8px;z-index:2147483647'
   document.body.append(host)
   const root=host.attachShadow({mode:'open'})
   root.innerHTML='<style>div{font:14px system-ui;background:#12384a;color:white;padding:12px;border-radius:12px;box-shadow:0 2px 14px #0003}button{font:14px system-ui;border:0;padding:7px;margin:5px 3px 0;background:#e7f4f1;color:#12384a;border-radius:6px;cursor:pointer}button:hover{background:#98e6cc}</style><div><strong></strong><br>填写验证码，点击官网「查验」。点击下方结果即保存并切票，请保留官网回执。<br></div>'
   const box=root.querySelector('div')
   root.querySelector('strong').textContent='本地助手  '+index+' / '+total+'　尾号 '+ticket.no.slice(-4)+'　'+ticket.date+'　¥'+ticket.amount
   const msg=document.createElement('p')
   msg.style.cssText='color:#ffda69;margin:5px'
   msg.textContent=saved+'　待处理 '+remaining+' 张'
   box.prepend(msg)
   return new Promise(resolve=>options.forEach((name,i)=>{
    if(i===6)box.append(document.createElement('br'))
    const btn=document.createElement('button');btn.textContent=name
    if(i===6)btn.style.cssText='background:#ffda69;font-weight:bold;padding:9px 20px'
    if(i===7)btn.style.cssText='float:right;background:transparent;color:#ffd2c7'
    if(i===8){box.append(btn);box.append(' 切票不保存结果，仍列为待查验')}
    btn.onclick=e=>{if(!e.isTrusted)return
     if(i===7&&btn.textContent!=='确认退出'){btn.textContent='确认退出';msg.textContent='再次点击确认退出，当前票仍待查。';setTimeout(()=>btn.textContent=name,4000);return}
     if((i===6||i===8)&&remaining===1){msg.textContent='只剩这一张待处理';return}
     host.remove();resolve(i)}
    if(i!==8)box.append(btn)
   }))
  },{ticket,options,index:tickets.indexOf(ticket)+1,total:tickets.length,remaining:todo.length,saved})
  if(choice===7)break
  if(choice===6||choice===8){pos=(pos+(choice===6?1:-1)+todo.length)%todo.length;continue}
  if(new URL(p.url()).origin!==new URL(url).origin)throw Error('已离开官网')
  const image=ticket.no+'.png'
  let shot=true
  try{await p.screenshot({path:path.join(dir,image)})}catch{shot=false}
  fs.writeFileSync(file(ticket),JSON.stringify({ticket,image:shot?image:null,time:new Date().toLocaleString('zh-CN'),status:options[choice]}),{flag:'wx'})
  sync()
  saved='已保存尾号 '+ticket.no.slice(-4)+' · '+options[choice]+(shot?' · 截图及 Excel 已写入':' · 截图失败，Excel 已写入')
  console.log(saved)
  if(todo.length===1)await p.evaluate(text=>{const el=document.createElement('div');el.style.cssText='position:fixed;inset:0;background:#12384a;color:white;z-index:2147483647;padding:15%;font:20px system-ui';el.textContent=text+'。全部标注已保存，可关闭窗口。';document.body.append(el)},saved)
  todo.splice(pos,1);if(pos>=todo.length)pos=0
 }
 if(!todo.length&&!p.isClosed())await p.waitForEvent("close",{timeout:0})
 }finally{await b.close()}
}
main().catch(e=>{console.error('已停止，重新启动可继续。',e.message);process.exitCode=1})
