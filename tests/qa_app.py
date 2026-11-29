import asyncio,os,json
from playwright.async_api import async_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'qa_desktop.py')).read().split('R=[]')[0])
def r(n,c,i=''): print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''),flush=True)
LAYOUT={"canvas":{"w":1080,"h":1350,"slides":1},"background":{"type":"solid","c1":"#efe6dc"},
 "elements":[{"type":"photo","image":2,"x":540,"y":560,"w":820,"h":900,"frame":"polaroid","rotate":2,"shadow":18},
 {"type":"photo","image":1,"x":300,"y":1100,"w":380,"h":380,"frame":"plain","radius":24,"rotate":-5},
 {"type":"text","text":"Salt & sun","font":"Mrs Saint Delafield","size":150,"color":"#2b2b2b","x":720,"y":1180}]}
REPLY="Here is your layout:\n```json\n"+json.dumps(LAYOUT,indent=1)+"\n```"
STUB="""window.__shared=null;navigator.canShare=()=>true;navigator.share=async(d)=>{window.__shared={files:d.files.map(f=>f.name+':'+f.type+':'+f.size),text:d.text}};"""
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome')
    ua='Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0 Mobile Safari/537.36'
    ctx=await b.new_context(service_workers='block',viewport={'width':412,'height':915},is_mobile=True,has_touch=True,user_agent=ua)
    await ctx.grant_permissions(['clipboard-read','clipboard-write'],origin='https://app.test');await ctx.add_init_script(STUB)
    pg=await ctx.new_page();errs=[];pg.on('pageerror',lambda e:errs.append(str(e)));await pg.route('https://app.test/**',serve)
    ev=lambda js:pg.evaluate(js)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(600)
    tabs=await pg.locator('#aiProv button').all_inner_texts();r('Tabs: ChatGPT · Gemini · API key (no Claude outside Claude)',tabs==['ChatGPT','Gemini','API key'],tabs)
    r('ChatGPT app is the default',await pg.locator('#aiProv button.on').inner_text()=='ChatGPT')
    await pg.locator('[data-t="photos"]').tap();await pg.set_input_files('#file',[ROOT+'/photos/beach.jpg',ROOT+'/photos/surf.jpg']);await pg.wait_for_timeout(1200)
    await pg.locator('[data-t="templates"]').tap();await pg.wait_for_timeout(300)
    await pg.locator('#aiVibe').fill('warm Goa trip recap')
    await pg.locator('#appSend').tap();await pg.wait_for_timeout(1500)
    sh=await ev('window.__shared');r('Share sheet gets the 2 photos + instructions',sh and len(sh['files'])==2 and 'json' in sh['text'] and 'Goa' in sh['text'],sh and sh['files'])
    clip=await ev('navigator.clipboard.readText()');r('Instructions copied to clipboard',clip.startswith('You are a senior art director') and 'code block' in clip,len(clip))
    r('Guidance shown after sharing','Paste' in await pg.locator('#aiOut').inner_text(),await pg.locator('#aiOut').inner_text())
    # user returns: page reloaded by Android
    await pg.reload();await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(800)
    await pg.locator('#aiReply').fill(REPLY);await pg.wait_for_timeout(600)
    L=await ev('__snap.D.layers.map(l=>l.type+":"+(l.src?__snap.IMG[l.src].name:(l.text||""))).join(" | ")')
    r('Pasting the reply builds the layout (after a reload)',L.startswith('photo:surf.jpg | photo:beach.jpg | text:Salt'),L)
    # global paste anywhere
    await pg.locator('[data-t="photos"]').tap();await ev("navigator.clipboard.writeText("+json.dumps(json.dumps(LAYOUT))+")");await ev("document.dispatchEvent(Object.assign(new Event('paste',{bubbles:true}),{clipboardData:{getData:()=>"+json.dumps(json.dumps(LAYOUT))+",items:[]}}))");await pg.wait_for_timeout(400)
    r('Pasting the JSON anywhere also builds it',await ev('__snap.D.layers.length')==3)
    # bad paste
    await pg.locator('[data-t="templates"]').tap();await pg.locator('#aiReply').fill('Sure! I can help with that.');await pg.locator('#appBuild').tap();await pg.wait_for_timeout(300)
    r('Half-copied reply gives a clear hint','full reply' in await pg.locator('#aiOut').inner_text())
    # Gemini tab
    await pg.locator('#aiProv [data-v="app-gemini"]').tap();await pg.wait_for_timeout(200)
    r('Gemini tab says "Send photos to Gemini app"',await pg.locator('#appSend').inner_text()=='Send photos to Gemini app')
    # desktop fallback (no share sheet)
    ctx2=await b.new_context(service_workers='block',viewport={'width':1440,'height':900});await ctx2.add_init_script('navigator.canShare=()=>false');pg2=await ctx2.new_page();await pg2.route('https://app.test/**',serve)
    pg2.on('pageerror',lambda e:errs.append(str(e)))
    await pg2.goto('https://app.test/index.html');await pg2.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg2.wait_for_timeout(500)
    await pg2.click('#appSend');await pg2.wait_for_timeout(1500)
    r('Desktop fallback: Open ChatGPT link + copy/save buttons',await pg2.locator('#appFb a[href="https://chatgpt.com/"]').count()==1 and await pg2.locator('#appCopy').count()==1 and await pg2.locator('#appSave').count()==1)
    await pg.screenshot(path='/tmp/app_m.png');await pg2.screenshot(path='/tmp/app_d.png')
    r('No JS errors',not errs,errs[:3]);await b.close()
asyncio.run(main())
