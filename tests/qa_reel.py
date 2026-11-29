import asyncio,os,json,subprocess
from playwright.async_api import async_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'qa_desktop.py')).read().split('R=[]')[0])
RES=[]
def r(n,c,i=''): RES.append(bool(c));print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''),flush=True)
EXPECT=[(1.5,'cut'),(3.0,'fade'),(4.5,'flash'),(6.0,'cut')]
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome',args=['--autoplay-policy=no-user-gesture-required'])
    ctx=await b.new_context(service_workers='block',viewport={'width':1440,'height':900},accept_downloads=True);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.route('https://app.test/**',serve)
    ev=lambda js:pg.evaluate(js)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(600)
    await pg.click('#openReel');await pg.wait_for_timeout(300)
    r('Reel studio opens from Templates',await pg.locator('#reelS.on').count()==1)
    await pg.click('#rLinkBtn');await pg.fill('#rLink','https://www.instagram.com/reel/ABC123/')
    r('Pasted link opens the reel with download/screen-record steps',await pg.locator('#rOpen').get_attribute('href')=='https://www.instagram.com/reel/ABC123/')
    async with pg.expect_file_chooser() as fc: await pg.click('#rPick')
    await (await fc.value).set_files('/tmp/test_reel.mp4')
    await pg.wait_for_function('__snap.RS.reel',timeout=120000);await pg.wait_for_timeout(500)
    R=await ev('JSON.parse(JSON.stringify(__snap.RS.reel))')
    S=R['slots'];cuts=[(s['t0'],s['trans']) for s in S[1:]]
    print('    detected:',[(round(t,2),k) for t,k in cuts],'BPM',R['bpm'],'dur',R['dur'])
    r('Duration matches the reel (7.5s)',abs(R['dur']-7.5)<0.1,R['dur'])
    r('Tempo detected ≈120 BPM',R['bpm'] and abs(R['bpm']-120)<=3,R['bpm'])
    r('Found all 4 cuts (5 clips)',len(S)==5,len(S))
    ok_t=all(any(abs(t-et)<=0.2 for t,_ in cuts) for et,_ in EXPECT)
    r('Cut times within 0.2s of the real ones',ok_t)
    kinds={et:next((k for t,k in cuts if abs(t-et)<=0.2),None) for et,_ in EXPECT}
    r('Transition types recognised (cut / fade / flash / cut)',[kinds[e] for e,_ in EXPECT]==[k for _,k in EXPECT],kinds)
    r('Cuts land on beats (multiples of 0.5s)',all(abs(t*2-round(t*2))<0.03 for t,_ in cuts),[t for t,_ in cuts])
    r('Timeline shows 5 clips + beat marks',await pg.locator('#rTl .sl').count()==5 and await pg.locator('#rTl .beats b').count()>=12)
    # auto-fill happened with sample media
    r('Auto-filled every clip',await ev('__snap.RS.fill.every(f=>f&&__snap.IMG[f])'))
    # add user photos + a video clip, then re-autofill
    async with pg.expect_file_chooser() as fc: await pg.click('#rAdd')
    await (await fc.value).set_files([ROOT+'/photos/beach.jpg',ROOT+'/photos/surf.jpg','/tmp/clip_portrait.mp4'])
    await pg.wait_for_timeout(3000);await pg.click('#rAuto');await pg.wait_for_timeout(500)
    names=await ev('__snap.RS.fill.map(f=>__snap.IMG[f].name)');r('Auto-fill uses the user’s own photos and video',set(names)<= {'beach.jpg','surf.jpg','clip_portrait.mp4'} and 'clip_portrait.mp4' in names,names)
    # manual assign + transition edit
    await pg.locator('#rTl .sl').nth(1).click();await pg.locator('#rLib [data-m]').first.click();await pg.wait_for_timeout(200)
    await pg.locator('#rTl .sl').nth(2).click();await pg.click('#rTr [data-v="zoom"]');await pg.click('#rMo [data-v="pl"]')
    r('Per-clip transition and motion editable',await ev('__snap.RS.reel.slots[2].trans')=='zoom' and await ev('__snap.RS.reel.slots[2].motion')=='pl')
    await pg.click('#rTr [data-v="fade"]')
    r('No music step (sound gets added in Instagram)',not await pg.locator('#rMus').is_visible())
    # preview plays
    await pg.click('#rPlay');await pg.wait_for_timeout(1500);t=await ev('__snap.RS.t');await pg.click('#rPlay')
    r('Preview plays',t>1.0,round(t,2))
    await pg.screenshot(path='/tmp/reel_ui.png')
    # export
    dl=[];pg.on('download',lambda d:dl.append(d))
    await pg.click('#rExp')
    for _ in range(80):
        if dl: break
        await pg.wait_for_timeout(500)
    r('Reel MP4 exported',bool(dl),dl and dl[0].suggested_filename)
    if dl:
        await dl[0].save_as('/tmp/reel_out.mp4')
        pr=subprocess.run(['ffprobe','-v','error','-show_entries','stream=codec_type,codec_name,width,height:format=duration','-of','json','/tmp/reel_out.mp4'],capture_output=True,text=True);j=json.loads(pr.stdout)
        st={s['codec_type']:s for s in j['streams']};d=float(j['format'].get('duration') or 0)
        r('1080×1920 H.264 video',st.get('video',{}).get('width')==1080 and st['video']['height']==1920 and st['video']['codec_name']=='h264')
        r('Same length as the reel (±0.4s)',abs(d-7.5)<=0.4,round(d,2))
        r('Silent export, ready for Instagram audio',('audio' not in st),list(st))
        r('Saved as MP4',dl[0].suggested_filename.endswith('.mp4'),dl[0].suggested_filename)
    # persistence
    await pg.wait_for_timeout(1200);await pg.reload();await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(1200)
    r('Reel template + fills survive reload',await ev('!!__snap.RS.reel&&__snap.RS.reel.slots.length===5&&__snap.RS.fill.every(f=>f&&__snap.IMG[f])'))
    r('No JS errors',not errs,errs[:3]);await b.close()
asyncio.run(main())
print('SUMMARY',sum(RES),'/',len(RES))

# ---------- typed durations + tap-along ----------
async def extra():
  RES2=[]
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome');ctx=await b.new_context(service_workers='block',viewport={'width':412,'height':915},is_mobile=True,has_touch=True);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.route('https://app.test/**',serve)
    async def ig(route): await route.fulfill(status=200,content_type='text/html',body='<html><body style="background:#fafafa;font:16px sans-serif;display:grid;place-items:center;height:100vh">Instagram embed (test stub)</body></html>')
    await pg.route('https://www.instagram.com/**',ig)
    ev=lambda js:pg.evaluate(js)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(500)
    await pg.locator('#railReels').tap();await pg.wait_for_timeout(300)
    r('Reels tab opens the studio on phone',await pg.locator('#reelS.on').count()==1)
    # typed: Rohit's example (12 clips)
    durs='3, 2, 4, 3, 2, 4, 3, 2, 4, 2.5, 1.5, 3'
    await pg.locator('#rSrc summary').tap();await pg.locator('#rDurs').fill(durs);await pg.locator('#rDurGo').tap();await pg.wait_for_timeout(400)
    got=await ev('__snap.RS.reel.slots.map(s=>+(s.t1-s.t0).toFixed(2))')
    r('Typed lengths → 12 clips of exactly those durations',got==[3,2,4,3,2,4,3,2,4,2.5,1.5,3],got)
    r('Total length 34s',abs(await ev('__snap.RS.reel.dur')-34)<0.01)
    # tap-along
    await pg.locator('#rNew').count()
    await pg.locator('#rLinkBtn').tap();await pg.locator('#rLink').fill('https://www.instagram.com/reel/C0abcDEF12/');await pg.locator('#rTapGo').tap();await pg.wait_for_timeout(500)
    r('Tap-along shows the reel via Instagram embed',await pg.locator('#rTapV iframe[src="https://www.instagram.com/reel/C0abcDEF12/embed/"]').count()==1)
    await pg.locator('#rTapStart').tap()
    t=0
    for target in [1.0,2.0,3.5,5.0]:
        await pg.wait_for_timeout(int((target-t)*1000));await pg.locator('#rTapHit').tap();t=target
    await pg.wait_for_timeout(1000);await pg.locator('#rTapDone').tap();await pg.wait_for_timeout(400)
    S=await ev('__snap.RS.reel.slots.map(s=>+(s.t1-s.t0).toFixed(2))');R=await ev('__snap.RS.reel')
    r('Taps → 5 clips with matching lengths (±0.25s)',len(S)==5 and all(abs(a-b)<=0.25 for a,b in zip(S,[1,1,1.5,1.5,1])),S)
    r('Tempo estimated from taps',R['bpm'] is not None and 60<=R['bpm']<=180,R['bpm'])
    await pg.screenshot(path='/tmp/reel_m.png')
    r('No JS errors (mobile)',not errs,errs[:3]);await b.close()
asyncio.run(extra())
print('SUMMARY',sum(RES),'/',len(RES))
