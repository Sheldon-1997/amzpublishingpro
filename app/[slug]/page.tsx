import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { businessFacts } from "../business-data";
import { ContentPage } from "../ContentPage";
import { fullTitle, pageSeo } from "../seo-data";
import { getPageRecord, pageRecords } from "../site-data";

type RouteProps = { params: Promise<{ slug: string }> };

export function generateStaticParams() {
  return pageRecords.map((page) => ({ slug: page.slug }));
}

export async function generateMetadata({ params }: RouteProps): Promise<Metadata> {
  const { slug } = await params;
  const page = getPageRecord(decodeURIComponent(slug));

  if (!page) return {};

  // Search title and description come from the search settings; the page's own
  // headline and intro stay as written for readers.
  const seo = pageSeo[page.slug];
  const pageTitle = seo?.title ?? page.title;
  const description = seo?.description ?? page.description;
  const title = fullTitle(pageTitle);

  return {
    title: { absolute: title },
    description,
    alternates: { canonical: page.canonical },
    openGraph: {
      type: "website",
      locale: "en_US",
      url: page.canonical,
      title,
      description,
      siteName: businessFacts.name,
      images: [{ url: "/og.png", width: 1200, height: 630, alt: businessFacts.name }],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: ["/og.png"],
    },
  };
}

export default async function ContentRoute({ params }: RouteProps) {
  const { slug } = await params;
  const page = getPageRecord(decodeURIComponent(slug));
  if (!page) notFound();
  return <ContentPage page={page} />;
}
