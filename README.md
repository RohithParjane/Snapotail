# Snapotail

A free collage and poster maker that runs entirely in the browser. Drop in screenshots or photos, pick an editorial template, and export to Figma, PNG or JPG. Photos are processed on your device and never uploaded.

Designed by [Rohit Parjane](https://www.linkedin.com/in/rohit-parjane/).

## What it does

- **Templates:** 12 editorial layouts: big-type pop-out, scrapbook, frame break, glass card, journey map, travel diary, cutout poster, kraft keepsake, seamless carousel, monthly recap, screenshot showcase and a blank canvas.
- **Free-form editing:** layers with move, resize, rotate, snapping guides, undo and redo, plus a layers panel.
- **Photo frames:** plain, polaroid, torn paper, film strip, browser window and phone. Double-tap a photo to pan, pinch or scroll it inside its frame, and double-tap again to recenter.
- **Hold and drag to swap** two photos.
- **Cutout studio:** auto background removal (OpenCV GrabCut, loaded on demand), Keep/Remove brushes, magic wand, box select, die-cut sticker outlines, and pop-out subjects that sit in front of text.
- **Collage tools:** Shuffle layout, outer margin, inner spacing, corner radius, six one-tap themes, and a background palette taken from your photos.
- **Sizes:** one-tap 4:5, 9:16, 1:1, 2:3 and 16:9, plus Instagram carousels of up to 10 slides that export as separate images.
- **Text and stickers:** 9 fonts, curved text, label pills and 18 vector decorations.
- **AI layout with the ChatGPT or Gemini app you already use:** no key and nothing to pay.
  1. Tap **Send photos to ChatGPT app** (or Gemini). Your photos go out through the phone's share sheet, and the design instructions are copied for you.
  2. In ChatGPT or Gemini, paste and send. Copy the reply's code block, come back, and paste it into Snapotail. The layout builds instantly and everything is editable.
  - **On desktop:** it opens chatgpt.com or gemini.google.com, with buttons to copy the instructions and save the photos to attach.
  - **API key (optional, one tap):** a Gemini key (free from [Google AI Studio](https://aistudio.google.com/apikey)) or an OpenAI key generates without the copy-paste. Keys stay in your browser only.
  - **Claude:** appears only when Snapotail is open inside the Claude app.
- **Reel templates:** copy the timing of any reel, then make your own version.
  - **Upload the reel** (Instagram's Share → Download, or a screen recording). Snapotail finds every cut, each clip's exact length, the transitions (cut, fade or flash) and the beat (BPM), and snaps the cuts to the beat. All of this happens on your device.
  - **Only have the link?** Tap-along mode plays the reel via Instagram's official embed while you tap at each cut. Snapotail works out the tempo from your taps.
  - **Know the lengths?** Type them, e.g. `3, 2, 4, 2.5`.
  - Fill the clips with your photos and videos (Auto-fill, or tap to place each one), adjust each clip's transition and motion, and export a silent 1080×1920 MP4. When you post it, add the original reel's sound in Instagram, and the clips will change on its beats.
- **Install it like an app (Android):** open the live site in Chrome and tap **⬇ Install app**. It works offline and appears in the share sheet. Share a screen recording to Snapotail to copy its reel timing, share photos to add them, or share a reel link from Instagram to open the link helper.
- **Shareable timing links:** "Share timing ↗" creates a link like `…/Snapotail/#t=3,2f,4x,2.5` that opens the same clip timing for anyone (f = fade, x = flash, z = zoom, s = slide). It contains only numbers, so nobody's video or music is shared. There are also basic starter timings.
- **Best moment:** for every video clip, Snapotail picks its most active seconds to fit the slot. Different slots from the same video get different moments, and a trim slider lets you choose by hand.
- **Video clips:** drop MP4/WebM/MOV clips into any frame. They show a ▶ badge in the editor, play inside their frame in video exports, and a carousel slide holding a clip exports as its own MP4. Clips are silent for now.
- **Video export:** animated MP4 (WebM where MP4 isn't supported) with Pop in, Fade or Ken Burns motion. Carousels pan across their slides like a Reel.
- **iPhone photos:** HEIC/HEIF files open in every browser, with in-browser conversion via `heic2any` where needed.
- **Export:** PNG (transparent background optional) and JPG at 1×–3×, SVG, and "Copy for Figma", which pastes as editable layers.
- **Drafts:** work auto-saves in IndexedDB on your device.
- **Works on Android phones:** touch gestures (pinch to resize or rotate, pinch to zoom) and a phone layout.

## Live

https://rohithparjane.github.io/Snapotail/

## Run it

It's one static page with no build step.

```bash
python3 -m http.server 8080
# open http://localhost:8080
```

Or turn on GitHub Pages (Settings → Pages → Deploy from branch → `main` / root).

## Tests

Playwright end-to-end tests cover desktop (49 checks) and an Android phone viewport with real touch events (28 checks).

```bash
pip install playwright && playwright install chrome
python3 tests/qa_desktop.py
python3 tests/qa_mobile.py
python3 tests/qa_ai.py      # Gemini / OpenAI API-key flow with mocked APIs
python3 tests/qa_app.py     # ChatGPT / Gemini app hand-off (share sheet + paste)
python3 tests/qa_video.py   # MP4 export (needs ffprobe)
sh tests/make_fixtures.sh && python3 tests/qa_reel.py && python3 tests/qa_pwa.py   # reel analysis on a synthetic reel with known cuts/beats
python3 tests/qa_vclip.py   # video clips in frames and carousels (needs /tmp/clip_*.mp4 test clips)
```

## Credits

- Sample photos are from [Unsplash](https://unsplash.com), used under the [Unsplash License](https://unsplash.com/license).
- Fonts are from Google Fonts. Background removal uses [OpenCV.js](https://docs.opencv.org/) via `@techstark/opencv-js`.
