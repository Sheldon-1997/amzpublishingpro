// Tells the IndexNow search engines (Bing and the engines that share its
// index) which pages exist, right after a publish. Google does not use
// IndexNow; it reads the sitemap submitted in Search Console.
//
// Usage: node scripts/indexnow.mjs
import { readFile } from "node:fs/promises";

const host = "amzpublishingpro.com";
const seo = await readFile(new URL("../app/seo-data.ts", import.meta.url), "utf8");
const key = seo.match(/export const indexNowKey = "([a-f0-9]{32})";/)?.[1];
if (!key) throw new Error("No IndexNow key in app/seo-data.ts");

const proof = await fetch(`https://${host}/${key}.txt`);
if (!proof.ok || (await proof.text()).trim() !== key) throw new Error("The key file is not live yet.");

const sitemap = await (await fetch(`https://${host}/sitemap.xml`)).text();
const urlList = [...sitemap.matchAll(/<loc>([^<]+)<\/loc>/g)].map((match) => match[1]);
if (!urlList.length) throw new Error("The live sitemap lists no pages.");

const response = await fetch("https://api.indexnow.org/indexnow", {
  method: "POST",
  headers: { "Content-Type": "application/json; charset=utf-8" },
  body: JSON.stringify({ host, key, keyLocation: `https://${host}/${key}.txt`, urlList }),
});
console.log(`IndexNow answered ${response.status} for ${urlList.length} pages.`);
if (response.status >= 400) process.exitCode = 1;
