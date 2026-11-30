import type { Metadata } from "next";
import { PublishingSite } from "./PublishingSite";
import { businessFacts } from "./business-data";
import { fullTitle, homeSeo } from "./seo-data";

const title = fullTitle(homeSeo.title);

export const metadata: Metadata = {
  title: { absolute: title },
  description: businessFacts.description,
  openGraph: {
    type: "website",
    locale: "en_US",
    url: "/",
    title,
    description: businessFacts.description,
    siteName: businessFacts.name,
    images: [{ url: "/og.png", width: 1200, height: 630, alt: businessFacts.name }],
  },
  twitter: {
    card: "summary_large_image",
    title,
    description: businessFacts.description,
    images: ["/og.png"],
  },
};

export default function Home() {
  return <PublishingSite />;
}
