# Max Bellotti: portfolio

Source for [maxbellotti.com](https://www.maxbellotti.com).

One page: a lathe that cuts as you scroll, a photo rail of machined parts, and
two 3D models you can work yourself.

## Stack

Next.js 16 (App Router), TypeScript, Tailwind v4 and three.js. three.js and the
models load only when their section is close.

```bash
npm install
npm run dev
npm run build   # what Vercel runs; it must pass
```

Every push to `main` deploys to maxbellotti.com.

## Layout

```
src/app/page.tsx      the page and its section text
src/lib/content.ts    links, photos, captions and contributions
src/lib/stage.ts      the three.js viewer shared by both models
src/components/       lathe scrubber, photo rail, card deck, models, video
public/seq/lathe/     lathe frames: d/ for wide screens, m/ for phones
public/models/        GLB models and the stills shown until they load
blender/              scripts that build the lathe, case and pinsetter
```

## 3D

- **Lathe:** rendered in Blender to a frame sequence, drawn to a canvas by
  scroll position. The finished rod then leaves the machine and becomes the
  page's scroll bar (`src/components/RodBar.tsx`). `blender/lathe/exit.py` and
  `encode_exit.py` make those frames and the bar's pictures.
  The film and the rod both follow `src/lib/playhead.ts`, which eases the scroll.
- **Decant case and pinsetter:** GLB files with one animation clip each. The
  slider scrubs the case; the button plays the pinsetter.

Models render only while on screen. With reduced motion switched on, the lathe
shows one still frame and nothing plays by itself. If WebGL is missing, the still
image stays.

## Photo credit

Event photos by Formula SAE and Global Formula Racing photographers. Navier boat
photo courtesy of Navier. Everything else by Max Bellotti.
