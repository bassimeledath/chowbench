const {chromium}=require('playwright')
const assert=require('node:assert/strict')
const url=require('node:url').pathToFileURL(process.cwd()+'/Buttercup.html').href
;(async()=>{
  const {identity}=await import('./chefs.mjs')
  for(const [model,animal] of [['GPT-6 Luna','panda'],['Claude Sonnet 5.5','fox'],['Gemini 3.8 Flash','rabbit'],['Muse Glimmer 1.5','tabby'],['Nemotron 3.5 Super VL','tabby']]){
    assert.equal(identity({model}).animal,animal)
  }
  const b=await chromium.launch({channel:'chrome'})
  try{
    const p=await b.newPage({viewport:{width:1200,height:920}})
    const errors=[]
    p.on('pageerror',e=>errors.push(e.message))
    await p.goto(url)
    for(const [i,k,animal] of [[0,'sol','panda'],[1,'opus','fox'],[2,'neon','rabbit'],[3,'flash','tabby']]){
      if(i){
        await p.locator('nav a').nth(i).click()
        await p.waitForFunction(a=>window.replay?.animal===a,animal,{timeout:8000})
      }
      assert.deepEqual(errors,[])
      const status=await p.evaluate(()=>{
        const {show,actions,duration,animal,model}=window.replay
        for(const a of actions){
          const frame=show((a.start+a.end)/2)
          if(!frame.call.startsWith(a.name+'(') || frame.tick<a.start_tick || frame.tick>a.end_tick)throw Error('replay desynchronized')
        }
        let result=show(duration)
        show(0)
        return {model,animal,result}
      })
      assert.equal(status.animal,animal)
      assert.equal(status.result.served,4)
      assert.equal(status.model,await p.locator('[aria-current]').textContent())
      console.log(status)
      await p.locator('#play').click()
      await p.waitForFunction(()=>+document.querySelector('#seek').value>.12)
      await p.locator('#play').click()
      await p.setViewportSize({width:390,height:844})
      assert(await p.evaluate(()=>document.documentElement.scrollWidth===innerWidth))
    }
    assert.deepEqual(errors,[])
  }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
