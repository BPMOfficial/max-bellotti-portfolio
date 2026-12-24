/** Every word and photo on the page. Keep captions to a few words. */

export const PROFILE = {
  name: "Max Bellotti",
  linkedin: "https://www.linkedin.com/in/max-bellotti-719903284/",
  game: "https://forsakensword.com",
  resume: "/Max-Bellotti-Resume.pdf",
  // assembled in the browser so the addresses are not in the served markup
  emails: [
    ["bellottimedia", "gmail.com"],
    ["maxbellotti29", "gmail.com"],
  ] as const,
};

export type Photo = {
  src: string;
  w: number;
  h: number;
  alt: string;
  caption: string;
};

export const NAV = [
  { href: "#parts", label: "Parts" },
  { href: "#racecar", label: "Race car" },
  { href: "#case", label: "Case" },
  { href: "#drawings", label: "Drawings" },
  { href: "#lab", label: "Lab" },
  { href: "#pinsetter", label: "Pinsetter" },
  { href: "#games", label: "Games" },
];

/** Shown at equal height and natural proportions, so nothing is cropped. */
export const PARTS: Photo[] = [
  { src: "/img/shop/steel-rods.jpg", w: 1400, h: 1050, caption: "Steel rods, turned and threaded", alt: "Two turned steel rods with reduced, threaded ends resting on a shop rag." },
  { src: "/img/shop/lathe-facing.jpg", w: 787, h: 1400, caption: "On the manual lathe", alt: "Max leaning over a manual lathe, hand on the carriage wheel." },
  { src: "/img/shop/clevises.jpg", w: 1050, h: 1400, caption: "Suspension clevises", alt: "Machined aluminum clevises on a wooden bench beside a spherical rod end." },
  { src: "/img/shop/hardpoint-blanks.jpg", w: 1050, h: 1400, caption: "Chassis hardpoint blanks", alt: "Stacked aluminum blocks beside a mill vise." },
  { src: "/img/shop/lathe-dro.jpg", w: 1400, h: 1050, caption: "The Sharp lathe, DRO live", alt: "A Sharp manual lathe with its digital readout lit." },
  { src: "/img/shop/bushings.jpg", w: 1050, h: 1400, caption: "Turned and bored bushings", alt: "Six turned steel bushings on a dark shop mat with metal chips." },
  { src: "/img/shop/mill-drilling.jpg", w: 1050, h: 1400, caption: "Drilling on the mill", alt: "A drill bit above an aluminum plate clamped in a mill vise." },
  { src: "/img/shop/milled-part-5282.jpg", w: 1050, h: 1400, caption: "Milled and tapped", alt: "A small milled and tapped steel part held between two fingers beside a hand sketch." },
  { src: "/img/shop/mill-setup.jpg", w: 1050, h: 1400, caption: "5/16 in, set true", alt: "A steel block held in a mill vise under a 5/16 inch tool." },
  { src: "/img/shop/qual-lathe.jpg", w: 1050, h: 1400, caption: "Lathe qualification", alt: "A signed lathe qualification sheet with a knurled handle and a turned collar." },
  { src: "/img/shop/qual-mill.jpg", w: 1050, h: 1400, caption: "Mill qualification", alt: "A signed mill qualification sheet with three machined test pieces." },
];

export const RACECAR = [
  { k: "Uprights and clevises", v: "Machined to print on manual mill and lathe." },
  { k: "Chassis hardpoints", v: "Milled in a week, then bonded into the carbon monocoque." },
  { k: "Accumulator retaining plate", v: "Designed in NX. Version one was rejected in review, so I redesigned it around how it gets made." },
  { k: "Outboard drawings", v: "ASME Y14.5 drawings for the cost event." },
];

export const DRAWINGS: Omit<Photo, "caption">[] = [
  { src: "/img/precision/case-drawing.jpg", w: 1400, h: 1017, alt: "Drawing of the decant case body and cap in orthographic and section views." },
  { src: "/img/cad/nx-drawing-sheet.jpg", w: 1400, h: 1062, alt: "Siemens NX drawing sheet of an angled bracket: orthographic views, a section, a detail and a shaded isometric." },
  { src: "/img/cad/threaded-bushing.jpg", w: 1400, h: 990, alt: "Threaded bushing drawing with a full section showing the M4 thread." },
  { src: "/img/cad/exploded-assembly.jpg", w: 1400, h: 990, alt: "Exploded assembly drawing with numbered balloons and a parts table." },
  { src: "/img/cad/bearing-housing.jpg", w: 1400, h: 1100, alt: "Siemens NX model of a split bearing housing with bolts and two bores." },
];

export const LAB: Photo[] = [
  { src: "/img/wirz/plasma-discharge.jpg", w: 1400, h: 1050, caption: "A discharge in the lab's chamber", alt: "A bright plasma discharge inside a vacuum chamber." },
  { src: "/img/wirz/frame-gussets.jpg", w: 1050, h: 1400, caption: "Test stand I built", alt: "An aluminum extrusion test stand on casters with gusset plates bolted at the joints." },
  { src: "/img/wirz/lab-layout-nx.jpg", w: 1400, h: 994, caption: "The lab, modeled in NX", alt: "Cutaway Siemens NX model of the lab building with vacuum chambers placed to scale." },
];

export const NAVIER: Photo[] = [
  { src: "/img/navier/n30-foiling.jpg", w: 1050, h: 1400, caption: "The N30, flying", alt: "The blue Navier N30 hydrofoil boat riding above the water on its foils." },
  { src: "/img/navier/coasters.jpg", w: 1400, h: 1289, caption: "Shipped to the first customer", alt: "Five 3D printed coasters with the Navier logo." },
  { src: "/img/navier/onshape-bench.jpg", w: 1050, h: 1400, caption: "Onshape model, real part", alt: "A laptop showing a CAD model next to the matching metal part." },
  { src: "/img/navier/helm.jpg", w: 1050, h: 1400, caption: "Evening water test", alt: "Max at the helm of the Navier N30 at night." },
];
