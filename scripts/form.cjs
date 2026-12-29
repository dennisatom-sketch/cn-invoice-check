const url='https://inv-veri.chinatax.gov.cn/';
async function fill(p,r){
 const a=p.locator('input:visible'), n=a.nth(1),d=p.getByPlaceholder('YYYYMMDD'),m=a.nth(3);
 await d.waitFor({timeout:15000})
 if(new URL(p.url()).origin!==new URL(url).origin||await a.count()!=5) throw Error('官网页面或输入框已变更')
 const start=performance.now()
 await n.fill(r.no);await n.press('Tab')
 await p.getByText(/价税合计/).first().waitFor({timeout:3500})
 await d.fill(r.date);await d.press('Enter')
 await m.fill(r.amount);await a.last().focus()
 const vals=await a.evaluateAll(xs=>xs.map(x=>x.value))
 console.log('表单回读',vals.slice(0,4).map((x,i)=>i===1?x.slice(-4):x),Math.round(performance.now()-start),'ms')
 if(vals[1]!==r.no||vals[2].replace(/\D/g,'')!==r.date||!vals[3]||Number(vals[3].replaceAll(',',''))!==Number(r.amount))throw Error('字段回读不符')
}
module.exports={url,fill}
