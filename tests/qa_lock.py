import asyncio,json,base64,time
from playwright.async_api import async_playwright
exec(open('/tmp/qa_desktop.py').read().split('R=[]')[0])
RES=[]
def r(n,c,i=''): RES.append(bool(c));print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''),flush=True)
CID='123-test.apps.googleusercontent.com'
html=open(ROOT+'/index.html').read().replace("const LOCK={clientId:''","const LOCK={clientId:'%s'"%CID)
def tok(email,aud=CID,ver=True):
  b=lambda d:base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip('=')
  return b({'alg':'RS256'})+'.'+b({'iss':'https://accounts.google.com','aud':aud,'email':email,'email_verified':ver,'exp':int(time.time())+3600,'name':'Rohit'})+'.sig'
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome')
    ctx=await b.new_context(viewport={'width':412,'height':915},is_mobile=True,has_touch=True,service_workers='block')
    async def srv(route):
      if route.request.url.split('?')[0].endswith(('/','index.html')): await route.fulfill(body=html,content_type='text/html')
      else: await serve(route)
    await ctx.route('https://app.test/**',srv)
    await ctx.route('https://accounts.google.com/**',lambda rt:rt.fulfill(body="window.google={accounts:{id:{initialize(o){window.__gi=o},renderButton(){},prompt(){},disableAutoSelect(){}}}}",content_type='text/javascript'))
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__gi',timeout=15000)
    r('Lock screen shows when not signed in',await pg.locator('#lockS.on').is_visible())
    await pg.evaluate("__gi.callback({credential:%s})"%json.dumps(tok('someone@gmail.com')));await pg.wait_for_timeout(300)
    r('Other Gmail is refused',await pg.locator('#lockS.on').count()==1 and 'isn’t allowed' in await pg.locator('#lockMsg').inner_text())
    await pg.evaluate("__gi.callback({credential:%s})"%json.dumps(tok('rparjane@gmail.com',aud='other')));await pg.wait_for_timeout(300)
    r('Token for another app is refused',await pg.locator('#lockS.on').count()==1)
    await pg.evaluate("__gi.callback({credential:%s})"%json.dumps(tok('rparjane@gmail.com')));await pg.wait_for_timeout(1500)
    r('Your Gmail unlocks the app',await pg.locator('#lockS.on').count()==0 and await pg.evaluate('!!(window.__snap&&__snap.D)'))
    await pg.reload();await pg.wait_for_timeout(2500)
    r('Stays signed in after reload',await pg.locator('#lockS.on').count()==0)
    await pg.evaluate("document.querySelector('#stage')&&document.querySelector('#stage').dispatchEvent(new PointerEvent('pointerdown'))")
    r('No page errors',not errs,errs[:3])
    # no client id => no lock
    pg2=await (await b.new_context(service_workers='block')).new_page()
    await pg2.context.route('https://app.test/**',serve);await pg2.goto('https://app.test/index.html');await pg2.wait_for_timeout(2500)
    r('No Client ID set: app opens normally',await pg2.locator('#lockS.on').count()==0)
    await b.close()
  print(sum(RES),'/',len(RES))
asyncio.run(main())
