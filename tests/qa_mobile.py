import asyncio,os,math
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T={'.html':'text/html','.jpg':'image/jpeg','.webp':'image/webp'}
async def serve(route):
    path=route.request.url.split('https://app.test/')[1].split('?')[0] or 'index.html'
    fp=os.path.join(ROOT,path)
    if not os.path.isfile(fp): return await route.fulfill(status=404,body='nf')
    await route.fulfill(status=200,body=open(fp,'rb').read(),headers={'content-type':T.get(os.path.splitext(fp)[1],'application/octet-stream')})
R=[]
def ok(name,cond,info=''):
    R.append(cond);print(('PASS ' if cond else 'FAIL ')+name+(' — '+str(info) if info else ''),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome')
    ua='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
    ctx=await b.new_context(service_workers='block',viewport={'width':412,'height':915},is_mobile=True,has_touch=True,device_scale_factor=2.6,user_agent=ua,accept_downloads=True)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('https://app.test/**',serve);dls=[];pg.on('download',lambda d:dls.append(d.suggested_filename))
    cdp=await ctx.new_cdp_session(pg);ev=lambda js:pg.evaluate(js)
    async def touch(kind,pts):
        await cdp.send('Input.dispatchTouchEvent',{'type':kind,'touchPoints':[{'x':x,'y':y,'id':i} for i,(x,y) in enumerate(pts)]})
    async def tap(x,y):
        await touch('touchStart',[(x,y)]);await touch('touchEnd',[])
    async def pinch(cx,cy,d0,d1,a0=0,a1=0,steps=8):
        def pts(d,a):
            r=math.radians(a);dx,dy=math.cos(r)*d/2,math.sin(r)*d/2;return[(cx-dx,cy-dy),(cx+dx,cy+dy)]
        await touch('touchStart',pts(d0,a0))
        for s in range(1,steps+1):
            t=s/steps;await touch('touchMove',pts(d0+(d1-d0)*t,a0+(a1-a0)*t));await pg.wait_for_timeout(16)
        await touch('touchEnd',[])
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(800)
    await pg.screenshot(path='/tmp/m1.png')
    sw=await ev('document.documentElement.scrollWidth');ok('No sideways scrolling at 412px',sw<=412,sw)
    st=await pg.locator('#stageWrap').bounding_box();ok('Canvas visible in first screen',st['y']<120 and st['height']>=320,st)
    rail=await pg.locator('#rail').bounding_box();ok('Tool tabs sit right under the canvas',abs(rail['y']-(st['y']+st['height']))<4)
    ok('Page tab visible on mobile',await pg.locator('[data-t="page"]').is_visible())
    fs=await ev("Math.min(...[...document.querySelectorAll('input[type=number],select,textarea')].map(e=>parseFloat(getComputedStyle(e).fontSize)))")
    ok('Inputs ≥14px (no surprise zoom on Android)',fs>=14,fs)
    # Euphoria template, tap a photo
    await pg.locator('[data-tp="2"]').scroll_into_view_if_needed();await pg.locator('[data-tp="2"]').tap();await pg.wait_for_timeout(400)
    await ev('window.scrollTo(0,0)');await pg.wait_for_timeout(200)
    svg=pg.locator('#stage>svg');bx=await svg.bounding_box();k=bx['width']/1080
    px,py=bx['x']+340*k,bx['y']+360*k
    await tap(px,py);await pg.wait_for_timeout(400)
    L0=await ev('JSON.parse(JSON.stringify(__snap.D.layers.find(l=>l.id===__snap.sel)||null))')
    ok('Tap selects a photo',L0 and L0['type']=='photo')
    ok('Inspector replaces library panel when selected',await pg.locator('#insp').is_visible() and not await pg.locator('#pane').is_visible())
    await pg.screenshot(path='/tmp/m2.png')
    # one-finger drag moves
    await touch('touchStart',[(px,py)])
    for s in range(1,7): await touch('touchMove',[(px+s*6,py+s*4)]);await pg.wait_for_timeout(16)
    await touch('touchEnd',[]);await pg.wait_for_timeout(200)
    L1=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)');ok('One-finger drag moves the photo',abs(L1['x']-L0['x'])>10,round(L1['x']-L0['x']))
    # pinch to resize + rotate selected
    c=(px+36,py+24)
    await pinch(c[0],c[1],60,120,0,25);await pg.wait_for_timeout(300)
    L2=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Two-finger pinch enlarges the photo',L2['w']>L1['w']*1.5,(round(L1['w']),round(L2['w'])))
    ok('Two-finger twist rotates the photo',abs(L2['rot'])>15,L2['rot'])
    await pg.locator('#undo').count()
    # double-tap -> crop, pinch zooms inside frame
    await pg.locator('[data-tp="2"]').count()
    await ev("__snap.D") ;await pg.evaluate("document.dispatchEvent(new KeyboardEvent('keydown',{key:'z',ctrlKey:true}))");await pg.wait_for_timeout(200)
    bx=await svg.bounding_box();Ls=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)');px,py=bx['x']+Ls['x']*k,bx['y']+Ls['y']*k
    await tap(px,py);await pg.wait_for_timeout(80);await tap(px,py);await pg.wait_for_timeout(350)
    ok('Double-tap opens adjust (crop) mode',await ev('__snap.crop'))
    z0=(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['zoom']
    await pinch(px,py,40,90);await pg.wait_for_timeout(300)
    await pinch(bx['x']+30,bx['y']+40,40,60);await pg.wait_for_timeout(300)
    ok('Pinch starting outside the photo keeps adjust mode',await ev('__snap.crop') and await ev('__snap.sel') is not None)
    z1=(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['zoom'];w1=(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['w']
    ok('Pinch inside frame zooms the photo, not the frame',z1>z0*1.4,(z0,round(z1,2)))
    await tap(px,py);await pg.wait_for_timeout(80);await tap(px,py);await pg.wait_for_timeout(350)
    ok('Double-tap recenters',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['zoom']==1)
    await pg.locator('#crop').tap();await pg.wait_for_timeout(200);ok('Done exits adjust mode',not await ev('__snap.crop'))
    # pinch on empty stage zooms the view
    await pg.locator('[data-t="page"]').tap();await pg.wait_for_timeout(300)
    ok('Page tab shows page settings',await pg.locator('#insp h3').inner_text()=='Page')
    sb=await pg.locator('#stageWrap').bounding_box();Z0=await ev('__snap.Z')
    await pinch(sb['x']+30,sb['y']+sb['height']-90,40,110);await pg.wait_for_timeout(300)
    ok('Pinch on empty canvas area zooms the view',(await ev('__snap.Z'))>Z0*1.3,(Z0,await ev('__snap.Z')))
    await pg.locator('#zfit').tap()
    # shuffle + theme on mobile
    await pg.locator('#shuf').tap();await pg.wait_for_timeout(300);ok('Shuffle button works on mobile',bool(await ev('__snap.D.arr&&__snap.D.arr.mode')))
    await pg.locator('[data-th="1"]').scroll_into_view_if_needed();await pg.locator('[data-th="1"]').tap();await pg.wait_for_timeout(300)
    ok('Theme tap works',await ev("__snap.D.bg.type")=='paper')
    # export popover fits & works
    await ev('window.scrollTo(0,0)');await pg.locator('#exportBtn').tap();await pg.wait_for_timeout(300)
    eb=await pg.locator('#exportPop').bounding_box();ok('Export menu fits on screen',eb['x']>=0 and eb['x']+eb['width']<=412,eb)
    await pg.screenshot(path='/tmp/m3.png')
    dls.clear();await pg.locator('[data-x="jpg"]').tap();await pg.wait_for_timeout(4000);ok('JPG export from phone',len(dls)==1,dls)
    ok('Export menu closes after export',not await pg.locator('#exportPop.on').count())
    # text add + keyboard edit
    await pg.locator('[data-t="text"]').tap();await pg.wait_for_timeout(200);await pg.locator('[data-tx="0"]').scroll_into_view_if_needed();await pg.locator('[data-tx="0"]').tap();await pg.wait_for_timeout(300)
    ok('Text added from Text tab',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['type']=='text')
    ta=pg.locator('#insp textarea');await ta.scroll_into_view_if_needed();await ta.fill('Goa 2026');await pg.wait_for_timeout(200)
    ok('Text editable on phone',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['text']=='Goa 2026')
    # sticker element + studio on phone
    await pg.locator('[data-t="stickers"]').tap();await pg.wait_for_timeout(200);await pg.locator('[data-el="star"]').scroll_into_view_if_needed();await pg.locator('[data-el="star"]').tap();await pg.wait_for_timeout(200)
    ok('Element added from Stickers tab',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['kind']=='star')
    await pg.locator('[data-t="photos"]').tap();await pg.wait_for_timeout(200)
    await pg.locator('[data-cut]').first.scroll_into_view_if_needed();await pg.locator('[data-cut]').first.tap();await pg.wait_for_timeout(1200)
    ok('Cutout studio opens on phone',await pg.locator('#studio.on').count()==1)
    sbx=await pg.locator('.sbox').bounding_box();ok('Studio fits phone screen',sbx['width']<=412 and sbx['height']<=915,sbx)
    await pg.wait_for_function("!document.querySelector('#busy').classList.contains('on')&&/unavailable|ready/.test(document.querySelector('#eng span').textContent)",timeout=80000)
    await pg.screenshot(path='/tmp/m4.png')
    await pg.locator('#sclose').tap();await pg.wait_for_timeout(200)
    ok('No JS errors on mobile',not errs,errs[:4])
    await b.close()
asyncio.run(main())
print('\nSUMMARY',sum(R),'/',len(R))
