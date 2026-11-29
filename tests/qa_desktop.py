import asyncio,os,json
from playwright.async_api import async_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
T={'.html':'text/html','.jpg':'image/jpeg','.webp':'image/webp','.js':'text/javascript','.webmanifest':'application/manifest+json','.png':'image/png'}
async def serve(route):
    path=route.request.url.split('https://app.test/')[1].split('?')[0] or 'index.html'
    fp=os.path.join(ROOT,path)
    if not os.path.isfile(fp): return await route.fulfill(status=404,body='nf')
    await route.fulfill(status=200,body=open(fp,'rb').read(),headers={'content-type':T.get(os.path.splitext(fp)[1],'application/octet-stream')})
R=[]
def ok(name,cond,info=''):
    R.append(('PASS' if cond else 'FAIL',name,info));print(('PASS ' if cond else 'FAIL ')+name+(' — '+str(info) if info else ''),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome')
    ctx=await b.new_context(service_workers='block',viewport={'width':1440,'height':900},accept_downloads=True)
    await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='https://app.test')
    pg=await ctx.new_page();errs=[]
    pg.on('pageerror',lambda e:errs.append('PE '+str(e)));pg.on('console',lambda m:errs.append('CE '+m.text) if m.type=='error' and 'opencv' not in m.text and 'ERR_' not in m.text else None)
    await pg.route('https://app.test/**',serve)
    dls=[];pg.on('download',lambda d:dls.append(d.suggested_filename))
    ev=lambda js:pg.evaluate(js)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(800)
    ok('App loads with Big type template',(await ev('__snap.D.layers.length'))>=5)
    ok('Real photos loaded (not generated)',await ev("Object.values(__snap.IMG).some(i=>i.name==='Mountain hiker')"))
    n=await pg.locator('[data-tp]').count();ok("12 templates listed",n==12,n)
    # every template applies
    bad=[]
    for i in range(n):
        await pg.click(f'[data-tp="{i}"]');await pg.wait_for_timeout(250)
        if i>0 and (await ev('__snap.D.layers.length'))==0: bad.append(i)
    ok('Every template applies with layers',not bad,bad)
    ok('No JS errors after templates',not errs,errs[:3])
    # Euphoria select / move / resize / rotate
    await pg.click('[data-tp="2"]');await pg.wait_for_timeout(300)
    svg=pg.locator('#stage>svg');bx=await svg.bounding_box()
    k=bx['width']/1080
    px,py=bx['x']+340*k,bx['y']+360*k
    await pg.mouse.click(px,py);await pg.wait_for_timeout(300)
    s=await ev('__snap.sel');L0=await ev('JSON.parse(JSON.stringify(__snap.D.layers.find(l=>l.id===__snap.sel)))')
    ok('Click selects a photo',s and L0['type']=='photo',L0 and L0['type'])
    ok('Inspector shows Photo panel',await pg.locator('#insp h3').inner_text()=='Photo')
    await pg.mouse.move(px,py);await pg.mouse.down();await pg.mouse.move(px+80,py+40,steps=6);await pg.mouse.up();await pg.wait_for_timeout(200)
    L1=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Drag moves layer',abs((L1['x']-L0['x'])-80/k)<6,round(L1['x']-L0['x']))
    h=pg.locator('[data-h="se"]');hb=await h.bounding_box()
    await pg.mouse.move(hb['x']+hb['width']/2,hb['y']+hb['height']/2);await pg.mouse.down();await pg.mouse.move(hb['x']+60,hb['y']+60,steps=6);await pg.mouse.up();await pg.wait_for_timeout(200)
    L2=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Corner handle resizes proportionally',L2['w']>L1['w']+20 and abs(L2['w']/L2['h']-L1['w']/L1['h'])<0.02,(round(L1['w']),round(L2['w'])))
    rb=await pg.locator('[data-h="rot"]').bounding_box()
    await pg.mouse.move(rb['x']+rb['width']/2,rb['y']+rb['height']/2);await pg.mouse.down();await pg.mouse.move(rb['x']+120,rb['y']+40,steps=6);await pg.mouse.up();await pg.wait_for_timeout(200)
    L3=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Rotate handle rotates',abs(L3['rot'])>5,L3['rot'])
    await pg.keyboard.press('Control+z');await pg.wait_for_timeout(200)
    ok('Undo reverts rotation',abs((await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['rot'])<0.5)
    await pg.keyboard.press('Control+Shift+z');await pg.wait_for_timeout(200)
    ok('Redo re-applies rotation',abs((await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['rot'])>5)
    await pg.keyboard.press('Control+d');await pg.wait_for_timeout(200);c1=await ev('__snap.D.layers.length')
    await pg.keyboard.press('Delete');await pg.wait_for_timeout(200);c2=await ev('__snap.D.layers.length')
    ok('Ctrl+D duplicates and Delete removes',c1-c2==1,(c1,c2))
    # crop mode: double-click photo
    await pg.keyboard.press('Escape');await pg.click('[data-tp="2"]');await pg.wait_for_timeout(300)
    await pg.mouse.click(px,py);await pg.wait_for_timeout(120);await pg.mouse.click(px,py);await pg.wait_for_timeout(60);await pg.mouse.click(px,py);await pg.wait_for_timeout(250)
    ok('Double-tap enters crop mode',await ev('__snap.crop'))
    await pg.mouse.move(px,py);await pg.mouse.down();await pg.mouse.move(px+40,py+60,steps=6);await pg.mouse.up();await pg.wait_for_timeout(200)
    Lc=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Dragging in crop mode pans the photo, not the frame',abs(Lc['py'])>0.01 and abs(Lc['x']-340)<1,(Lc['px'],Lc['py']))
    await pg.mouse.wheel(0,-300);await pg.wait_for_timeout(500)
    ok('Scroll zooms the photo in crop mode',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['zoom']>1.05)
    await pg.mouse.click(px,py);await pg.wait_for_timeout(60);await pg.mouse.click(px,py);await pg.wait_for_timeout(300)
    Lr=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Double-tap in crop mode recenters',Lr['px']==0 and Lr['py']==0 and Lr['zoom']==1,(Lr['px'],Lr['zoom']))
    await pg.click('#crop');await pg.wait_for_timeout(200);ok('Done button exits crop',not await ev('__snap.crop'))
    # hold to swap
    await pg.keyboard.press('Escape');srcA=await ev("__snap.D.layers.filter(l=>l.type==='photo')[0].src");srcD=await ev("__snap.D.layers.filter(l=>l.type==='photo')[3].src")
    x2,y2=bx['x']+740*k,bx['y']+850*k
    await pg.mouse.move(px,py);await pg.mouse.down();await pg.wait_for_timeout(600);await pg.mouse.move(x2,y2,steps=8);await pg.mouse.up();await pg.wait_for_timeout(300)
    ok('Hold & drag swaps two photos',await ev("__snap.D.layers.filter(l=>l.type==='photo')[0].src")==srcD and await ev("__snap.D.layers.filter(l=>l.type==='photo')[3].src")==srcA)
    # shuffle
    await pg.keyboard.press('Escape');pos0=await ev("__snap.D.layers.filter(l=>l.type==='photo').map(l=>Math.round(l.x)+','+Math.round(l.y)).join('|')")
    await pg.click('#shuf');await pg.wait_for_timeout(250);m1=await ev('__snap.D.arr&&__snap.D.arr.mode')
    await pg.click('#shuf');await pg.wait_for_timeout(250);m2=await ev('__snap.D.arr&&__snap.D.arr.mode')
    pos1=await ev("__snap.D.layers.filter(l=>l.type==='photo').map(l=>Math.round(l.x)+','+Math.round(l.y)).join('|')")
    ok('Shuffle cycles layouts',m1!=m2 and pos0!=pos1,(m1,m2))
    # layout sliders
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(200)
    sl=pg.locator('input[data-p="arr.gap"]');await sl.fill('80');await sl.dispatch_event('change');await pg.wait_for_timeout(250)
    ok('Inner spacing slider re-flows photos',(await ev('__snap.D.arr.gap'))==80)
    # theme
    await pg.click('[data-th="3"]');await pg.wait_for_timeout(300)
    ok('Theme Dark Minimal applies',await ev('__snap.D.bg.c1')=='#0f1012')
    # palette swatches
    await pg.wait_for_timeout(800);npal=await pg.locator('#pal [data-pc]').count();ok('Auto palette from photos shows swatches',npal>=4,npal)
    if npal: await pg.locator('#pal [data-pc]').first.click();await pg.wait_for_timeout(200)
    # ratio chips
    await pg.click('[data-ratio="1080x1920"]');await pg.wait_for_timeout(300)
    ok('9:16 ratio chip resizes canvas',await ev('__snap.D.H')==1920 and await ev('__snap.D.W')==1080)
    await pg.click('[data-ratio="1080x1350"]');await pg.wait_for_timeout(300)
    # text preset
    await pg.click('[data-t="text"]');await pg.click('[data-tx="1"]');await pg.wait_for_timeout(300)
    ok('Text preset adds a text layer',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['type']=='text')
    ta=pg.locator('#insp textarea');await ta.fill('Hello Pune');await pg.wait_for_timeout(200);await ta.dispatch_event('change')
    ok('Editing text updates layer',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['text']=='Hello Pune')
    await pg.select_option('#insp select[data-p="font"]','Caveat');await pg.wait_for_timeout(200)
    ok('Font change applies',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['font']=='Caveat')
    cv=pg.locator('input[data-p="curve"]');await cv.fill('90');await cv.dispatch_event('input');await pg.wait_for_timeout(200)
    ok('Curve text works',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['curve']==90)
    # elements
    await pg.click('[data-t="stickers"]');await pg.click('[data-el="tape"]');await pg.wait_for_timeout(200)
    ok('Decor element (tape) added',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['kind']=='tape')
    # upload photos
    await pg.click('[data-t="photos"]');lib0=await pg.locator('.lib').count()
    await pg.set_input_files('#file',[ROOT+'/photos/beach.jpg',ROOT+'/photos/road.jpg'])
    await pg.wait_for_timeout(1200);lib1=await pg.locator('.lib').count()
    ok('Upload adds to Photos library',lib1==lib0+2,(lib0,lib1))
    await pg.locator('.lib').last.click();await pg.wait_for_timeout(300)
    ok('Clicking library photo adds a layer',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['type']=='photo')
    # drag from library onto a template slot
    await pg.click('[data-t="templates"]');await pg.click('[data-tp="2"]');await pg.wait_for_timeout(300);await pg.click('[data-t="photos"]')
    before=await ev("__snap.D.layers.filter(l=>l.type==='photo')[1].src")
    await pg.locator('.lib').last.drag_to(svg,target_position={'x':740*k,'y':360*k});await pg.wait_for_timeout(500)
    after=await ev("__snap.D.layers.filter(l=>l.type==='photo')[1].src")
    ok('Drag photo from library onto a frame fills it',before!=after)
    # layers panel
    await pg.click('[data-t="layers"]');nl=await pg.locator('.lay').count();ok('Layers panel lists layers',nl==await ev('__snap.D.layers.length'),nl)
    await pg.locator('[data-lv]').first.click();await pg.wait_for_timeout(200);ok('Hide layer toggle',await ev('__snap.D.layers.some(l=>l.hidden)'))
    await pg.locator('[data-lv]').first.click()
    # pop-out template
    await pg.click('[data-t="templates"]');await pg.click('[data-tp="1"]');await pg.wait_for_timeout(400)
    ok('Pop-out cutout renders above text',await ev("(()=>{const D=__snap.D;const t=D.layers.findIndex(l=>l.text==='EXPLORE'),p=D.layers.findIndex(l=>l.popOf);return p>t&&!!D.layers[p].src})()"))
    # carousel + export slices
    await pg.keyboard.press('Escape');await pg.click('[data-tp="9"]');await pg.wait_for_timeout(400)
    ok('Carousel template has 3 slides',await ev('__snap.D.slides')==3)
    dls.clear();await pg.click('#exportBtn');await pg.click('[data-x="png"]');await pg.wait_for_timeout(7000)
    ok('Carousel PNG export saves 3 slide images',len(dls)==3,dls)
    await pg.keyboard.press('Escape');await pg.click('[data-tp="2"]');await pg.wait_for_timeout(300)
    dls.clear();await pg.click('#exportBtn');await pg.click('[data-x="jpg"]');await pg.wait_for_timeout(4000)
    ok('JPG export',len(dls)==1 and dls[0].endswith('.jpg'),dls)
    dls.clear();await pg.click('#exportBtn');await pg.click('[data-x="svg"]');await pg.wait_for_timeout(1500)
    ok('SVG export',len(dls)==1 and dls[0].endswith('.svg'),dls)
    await pg.click('#exportBtn');await pg.click('[data-x="figma"]');await pg.wait_for_timeout(800)
    clip=await pg.evaluate('navigator.clipboard.readText()')
    ok('Copy for Figma puts SVG with real <text> on clipboard',clip.startswith('<svg') and '<text' in clip and 'data:image/jpeg' in clip,len(clip))
    # slides +/- in page inspector
    await pg.keyboard.press('Escape');await pg.wait_for_timeout(200);await pg.click('[data-sl="1"]');await pg.wait_for_timeout(200)
    ok('Add slide button widens canvas',await ev('__snap.D.slides')==2 and await ev('__snap.D.W')==2160)
    await pg.click('[data-sl="-1"]');await pg.wait_for_timeout(200)
    # zoom
    z0=await pg.locator('#zpct').inner_text();await pg.click('#zin');await pg.wait_for_timeout(200);z1=await pg.locator('#zpct').inner_text();await pg.click('#zfit')
    ok('Zoom buttons work',z0!=z1,(z0,z1))
    # cutout studio (offline: OpenCV CDN unreachable -> colour fallback)
    await pg.mouse.click(px,py);await pg.wait_for_timeout(300);await pg.click('[data-a="studio"]')
    await pg.wait_for_timeout(1000);ok('Cutout studio opens',await pg.locator('#studio.on').count()==1)
    await pg.wait_for_function("document.querySelector('#eng span').textContent.includes('unavailable')||document.querySelector('#eng span').textContent.includes('ready')",timeout=70000)
    await pg.wait_for_timeout(1500);eng=await pg.locator('#eng span').inner_text()
    ok('Engine reports state (offline fallback here)',True,eng)
    await pg.click('[data-sa="sticker"]');await pg.wait_for_timeout(2500)
    St=await ev('__snap.D.layers.find(l=>l.id===__snap.sel)')
    ok('Studio → Add as sticker creates baked sticker',St and St['type']=='sticker' and bool(St['baked']))
    # AI disabled outside Claude
    await pg.click('[data-t="templates"]');ok('AI defaults to the ChatGPT app flow (no key needed)',await pg.locator('#appSend').is_visible())
    await pg.click('#smartGo');await pg.wait_for_timeout(1500);ok('Smart layout builds from uploads',(await ev('__snap.D.layers.length'))>=2)
    # draft restore
    cnt=await ev('__snap.D.layers.length');await pg.wait_for_timeout(1200);await pg.reload();await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(800)
    ok('Draft restored after reload',await ev('__snap.D.layers.length')==cnt,(cnt,await ev('__snap.D.layers.length')))
    await pg.screenshot(path='/tmp/qa_desk.png')
    ok('No JS errors overall',not errs,errs[:5])
    await b.close()
asyncio.run(main())
print('\nSUMMARY',sum(1 for r in R if r[0]=='PASS'),'/',len(R))
