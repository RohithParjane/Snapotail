import asyncio,json,subprocess
from playwright.async_api import async_playwright
exec(open('/tmp/qa_desktop.py').read().split('R=[]')[0])
RES=[]
def r(n,c,i=''): RES.append(bool(c));print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''),flush=True)
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome',args=['--autoplay-policy=no-user-gesture-required'])
    ctx=await b.new_context(service_workers='block',viewport={'width':1440,'height':900},accept_downloads=True);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.route('https://app.test/**',serve);ev=lambda js:pg.evaluate(js)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000)
    await pg.click('#openReel');await pg.wait_for_timeout(300)
    async with pg.expect_file_chooser() as fc: await pg.click('#rPick')
    await (await fc.value).set_files('/tmp/rr/reel.mp4')
    await pg.wait_for_function('__snap.RS.reel',timeout=120000);await pg.wait_for_timeout(800)
    S=await ev("__snap.RS.reel.slots.map(s=>s.strip?s.strip.k:-1)")
    r('Strip intro rebuilt (5 strips)',S[1:6]==[0,1,2,3,4],S)
    r('Title box shown for 5 letters',await pg.locator('#rTitle').get_attribute('maxlength')=='5')
    await pg.fill('#rTitle','kalpa');r('Title saved in capitals',await ev('__snap.RS.reel.title')=='KALPA')
    r('Strip clip labelled in timeline',await pg.locator('#rTl .sl i').first.inner_text()=='strip 1')
    async with pg.expect_file_chooser() as fc: await pg.click('#rAdd')
    await (await fc.value).set_files(['/tmp/clip_portrait.mp4','/tmp/clip_land.mp4']);await pg.wait_for_timeout(3000)
    await pg.click('#rAuto');await pg.wait_for_timeout(1500)
    await pg.click('#rPlay');await pg.wait_for_timeout(2600);await pg.screenshot(path='/tmp/strips_ui.png');await pg.click('#rPlay')
    dl=[];pg.on('download',lambda d:dl.append(d));await pg.click('#rExp')
    for _ in range(120):
        if dl: break
        await pg.wait_for_timeout(500)
    r('Exported',bool(dl))
    if dl:
        await dl[0].save_as('/tmp/strips_out.mp4')
        j=json.loads(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','json','/tmp/strips_out.mp4'],capture_output=True,text=True).stdout);d=float(j['format']['duration'])
        r('Export length matches reel without the Instagram outro (11.7s)',abs(d-11.73)<.4,round(d,2))
    r('No JS errors',not errs,errs[:3]);await b.close()
asyncio.run(main())
print('SUMMARY',sum(RES),'/',len(RES))
