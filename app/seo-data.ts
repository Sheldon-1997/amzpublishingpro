// Search settings for every page: the title and description search engines
// show, the keyword phrase that leads each headline, the questions and answers
// printed on the page, and the structured data built from all of it.
//
// Rules:
//   - A title stays near 60 characters including the brand.
//   - A description stays under 160 characters and describes the page truthfully.
//   - Every question and answer here is printed on the page it belongs to.
//     Structured data never says something the visitor cannot read.
//   - Platform names (Amazon, Kindle, KDP) appear only on /kdp-publishing and
//     in the homepage KDP section.
import { buildOrganizationStructuredData, businessFacts } from "./business-data";

// Date of the last content change, used as lastmod in the sitemap.
export const siteUpdated = "2026-12-01";

// Google Search Console HTML tag verification code (the content value only).
// It is a public ownership proof, printed in the page source, not a secret.
// The same property is also proven by public/google1d2ec52342b3c51d.html.
// Removing either proof can end the verification.
export const googleSiteVerification = "BtRLNN7kHpVY64FiAZqkepQuP8Z4hwMkKCEssWKStqE";

// IndexNow key. The same value is the name and content of public/<key>.txt.
// It is a public ownership proof that search engines read from the site.
export const indexNowKey = "8d76539b7812ca64a7f3449b3a668016";

export type Faq = { question: string; answer: string };

export type PageSeo = {
  title: string;
  description: string;
  // Leads the page headline. Empty when the headline already is the keyword.
  keyword: string;
  serviceType?: string;
  pageType?: "AboutPage" | "ContactPage" | "CollectionPage";
  faqs?: Faq[];
};

const name = businessFacts.name;

export const homeSeo = {
  title: "Book Publishing Services for Authors",
  keyword: "Book publishing services for independent authors",
};

export const homeFaqs: Faq[] = [
  { question: "Do you publish directly as the book's publisher?", answer: `${name} provides paid publishing services. The publishing account, ISBN, imprint, files, and rights arrangement should be confirmed in the project scope.` },
  { question: "Do you guarantee 70% royalties or sales?", answer: "No. Royalty eligibility, pricing, sales, reviews, rankings, and retailer availability depend on platform rules and market demand." },
  { question: "Can I hire only editing or cover design?", answer: "Yes. Each service can be scoped independently, or combined into a coordinated production plan." },
  { question: "Do you need my full manuscript through the website?", answer: "No. Start with a project summary. Full manuscripts should be transferred only through an agreed, secure project workflow." },
  { question: "Is there an online checkout?", answer: "No. The website collects a project inquiry. Pricing and deliverables are confirmed in a written quotation and agreement." },
];

export const pageSeo: Record<string, PageSeo> = {
  services: {
    title: "Self-Publishing Services for Authors",
    description: "Self-publishing services for authors: ghostwriting, editing, cover design, formatting, publishing setup, and book marketing. Hire one or combine several.",
    keyword: "Self-Publishing Services",
    pageType: "CollectionPage",
    faqs: [
      { question: "Which self-publishing services do you offer?", answer: "Ghostwriting, developmental editing, copyediting and proofreading, book formatting, cover design, publishing setup for eBook, paperback, and hardcover, author brand content, and book marketing." },
      { question: "Can I hire just one service?", answer: "Yes. Each service can be scoped on its own, or several can be combined into one production plan that follows the stage your manuscript is in." },
      { question: "How is the price decided?", answer: "There is no online checkout. After we review your project, you receive a written quotation that lists the scope, the deliverables, and the review stages." },
      { question: "Do I keep the rights to my book?", answer: "Your manuscript stays yours. Ownership of the files, ISBN, and publishing account is written into the project scope before work starts." },
    ],
  },
  "book-publishing": {
    title: "eBook, Paperback & Hardcover Publishing",
    description: "Book publishing services for eBook, paperback, and hardcover. We prepare files, metadata, and categories so your book is released correctly in your account.",
    keyword: "Book Publishing Services",
    serviceType: "Book publishing setup",
    faqs: [
      { question: "What does a book publishing service include?", answer: "We prepare your finished manuscript and cover for release: the publishing checklist, title details and description, categories and keywords, file checks against each platform's requirements, and a final quality review before publication." },
      { question: "Who owns the book and the publishing account?", answer: "Ownership of the manuscript, design files, ISBN, publishing account, and royalty access is documented before submission, so you know exactly what is yours." },
      { question: "Can you publish my book as an eBook, paperback, and hardcover?", answer: "Yes. We prepare each format you choose and check that the interior and cover files match that format's size and print requirements." },
      { question: "Do you guarantee sales or bestseller rankings?", answer: "No. Platform eligibility, royalties, ranking, and sales depend on platform rules and reader demand. Our work is to make sure the book is correctly prepared and presented." },
      { question: "How long does it take to publish a book?", answer: "It depends on how finished the manuscript and cover are and how many formats you want. The schedule is confirmed in the written scope before work starts." },
    ],
  },
  "kdp-publishing": {
    title: "Amazon KDP Publishing Help for Authors",
    description: "Amazon KDP publishing help for authors: Kindle eBook, paperback, and hardcover setup in your own KDP account. Independent service, not affiliated with Amazon.",
    keyword: "Amazon KDP Publishing Services",
    serviceType: "Publishing setup on Kindle Direct Publishing",
    faqs: [
      { question: "What is Amazon KDP?", answer: "Kindle Direct Publishing (KDP) is Amazon's self-publishing platform. Authors use it to publish Kindle eBooks, paperbacks, and hardcovers and to sell them on Amazon." },
      { question: "Do I keep my rights and royalties when you set up my book on KDP?", answer: "Yes. The book is published from your own KDP account. Amazon pays royalties to you directly, and you keep control of the title, the files, and the pricing." },
      { question: "Do you need my Amazon password?", answer: "No. We never ask for passwords or one time codes. You stay signed in on your side while we prepare everything and guide each step of the setup." },
      { question: "Can you set up Kindle eBook, paperback, and hardcover editions?", answer: "Yes. We prepare the interior and cover files for each edition you choose and check them against KDP's file and print requirements." },
      { question: "How long does KDP take to approve a book?", answer: "KDP reviews every title before it goes live. The timing is set by KDP and can vary, so we plan the release date with room for that review." },
      { question: `Is ${name} part of Amazon?`, answer: `No. ${name} is an independent company. It is not affiliated with, endorsed by, or sponsored by Amazon.` },
    ],
  },
  ghostwriting: {
    title: "Professional Book Ghostwriting Services",
    description: "Book ghostwriting services that turn your idea, notes, or interviews into a complete manuscript in your voice, with chapter reviews and a written agreement.",
    keyword: "Book Ghostwriting Services",
    serviceType: "Book ghostwriting",
    faqs: [
      { question: "How does book ghostwriting work?", answer: "We start with your idea, notes, interviews, or early draft and agree on the reader, tone, length, and outline. The book is then drafted one chapter at a time, and you review it in scheduled revision rounds." },
      { question: "Will the book sound like me?", answer: "That is the purpose of the process. We align voice and tone early and keep adjusting them as you review each chapter." },
      { question: "Who owns the manuscript, and whose name goes on it?", answer: "Confidentiality, credit, source ownership, and final manuscript rights are stated in the project agreement before writing begins." },
      { question: "What do you need from me to start?", answer: "A short summary of the book, who it is for, and whatever material you already have, such as notes, recordings, articles, or a partial draft." },
    ],
  },
  editing: {
    title: "Book Editing & Proofreading Services",
    description: "Book editing services for every stage: developmental editing, line editing, copyediting, and proofreading, scoped in writing before work starts.",
    keyword: "Book Editing and Proofreading Services",
    serviceType: "Book editing and proofreading",
    faqs: [
      { question: "Which type of editing does my book need?", answer: "It depends on the stage. Developmental editing fixes structure, plot, or argument. Line and copyediting refine the language. Proofreading is the last check after formatting. We review the manuscript stage and recommend the right level." },
      { question: "What is the difference between copyediting and proofreading?", answer: "Copyediting corrects grammar, spelling, punctuation, usage, and consistency in the manuscript. Proofreading happens after formatting and catches remaining typos, spacing, and layout slips on the final pages." },
      { question: "Will editing change my voice?", answer: "No. Edits and notes are shown in the manuscript for you to accept or reject, and a style sheet keeps your choices consistent." },
      { question: "Can I hire editing without the other services?", answer: "Yes. Editing can be scoped on its own or combined with formatting, cover design, and publishing setup." },
    ],
  },
  "book-formatting": {
    title: "Book Formatting Services: eBook & Print",
    description: "Book formatting services for eBook, paperback, and hardcover: clean typography, correct trim, margins, and bleed, with files checked to platform requirements.",
    keyword: "Book Formatting Services",
    serviceType: "Book formatting and interior layout",
    faqs: [
      { question: "What is book formatting?", answer: "Formatting turns an edited manuscript into finished interior files: trim size, margins, typography, chapter openings, page numbers, contents, and navigation." },
      { question: "Do eBooks and print books need different files?", answer: "Yes. A print book is a fixed PDF built to an exact trim size with margins, bleed, and gutters. An eBook is reflowable with clickable contents, so it adapts to each screen." },
      { question: "Which files do I receive?", answer: "The agreed deliverables, and the terms for editable source files, are listed in the project scope before production starts." },
      { question: "Can you format books with images, tables, or illustrations?", answer: "Yes. Image and caption handling is part of the work, and the result is checked across common devices and in the print file." },
    ],
  },
  "cover-design": {
    title: "Custom Book Cover Design Services",
    description: "Custom book cover design for eBook, paperback, and hardcover: genre-led concepts, full print wraps with spine and back cover, and revisions to a clear brief.",
    keyword: "Book Cover Design Services",
    serviceType: "Book cover design",
    faqs: [
      { question: "What is included in book cover design?", answer: "Genre and audience research, more than one visual direction, title and author hierarchy, revisions against the brief, and final files for the formats you choose." },
      { question: "Do you design the full paperback and hardcover wrap?", answer: "Yes. The front, spine, and back cover are laid out as one wrap for print editions, along with the eBook front cover." },
      { question: "Are the covers on this website real projects?", answer: "The covers under client projects were designed for our authors. The genre samples are original concepts with illustrative titles and are labelled as samples." },
      { question: "Can I hire cover design without the other services?", answer: "Yes. Cover design can be scoped on its own or combined with editing, formatting, and publishing setup." },
    ],
  },
  "author-brand-content": {
    title: "Author Branding & Book Page Content",
    description: "Author branding services: author bio, profile setup guidance, series presentation, and retail page content that present you and your books consistently.",
    keyword: "Author Branding Services",
    serviceType: "Author branding and retail page content",
    faqs: [
      { question: "What is author branding?", answer: "It is the consistent way you and your books are presented: your biography and positioning, your profile, how a series is organized, and the visuals readers see next to your titles." },
      { question: "What is retail platform brand content?", answer: "Visual sections on a book's retail page, such as story modules, series comparisons, and author sections, prepared to the platform's image specifications." },
      { question: "Do you add award, review, or sales claims?", answer: "Only when they are supported by current records and permission. Unsupported performance claims are left out." },
    ],
  },
  "book-marketing": {
    title: "Book Marketing Services for Authors",
    description: "Book marketing services for authors: metadata and keyword research, launch planning, and ad campaign support, with honest reporting and no sales guarantees.",
    keyword: "Book Marketing Services",
    serviceType: "Book marketing and launch support",
    faqs: [
      { question: "What does book marketing include?", answer: "Metadata and description review, category and keyword research, audience and comparable title analysis, a launch calendar, and guidance on setting up retail ad campaigns." },
      { question: "Do you guarantee sales or bestseller status?", answer: "No. Marketing can improve preparation and reach, but no responsible service can guarantee sales, reviews, bestseller status, or return on ad spend." },
      { question: "When should I start marketing my book?", answer: "Before launch. The description, categories, and keywords are best settled before the book goes live, and a launch calendar gives the first weeks a plan." },
      { question: "How is the advertising budget handled?", answer: "You set the budget. It is agreed before a campaign starts, with checkpoints to review spend and results." },
    ],
  },
  "book-ad-campaigns": {
    title: "Book Advertising Campaign Setup",
    description: "Book advertising campaign setup for authors: keyword and product targeting, ad structure, budgets, and reporting, with no promised rankings or returns.",
    keyword: "Book Advertising Campaigns",
    serviceType: "Book advertising campaign setup",
  },
  "keyword-research": {
    title: "Book Keyword & Category Research",
    description: "Book keyword and category research built around reader intent, used for your metadata, description, category choices, and advertising campaigns.",
    keyword: "Book Keyword Research",
    serviceType: "Book keyword and category research",
  },
  "ecommerce-store-setup": {
    title: "Online Store Setup Services",
    description: "Online store setup support: catalog planning, listing content, store navigation, and handoff documentation, scoped in writing without performance promises.",
    keyword: "Online Store Setup",
    serviceType: "Online store setup",
  },
  "ecommerce-marketing": {
    title: "Online Store Marketing Services",
    description: "Online store marketing support for store owners: campaign, listing, search, and conversion reviews, described without performance promises.",
    keyword: "Online Store Marketing",
    serviceType: "Online store marketing",
  },
  about: {
    title: `About ${name}: Independent Publishing Services`,
    description: `${name} is an independent team providing editing, cover design, formatting, publishing setup, and author branding for self-publishing authors.`,
    keyword: `About ${name}`,
    pageType: "AboutPage",
  },
  portfolio: {
    title: "Book Cover Design Samples by Genre",
    description: "Browse book cover design samples by genre, from fiction, romance, and thrillers to memoir, self help, and children's books, each shown at full proportions.",
    keyword: "Book Cover Design Samples",
    pageType: "CollectionPage",
  },
  reviews: {
    title: `${name} Reviews: What Authors Say`,
    description: `Read reviews of ${name} from authors who worked with us on their books, published in their own words.`,
    keyword: `${name} Reviews`,
    pageType: "CollectionPage",
  },
  genres: {
    title: "Fiction & Nonfiction Book Genres We Support",
    description: "Book genres we support, from fiction, romance, and fantasy to memoir, business, and children's books, with sample cover concepts for each category.",
    keyword: "Book Genres We Support",
    pageType: "CollectionPage",
  },
  "how-it-works": {
    title: "How Our Book Publishing Process Works",
    description: "How our book publishing process works: manuscript and scope review, editing and design, formatting and quality checks, then platform setup and handoff.",
    keyword: "Our Book Publishing Process",
  },
  resources: {
    title: "Self-Publishing FAQ & Author Resources",
    description: "Straight answers to common self-publishing questions about cost, timing, rights, ISBNs, and formats, to read before you start production on your book.",
    keyword: "Self-Publishing Questions and Answers",
    faqs: [
      { question: "How much does it cost to self-publish a book?", answer: "It depends on the length of the manuscript, the level of editing it needs, the formats you want, and the design work involved. We review the project first and then send a written quotation, so there are no surprise charges." },
      { question: "How long does it take to self-publish a book?", answer: "The schedule depends on the stage of the manuscript and the services required. Editing and design take the most time. Dates are confirmed in the written scope before work starts." },
      { question: "Do I keep the rights to my book when I self-publish?", answer: "Yes. In self-publishing the author keeps the rights and publishes from their own account. Check that any service agreement states this clearly." },
      { question: "Do I need an ISBN?", answer: "Print editions need an ISBN. Some publishing platforms can provide one at no charge, while buying your own lets you name your own imprint as the publisher. Requirements for eBooks vary by platform." },
      { question: "Which formats should I publish in?", answer: "Most authors start with an eBook and a paperback. A hardcover and an audiobook can follow when the book has an audience for them. Each format needs its own files." },
      { question: "What is the difference between self-publishing and traditional publishing?", answer: "A traditional publisher buys rights and controls production and pricing. A self-publishing author keeps the rights, pays for or does the production work, and controls the release." },
    ],
  },
  contact: {
    title: `Contact ${name}: Start Your Book Project`,
    description: `Contact ${name} at ${businessFacts.phone.display} or ${businessFacts.email}. Tell us about your book and receive a written scope. No checkout required.`,
    keyword: `Contact ${name}`,
    pageType: "ContactPage",
  },
  "refund-and-cancellation": {
    title: "Refund & Cancellation Policy",
    description: `How to cancel a project or request a refund from ${name}, and how work in progress, deposits, and outside costs are handled.`,
    keyword: "",
  },
  terms: {
    title: "Terms of Use",
    description: `Terms of use for the ${name} website: brand independence, project agreements, external platforms, cover samples, and no guaranteed results.`,
    keyword: "",
  },
  privacy: {
    title: "Privacy Policy",
    description: `How ${name} collects, uses, shares, and protects information from website visitors, inquiries, and advertising, and how to request deletion.`,
    keyword: "",
  },
};

// Service pages link to each other so a reader, and a crawler, can move
// between them without going back to the menu.
export const relatedServiceLinks = [
  { href: "/book-publishing", label: "Book publishing" },
  { href: "/kdp-publishing", label: "KDP publishing" },
  { href: "/ghostwriting", label: "Ghostwriting" },
  { href: "/editing", label: "Editing and proofreading" },
  { href: "/book-formatting", label: "Book formatting" },
  { href: "/cover-design", label: "Cover design" },
  { href: "/author-brand-content", label: "Author branding" },
  { href: "/book-marketing", label: "Book marketing" },
  { href: "/keyword-research", label: "Keyword research" },
  { href: "/book-ad-campaigns", label: "Book advertising" },
] as const;

// ---------------------------------------------------------------------------
// Structured data
// ---------------------------------------------------------------------------

// Text for a JSON-LD script tag. "<" is escaped so no value can close the tag.
export function jsonLd(data: unknown) {
  return JSON.stringify(data).replace(/</g, "\\u003c");
}

function organizationNode() {
  const { "@context": _context, ...organization } = buildOrganizationStructuredData();
  void _context;
  return organization;
}

const origin = businessFacts.websiteUrl.replace(/\/$/, "");
const organizationId = businessFacts.websiteUrl + "#organization";
const websiteId = `${origin}/#website`;

export function fullTitle(title: string) {
  return title.includes(name) ? title : `${title} | ${name}`;
}

export function buildFaqData(faqs: readonly Faq[], url: string) {
  return {
    "@type": "FAQPage",
    "@id": `${url}#faq`,
    mainEntity: faqs.map((faq) => ({
      "@type": "Question",
      name: faq.question,
      acceptedAnswer: { "@type": "Answer", text: faq.answer },
    })),
  };
}

export function buildHomeGraph() {
  const url = `${origin}/`;
  return {
    "@context": "https://schema.org",
    "@graph": [
      {
        "@type": "WebSite",
        "@id": websiteId,
        name,
        alternateName: "AMZ Publishing",
        url,
        inLanguage: "en-US",
        publisher: { "@id": organizationId },
      },
      {
        "@type": "WebPage",
        "@id": `${url}#webpage`,
        url,
        name: fullTitle(homeSeo.title),
        description: businessFacts.description,
        inLanguage: "en-US",
        dateModified: siteUpdated,
        isPartOf: { "@id": websiteId },
        about: { "@id": organizationId },
      },
      buildFaqData(homeFaqs, url),
    ],
  };
}

export function buildPageGraph(page: { slug: string; canonical: string; eyebrow: string }) {
  const seo = pageSeo[page.slug];
  const url = `${origin}${page.canonical}`;
  const graph: Record<string, unknown>[] = [
    organizationNode(),
    {
      "@type": "WebSite",
      "@id": websiteId,
      name,
      url: `${origin}/`,
      inLanguage: "en-US",
      publisher: { "@id": organizationId },
    },
    {
      "@type": seo?.pageType ?? "WebPage",
      "@id": `${url}#webpage`,
      url,
      name: fullTitle(seo?.title ?? page.eyebrow),
      description: seo?.description,
      inLanguage: "en-US",
      dateModified: siteUpdated,
      isPartOf: { "@id": websiteId },
      about: { "@id": organizationId },
      breadcrumb: { "@id": `${url}#breadcrumb` },
    },
    {
      "@type": "BreadcrumbList",
      "@id": `${url}#breadcrumb`,
      itemListElement: [
        { "@type": "ListItem", position: 1, name: "Home", item: `${origin}/` },
        { "@type": "ListItem", position: 2, name: seo?.keyword || seo?.title || page.eyebrow, item: url },
      ],
    },
  ];
  if (seo?.serviceType) {
    graph.push({
      "@type": "Service",
      "@id": `${url}#service`,
      name: seo.keyword,
      serviceType: seo.serviceType,
      description: seo.description,
      url,
      provider: { "@id": organizationId },
      audience: { "@type": "Audience", audienceType: "Authors" },
    });
  }
  if (seo?.faqs?.length) graph.push(buildFaqData(seo.faqs, url));
  return { "@context": "https://schema.org", "@graph": graph };
}
