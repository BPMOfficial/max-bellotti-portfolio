import type { Metadata } from "next";
import { Archivo } from "next/font/google";
import "./globals.css";

const archivo = Archivo({
  variable: "--font-archivo",
  axes: ["wdth"],
  subsets: ["latin"],
  display: "swap",
});

const SITE = "https://www.maxbellotti.com";

export const metadata: Metadata = {
  metadataBase: new URL(SITE),
  title: "Max Bellotti, mechanical engineer",
  description:
    "Mechanical engineering at Oregon State. Machined parts, CAD, lab work and games. Looking for a summer 2027 internship.",
  keywords: [
    "mechanical engineering",
    "aerospace",
    "Formula SAE",
    "Siemens NX",
    "COMSOL",
    "GD&T",
    "machining",
    "Oregon State University",
    "Max Bellotti",
  ],
  authors: [{ name: "Max Bellotti" }],
  openGraph: {
    title: "Max Bellotti, mechanical engineer",
    description:
      "Mechanical engineering at Oregon State, looking for a summer 2027 internship.",
    url: SITE,
    siteName: "Max Bellotti",
    type: "website",
    images: [{ url: "/seq/lathe/poster.jpg", width: 2400, height: 1350 }],
  },
  twitter: {
    card: "summary_large_image",
    title: "Max Bellotti, mechanical engineer",
    description:
      "Mechanical engineering at Oregon State, looking for a summer 2027 internship.",
    images: ["/seq/lathe/poster.jpg"],
  },
  robots: { index: true, follow: true },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html
      lang="en"
      className={`${archivo.variable} antialiased`}
    >
      <body className="bg-ground text-chalk">{children}</body>
    </html>
  );
}
