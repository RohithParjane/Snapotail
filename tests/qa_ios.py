import asyncio
from playwright.async_api import async_playwright
exec(open('/tmp/qa_desktop.py').read().split('R=[]')[0])
RES=[]
def r(n,c,i=''): RES.append(bool(c));print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx=await b.new_context(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,service_workers='block')
    await ctx.route('https://app.test/**',serve);pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D',timeout=20000)
    mov=open('/tmp/clip_iphone.mov','rb').read()
    for label,mime,name in [('QuickTime .mov (video/quicktime)','video/quicktime','IMG_0042.mov'),('.MOV with empty type','','IMG_0043.MOV')]:
      n=await pg.evaluate("""async([b64,mime,name])=>{const bin=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));const f=new File([bin],name,{type:mime});const before=Object.values(__snap.VID||{}).length;const ids=await __snap.importFiles([f]);return ids.length}""",[__import__('base64').b64encode(mov).decode(),mime,name]) if await pg.evaluate("!!__snap.importFiles") else None
      r('Adds '+label,n==1,n)
    reel=__import__('base64').b64encode(open('/tmp/iphone_reel.MOV','rb').read()).decode()
    await pg.evaluate("document.querySelector('[data-a=reel]')?.click()")
    await pg.evaluate("""async(b64)=>{const bin=Uint8Array.from(atob(b64),c=>c.charCodeAt(0));const f=new File([bin],'IMG_0099.MOV',{type:''});await __snap.reelFromFile(f)}""",reel)
    S=await pg.evaluate("__snap.RS.reel&&__snap.RS.reel.slots.map(s=>+(s.t1-s.t0).toFixed(2))")
    r('Reel scan of an iPhone .MOV finds the 5 clips',S is not None and len(S)==5,S)
    await pg.wait_for_timeout(6000);left=await pg.evaluate("document.querySelectorAll('div[aria-hidden] video').length")
    r('Helper videos are cleaned up',left==0,left)
    r('No page errors',not errs,errs[:3])
    await b.close()
  print('SUMMARY',sum(RES),'/',len(RES))
asyncio.run(main())
