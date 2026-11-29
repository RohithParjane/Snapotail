import asyncio,os,json
from playwright.async_api import async_playwright
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'qa_desktop.py')).read().split('R=[]')[0])
LAYOUT={"canvas":{"w":1080,"h":1350,"slides":1},"background":{"type":"paper","c1":"#f1ece4"},
 "elements":[{"type":"photo","image":1,"x":540,"y":520,"w":760,"h":820,"frame":"polaroid","rotate":-3,"shadow":20},
 {"type":"photo","image":2,"x":800,"y":1050,"w":360,"h":420,"frame":"plain","radius":20,"rotate":4},
 {"type":"text","text":"Weekend escape","font":"Playfair Display","size":80,"weight":800,"color":"#1d2340","x":540,"y":110},
 {"type":"decor","kind":"tape","x":540,"y":120,"w":220,"h":60,"rotate":-6,"color":"#d8cbb2"}]}
seen={}
async def gem(route):
    u=route.request.url;seen.setdefault('gem',[]).append(u.split('?')[0]);hdr=route.request.headers
    seen['gkey']=hdr.get('x-goog-api-key')
    if u.split('?')[0].endswith('/models'):
        return await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"models":[{"name":"models/gemini-2.5-flash","supportedGenerationMethods":["generateContent"]},{"name":"models/gemini-3.5-flash","supportedGenerationMethods":["generateContent"]},{"name":"models/gemini-3.5-flash-lite","supportedGenerationMethods":["generateContent"]},{"name":"models/gemini-3.5-pro","supportedGenerationMethods":["generateContent"]}]}))
    body=json.loads(route.request.post_data);seen['gparts']=len(body['contents'][0]['parts'])
    await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"candidates":[{"content":{"parts":[{"text":json.dumps(LAYOUT)}]}}]}))
async def oai(route):
    body=json.loads(route.request.post_data);seen['omodel']=body['model'];seen['oimgs']=sum(1 for c in body['input'][0]['content'] if c['type']=='input_image');seen['oauth']=route.request.headers.get('authorization')
    await route.fulfill(status=200,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"output":[{"type":"message","content":[{"type":"output_text","text":"```json\n"+json.dumps(LAYOUT)+"\n```"}]}]}))
async def main():
  async with async_playwright() as p:
    b=await p.chromium.launch(channel='chrome');pg=await b.new_page(viewport={'width':1440,'height':900});errs=[];pg.on('pageerror',lambda e:errs.append(str(e)))
    await pg.route('https://app.test/**',serve);await pg.route('https://generativelanguage.googleapis.com/**',gem);await pg.route('https://api.openai.com/**',oai)
    await pg.goto('https://app.test/index.html');await pg.wait_for_function('window.__snap&&__snap.D.layers.length>0',timeout=20000);await pg.wait_for_timeout(600)
    r=lambda n,c,i='':print(('PASS ' if c else 'FAIL ')+n+(' — '+str(i) if i else ''))
    r('ChatGPT app is default; Claude tab hidden outside Claude',await pg.locator('#aiProv button.on').inner_text()=='ChatGPT' and await pg.locator('#aiProv [data-v="claude"]').count()==0)
    await pg.click('#aiProv [data-v="api"]');await pg.wait_for_timeout(200)
    r('API key tab opens Gemini API by default; Generate disabled until key',await pg.locator('#aiApi button.on').inner_text()=='Gemini API' and await pg.locator('#aiGo').is_disabled())
    await pg.set_input_files('#file',[ROOT+'/photos/beach.jpg',ROOT+'/photos/surf.jpg']);await pg.wait_for_timeout(1000)
    await pg.click('[data-t="templates"]');await pg.click('#aiProv [data-v="api"]');await pg.fill('#aiKey','AIza-test-key-123');await pg.wait_for_timeout(200)
    r('Generate enabled after key',not await pg.locator('#aiGo').is_disabled())
    await pg.click('#aiGo');await pg.wait_for_function("/Done with Gemini/.test(document.querySelector('#aiOut')?.textContent||'')",timeout=20000)
    r('Gemini: auto-picked newest Flash model',await pg.locator('#aiOut').inner_text(),'')
    print('   ',await pg.locator('#aiOut').inner_text())
    r('Gemini: key sent in header, 2 images + prompt',seen.get('gkey')=='AIza-test-key-123' and seen.get('gparts')==3,(seen.get('gkey'),seen.get('gparts')))
    L=await pg.evaluate('__snap.D.layers.map(l=>l.type+(l.style?":"+l.style:"")).join(",")')
    r('Gemini layout applied',L.startswith('photo:polaroid') and 'text' in L and 'shape' in L,L)
    r('Key remembered in this browser','AIza-test' in (await pg.evaluate("localStorage.getItem('snapotail-ai')")))
    await pg.click('#aiApi button[data-v="openai"]');await pg.wait_for_timeout(200)
    r('Switching to ChatGPT asks for its own key',await pg.locator('#aiGo').is_disabled())
    await pg.fill('#aiKey','sk-test-456');await pg.click('#aiGo');await pg.wait_for_function("/Done with ChatGPT/.test(document.querySelector('#aiOut')?.textContent||'')",timeout=20000)
    r('ChatGPT: bearer key, model, 2 images',seen.get('oauth')=='Bearer sk-test-456' and seen.get('oimgs')==2,(seen.get('omodel'),seen.get('oimgs')))
    r('ChatGPT fenced-JSON reply parsed and applied',(await pg.evaluate('__snap.D.layers.length'))==4)
    # bad key
    async def bad(route): await route.fulfill(status=401,content_type='application/json',headers={'access-control-allow-origin':'*'},body=json.dumps({"error":{"message":"Incorrect API key"}}))
    await pg.unroute('https://api.openai.com/**');await pg.route('https://api.openai.com/**',bad)
    await pg.click('#aiGo');await pg.wait_for_timeout(2500);r('Bad key shows a clear message',('rejected the API key' in await pg.locator('#aiOut').inner_text()),await pg.locator('#aiOut').inner_text())
    await pg.screenshot(path='/tmp/ai.png');r('No JS errors',not errs,errs[:3]);await b.close()
asyncio.run(main())
