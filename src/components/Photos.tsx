"use client";

import Image from "next/image";
import { useCallback, useEffect, useRef, useState } from "react";
import type { Photo } from "@/lib/content";

/** Full-screen viewer: arrows, swipe-free buttons, Escape. */
function Viewer({
  photos,
  at,
  setAt,
}: {
  photos: Photo[];
  at: number | null;
  setAt: (i: number | null) => void;
}) {
  const dialog = useRef<HTMLDialogElement>(null);
  const open = at !== null;

  useEffect(() => {
    if (open) dialog.current?.showModal();
    else dialog.current?.close();
  }, [open]);

  const step = (d: number) =>
    at !== null && setAt((at + d + photos.length) % photos.length);
  const p = at === null ? null : photos[at];

  return (
    <dialog
      ref={dialog}
      onClose={() => setAt(null)}
      onClick={(e) => e.target === e.currentTarget && setAt(null)}
      onKeyDown={(e) => {
        if (e.key === "ArrowRight") step(1);
        if (e.key === "ArrowLeft") step(-1);
      }}
      aria-label={p?.alt ?? "Photo"}
      className="m-0 h-dvh max-h-none w-screen max-w-none bg-ground/95 text-chalk"
    >
      {p && (
        <div className="pointer-events-none flex h-full flex-col items-center justify-center gap-4 p-4 md:p-10">
          <Image
            key={p.src}
            src={p.src}
            alt={p.alt}
            width={p.w}
            height={p.h}
            sizes="100vw"
            className="pointer-events-auto max-h-[82dvh] w-auto object-contain"
          />
          <div className="pointer-events-auto flex items-center gap-6">
            <button type="button" onClick={() => step(-1)} aria-label="Previous photo" className="round">←</button>
            <p className="min-w-[12rem] text-center text-steel">{p.caption}</p>
            <button type="button" onClick={() => step(1)} aria-label="Next photo" className="round">→</button>
          </div>
          <button
            type="button"
            onClick={() => setAt(null)}
            aria-label="Close photo"
            className="round pointer-events-auto absolute right-4 top-4"
          >
            ✕
          </button>
        </div>
      )}
    </dialog>
  );
}

function Tile({ p, onOpen, sizes }: { p: Photo; onOpen: () => void; sizes: string }) {
  return (
    <button type="button" onClick={onOpen} className="group relative block h-full w-full overflow-hidden text-left">
      <Image
        src={p.src}
        alt={p.alt}
        width={p.w}
        height={p.h}
        sizes={sizes}
        draggable={false}
        className="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.03]"
      />
      <span className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-black/75 to-transparent px-4 pb-3 pt-12 text-[15px] text-chalk">
        {p.caption}
      </span>
    </button>
  );
}

/** One edge-to-edge strip at a single height, dragged or swiped sideways. */
export function Rail({ photos }: { photos: Photo[] }) {
  const track = useRef<HTMLDivElement>(null);
  const [at, setAt] = useState<number | null>(null);
  const [ends, setEnds] = useState({ start: true, end: false });
  const drag = useRef({ on: false, x: 0, left: 0, moved: false });

  const measure = useCallback(() => {
    const t = track.current;
    if (!t) return;
    const start = t.scrollLeft < 8;
    const end = t.scrollLeft + t.clientWidth > t.scrollWidth - 8;
    setEnds((e) => (e.start === start && e.end === end ? e : { start, end }));
  }, []);

  const by = (d: number) =>
    track.current?.scrollBy({ left: d * track.current.clientWidth * 0.7, behavior: "smooth" });

  return (
    <div className="relative">
      <div
        ref={track}
        onScroll={measure}
        onPointerDown={(e) => {
          if (e.pointerType !== "mouse" || e.button !== 0) return;
          drag.current = { on: true, x: e.clientX, left: track.current!.scrollLeft, moved: false };
        }}
        onPointerMove={(e) => {
          const d = drag.current;
          if (!d.on) return;
          if (e.buttons === 0) {
            d.on = false;
            return;
          }
          if (Math.abs(e.clientX - d.x) > 5) d.moved = true;
          if (d.moved) track.current!.scrollLeft = d.left - (e.clientX - d.x);
        }}
        onPointerUp={() => (drag.current.on = false)}
        onClickCapture={(e) => {
          if (!drag.current.moved) return;
          drag.current.moved = false;
          e.preventDefault();
          e.stopPropagation();
        }}
        className="rail fade-out flex h-[clamp(320px,62svh,680px)] cursor-grab gap-1 overflow-x-auto pr-10 md:pr-24 active:cursor-grabbing"
      >
        {photos.map((p, i) => (
          <div key={p.src} className="h-full shrink-0" style={{ aspectRatio: `${p.w} / ${p.h}` }}>
            <Tile p={p} onOpen={() => setAt(i)} sizes="(max-width: 768px) 90vw, 900px" />
          </div>
        ))}
      </div>
      <div className="gutter mt-4 flex justify-end gap-3">
        <button type="button" onClick={() => by(-1)} disabled={ends.start} aria-label="Earlier photos" className="round">←</button>
        <button type="button" onClick={() => by(1)} disabled={ends.end} aria-label="More photos" className="round">→</button>
      </div>
      <Viewer photos={photos} at={at} setAt={setAt} />
    </div>
  );
}

/**
 * A row that fills the full width exactly: each photo's share is its own
 * aspect ratio, so heights match and nothing is cropped. On phones it wraps.
 */
export function Row({ photos }: { photos: Photo[] }) {
  const [at, setAt] = useState<number | null>(null);
  return (
    <>
      <div className="flex flex-wrap gap-1 md:flex-nowrap">
        {photos.map((p, i) => (
          <div
            key={p.src}
            className="min-w-[40%] md:min-w-0"
            style={{ flex: `${p.w / p.h} 1 0%` }}
          >
            <div className="h-full" style={{ aspectRatio: `${p.w} / ${p.h}` }}>
              <Tile p={p} onOpen={() => setAt(i)} sizes={`(max-width: 768px) 60vw, ${Math.round((100 * p.w) / p.h / 3)}vw`} />
            </div>
          </div>
        ))}
      </div>
      <Viewer photos={photos} at={at} setAt={setAt} />
    </>
  );
}
