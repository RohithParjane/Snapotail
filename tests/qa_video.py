import asyncio,os,json,subprocess
from playwright.async_api import async_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'qa_desktop.py')).read().split('R=[]')[0])
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(executable_path='/usr/bin/google-chrome');ctx=await b.new_context(viewport={'width':1440,'height':900},accept_downloads=True);pg=await ctx.new_page()
    errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.route('https://app.test/**',serve)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(800)
    print('button:',await pg.locator('#vidBtn').inner_text())
    for tp,anim,dur,name in [(1,'pop','5','single'),(9,'fade','5','carousel'),(3,'kenburns','5','kenburns')]:
      await pg.click(f'[data-tp="{tp}"]');await pg.wait_for_timeout(400);await pg.click('#exportBtn');await pg.click(f'#vidAnim [data-v="{anim}"]');await pg.click(f'#vidDur [data-v="{dur}"]')
      async with pg.expect_download(timeout=60000) as d: await pg.click('[data-x="video"]')
      dl=await d.value;fn=f'/tmp/vid_{name}'+os.path.splitext(dl.suggested_filename)[1];await dl.save_as(fn)
      pr=subprocess.run(['ffprobe','-v','error','-select_streams','v:0','-count_frames','-show_entries','stream=codec_name,width,height,nb_read_frames:format=duration','-of','json',fn],capture_output=True,text=True)
      print(name,dl.suggested_filename,os.path.getsize(fn)//1024,'KB',pr.stdout.replace('\n',' ')[:300])
    print('errors',errs);await b.close()
asyncio.run(main())
