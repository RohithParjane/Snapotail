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
- **AI layout:** inside Claude, the app can send small previews of your screenshots to Claude, which designs a complete editable layout. It only does this when you tap Generate. Smart layout is the offline alternative.
- **Export:** PNG (transparent background optional) and JPG at 1×–3×, SVG, and "Copy for Figma", which pastes as editable layers.
- **Drafts:** work auto-saves in IndexedDB on your device.
- **Works on Android phones:** touch gestures (pinch to resize or rotate, pinch to zoom) and a phone layout.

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
```

## Credits

- Sample photos are from [Unsplash](https://unsplash.com), used under the [Unsplash License](https://unsplash.com/license).
- Fonts are from Google Fonts. Background removal uses [OpenCV.js](https://docs.opencv.org/) via `@techstark/opencv-js`.
