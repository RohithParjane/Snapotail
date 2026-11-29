import asyncio,os,json,subprocess
from playwright.async_api import async_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'qa_desktop.py')).read().split('R=[]')[0])
def r(n,c,i=''): print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome');ctx=await b.new_context(service_workers='block',viewport={'width':1440,'height':900},accept_downloads=True);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.route('https://app.test/**',serve)
    dls=[];pg.on('download',lambda d:dls.append(d))
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(600)
    ev=lambda js:pg.evaluate(js)
    await pg.click('[data-t="photos"]');await pg.set_input_files('#file',['/tmp/clip_portrait.mp4','/tmp/clip_land.mp4']);await pg.wait_for_timeout(2500)
    r('Videos import into library',await ev('Object.keys(__snap.VID).length')==2,await ev('Object.values(__snap.VID).map(v=>v.name+" "+v.w+"x"+v.h+" "+v.dur.toFixed(1)+"s").join(", ")'))
    r('Library shows ▶ duration badge',await pg.locator('.lib .vb').count()==2,await pg.locator('.lib .vb').first.inner_text())
    # carousel: put portrait video into slide-3 palms frame via Replace
    await pg.click('[data-t="templates"]');await pg.click('[data-tp="9"]');await pg.wait_for_timeout(400)
    svg=pg.locator('#stage>svg');bx=await svg.bounding_box();k=bx['width']/3240
    await pg.mouse.click(bx['x']+2840*k,bx['y']+500*k);await pg.wait_for_timeout(300)
    r('Selected slide-3 photo',(await ev('__snap.D.layers.find(l=>l.id===__snap.sel)'))['type']=='photo')
    async with pg.expect_file_chooser() as fc: await pg.click('[data-a="replace"]')
    ch=await fc.value;await ch.set_files('/tmp/clip_portrait.mp4');await pg.wait_for_timeout(2500)
    r('Frame now holds a video clip',await ev("!!__snap.IMG[__snap.D.layers.find(l=>l.id===__snap.sel).src].vid"))
    r('Inspector shows Video clip panel',(await pg.locator('#insp h3').inner_text())=='Video clip')
    r('Play badge drawn on canvas',await ev("[...document.querySelectorAll('#stage>svg path')].some(p=>p.getAttribute('fill')==='#fff'&&/Z$/.test(p.getAttribute('d')||''))"))
    await pg.screenshot(path='/tmp/vc_edit.png')
    # full video export (pan)
    await pg.keyboard.press('Escape');await pg.click('#exportBtn');await pg.click('#vidDur [data-v="5"]')
    dls.clear();await pg.click('[data-x="video"]')
    for _ in range(60):
        if dls: break
        await pg.wait_for_timeout(500)
    fn='/tmp/vc_full.mp4';await dls[0].save_as(fn) if dls else None
    r('Full carousel video exported',bool(dls),dls and dls[0].suggested_filename)
    # carousel PNG export: slide 3 should become MP4
    dls.clear();await pg.click('#exportBtn');await pg.click('[data-x="png"]')
    for _ in range(80):
        if len(dls)>=3: break
        await pg.wait_for_timeout(500)
    names=[d.suggested_filename for d in dls];r('Carousel export: photo slides PNG, video slide MP4',len(names)==3 and names[0].endswith('.png') and names[1].endswith('.png') and names[2].endswith('.mp4'),names)
    if len(dls)>=3: await dls[2].save_as('/tmp/vc_slide3.mp4')
    for f in ['/tmp/vc_full.mp4','/tmp/vc_slide3.mp4']:
        if os.path.exists(f):
            pr=subprocess.run(['ffprobe','-v','error','-show_entries','stream=width,height,codec_name:format=duration','-of','csv=p=0',f],capture_output=True,text=True);print('   ',f,pr.stdout.replace('\n',' '))
    # draft keeps video
    await pg.wait_for_timeout(1500);await pg.reload();await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(1500)
    r('Draft restore keeps the video clip',await ev("__snap.D.layers.some(l=>l.src&&__snap.IMG[l.src]&&__snap.IMG[l.src].vid&&__snap.VID[__snap.IMG[l.src].vid])"))
    r('No JS errors',not errs,errs[:3]);await b.close()
asyncio.run(main())
