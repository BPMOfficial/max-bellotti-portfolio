/** Share of the opening scroll given to the film; the rest docks the rod. */
export const FILM_END = 0.88;

/**
 * The two cuts of the lathe film, and where the rod stands in the last frame
 * that shows it, as shares of the frame. blender/lathe/encode_exit.py prints
 * these numbers.
 */
export const CUTS = {
  wide: { dir: "/seq/lathe/d", count: 124, w: 1600, h: 900, x: 0.67, shank: 0.0537, top: 0.1867, bottom: 0.8156 },
  tall: { dir: "/seq/lathe/m", count: 83, w: 720, h: 1080, x: 0.65, shank: 0.1417, top: 0.1833, bottom: 0.8222 },
};

/** The rod's own proportions, all relative to the width of its thick end. */
export const ROD = {
  cap: "320 / 14",
  neck: "320 / 157",
  shank: 5.12,
  pitch: 0.0702,
  /** thread turns in one repeat of rod/thread.webp */
  pitches: 4,
  nut: 0.72,
};
