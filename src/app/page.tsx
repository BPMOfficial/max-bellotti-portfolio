import Image from "next/image";
import type { CSSProperties, ReactNode } from "react";
import { CaseModel } from "@/components/CaseModel";
import { Clip } from "@/components/Clip";
import { Deck } from "@/components/Deck";
import { Lathe } from "@/components/Lathe";
import { MailLinks } from "@/components/MailLinks";
import { Rail, Row } from "@/components/Photos";
import { Pinsetter } from "@/components/Pinsetter";
import { Shots } from "@/components/Shots";
import { DRAWINGS, LAB, NAV, NAVIER, PARTS, PROFILE, RACECAR } from "@/lib/content";

function Head({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="gutter mb-8 flex flex-col gap-3 md:mb-10 md:flex-row md:items-end md:justify-between md:gap-12">
      <h2 className="h2 max-w-[16ch]">{title}</h2>
      {children && <p className="lede md:max-w-[44ch]">{children}</p>}
    </div>
  );
}

export default function Home() {
  return (
    <>
      <header className="fixed inset-x-0 top-0 z-40 bg-ground/75 backdrop-blur-md">
        <div className="gutter flex h-16 items-center gap-6">
          <a href="#top" className="mr-auto text-[17px] font-semibold tracking-tight">
            Max Bellotti
          </a>
          <nav aria-label="Sections" className="hidden gap-6 lg:flex">
            {NAV.map((n) => (
              <a key={n.href} href={n.href} className="text-[15px] text-steel transition-colors hover:text-chalk">
                {n.label}
              </a>
            ))}
          </nav>
          <a href={PROFILE.resume} target="_blank" className="btn btn-sm">
            Resume
          </a>
        </div>
      </header>

      <main>
        <Lathe>
          <div className="hero-copy gutter absolute inset-x-0 top-[13svh] md:top-auto md:bottom-[12svh]">
            <h1 className="h1">
              Max
              <br />
              Bellotti
            </h1>
            <p className="lede mt-5 max-w-[30ch] text-chalk">
              I design parts, then cut them myself on manual machines.
            </p>
            <p className="mt-3 max-w-[38ch] text-steel">
              Mechanical engineering, Oregon State. Looking for a summer 2027 internship.
            </p>
          </div>
          {[
            ["Turn it to size", 0.36, 0.52],
            ["Break the edge", 0.53, 0.61],
            ["Cut the thread", 0.66, 0.88],
          ].map(([label, a, b]) => (
            <p
              key={label}
              aria-hidden
              className="cue h2 gutter absolute right-0 top-[14svh] text-right"
              style={{ "--a": a, "--b": b } as CSSProperties}
            >
              {label}
            </p>
          ))}
        </Lathe>

        <section id="parts" className="pt-16 md:pt-20">
          <Head title="Cut by hand">
            Manual lathe and mill, working from the print. The rod above is modeled on the real ones here.
          </Head>
          <Rail photos={PARTS} />
        </section>

        <section id="racecar" className="section">
          <div className="grid gap-1 lg:grid-cols-[1.9fr_1fr]">
            <div className="relative aspect-[3/2]">
              <Image
                src="/img/fsae/car.jpg"
                alt="The Global Formula Racing car in the paddock, wearing number 1."
                fill
                sizes="(max-width: 1024px) 100vw, 66vw"
                className="object-cover"
              />
            </div>
            <div className="relative min-h-[320px] max-lg:hidden">
              <Image
                src="/img/fsae/trophy.jpg"
                alt="The Formula SAE Michigan first place overall trophy at sunset."
                fill
                sizes="33vw"
                className="object-cover object-[50%_80%]"
              />
            </div>
          </div>
          <div className="gutter mt-8 grid gap-x-14 gap-y-8 lg:grid-cols-[1fr_1.6fr]">
            <h2 className="h2">My parts on the car that won FSAE Michigan 2026</h2>
            <dl className="grid gap-x-10 gap-y-6 sm:grid-cols-2">
              {RACECAR.map((r) => (
                <div key={r.k}>
                  <dt className="text-[19px] font-semibold">{r.k}</dt>
                  <dd className="mt-1 text-steel">{r.v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </section>

        <section id="case" className="section">
          <Head title="A metal case for a glass vial">
            It carries 10 mL of fragrance without letting it touch metal. Four design iterations, two rounds of
            prints, then 6061 aluminum held to ±0.005 in.
          </Head>
          <div className="grid items-stretch gap-1 lg:grid-cols-[1.7fr_1fr]">
            <CaseModel />
            <div className="grid grid-cols-2 gap-1 lg:grid-cols-1">
              <div className="relative min-h-[260px]">
                <Image
                  src="/img/precision/print-iterations.jpg"
                  alt="A white printed case body with red and black cap prototypes."
                  fill
                  sizes="(max-width: 1024px) 50vw, 38vw"
                  className="object-cover object-[50%_35%]"
                />
              </div>
              <div className="relative min-h-[260px]">
                <Image
                  src="/img/precision/vials-envelope.jpg"
                  alt="The case with a red cap beside the glass vials it was sized around."
                  fill
                  sizes="(max-width: 1024px) 50vw, 38vw"
                  className="object-cover"
                />
              </div>
            </div>
          </div>
        </section>

        <section id="drawings" className="section">
          <div className="gutter grid items-center gap-x-16 gap-y-8 lg:grid-cols-[1fr_1.7fr]">
            <div>
              <h2 className="h2">Drawn so someone else can make it</h2>
              <p className="lede mt-4">Siemens NX. Flick through the sheets.</p>
            </div>
            <Deck cards={DRAWINGS} />
          </div>
        </section>

        <section id="lab" className="section">
          <Head title="Wirz Aerospace Lab">
            I measure the vacuum chambers and model them in NX, run Joule heating FEA in COMSOL, and built the stand
            that carries two of them.
          </Head>
          <Row photos={LAB} />
        </section>

        <section id="navier" className="section">
          <Head title="Navier, electric hydrofoils">
            Two summers as an intern. Parts I designed in Onshape and printed shipped to the first customers.
          </Head>
          <Row photos={NAVIER} />
        </section>

        <section id="pinsetter" className="section">
          <Head title="I kept these running">
            A year on AMF 82-70 pinsetters. I traced the pin jams to the distributor arm, in amber, dropping pins out
            of time with its travel. Resetting bolt torques cut downtime 15%.
          </Head>
          <Pinsetter />
        </section>

        <section id="games" className="section">
          <div className="relative h-[clamp(420px,56.25vw,92svh)] overflow-hidden">
            <Clip alt="Forsaken Sword gameplay: boss fights on a storm-lit tower and a pirate deck." />
            <div className="pointer-events-none absolute inset-0 bg-gradient-to-t from-ground via-ground/20 to-transparent" />
            <div className="gutter absolute inset-x-0 bottom-8 flex flex-wrap items-end justify-between gap-6">
              <div>
                <h2 className="h2">Forsaken Sword</h2>
                <p className="lede mt-2">My dungeon game for iPhone, iPad and Mac. Beta is free.</p>
              </div>
              <a href={PROFILE.game} target="_blank" rel="noopener" className="btn btn-hot">
                Play it
              </a>
            </div>
          </div>
          <div className="mt-1 grid gap-1 md:grid-cols-[2fr_1fr]">
            <div className="relative aspect-video overflow-hidden md:aspect-auto md:h-[clamp(320px,37vw,620px)]">
              <Shots
                shots={[
                  { src: "/img/apps/shop-wide.jpg", alt: "A lantern-lit underground machine shop from Max's machining game." },
                  { src: "/img/apps/shop-saw.jpg", alt: "" },
                  { src: "/img/apps/shop-wrecks.jpg", alt: "" },
                ]}
              />
              <p className="tile-text">
                <b>Machining game</b> Read the print, make the part, get graded. In development.
              </p>
            </div>
            <div className="relative aspect-video overflow-hidden md:aspect-auto">
              <Image
                src="/img/apps/car-teaser.jpg"
                alt="A brake rotor and hub modeled in 3D, in near darkness."
                fill
                sizes="(max-width: 768px) 100vw, 34vw"
                className="object-cover"
              />
              <p className="tile-text">
                <b>Something for cars</b> Under wraps for now.
              </p>
            </div>
          </div>
        </section>
      </main>

      <footer id="contact" className="gutter pb-14 pt-24 md:pt-32">
        <h2 className="h1 max-w-[14ch]">Hire me for summer 2027</h2>
        <div className="mt-10 flex flex-wrap gap-3">
          <a href={PROFILE.resume} target="_blank" className="btn btn-hot">
            Resume (PDF)
          </a>
          <MailLinks className="btn" />
          <a href={PROFILE.linkedin} target="_blank" rel="noopener" className="btn">
            LinkedIn
          </a>
          <a href={PROFILE.game} target="_blank" rel="noopener" className="btn">
            forsakensword.com
          </a>
        </div>
        <p className="mt-14 text-[15px] text-steel-dim">
          Honors B.S. Mechanical Engineering, Oregon State University, June 2028. Event photos by Global Formula Racing
          photographers. Navier photo courtesy of Navier.
        </p>
      </footer>
    </>
  );
}
