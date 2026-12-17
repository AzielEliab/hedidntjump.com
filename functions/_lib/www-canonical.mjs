// Pages _redirects does not support domain-level redirects, so www → apex
// is applied here. Path and query are preserved. The hash never reaches the server.
// OPTIONS / is 204 with Allow: GET, HEAD, OPTIONS. Static hosting answers 405.
// GET and HEAD / prefer text/markdown by returning /index.md, with Vary: Accept.

export const WWW_HOST = "www.hedidntjump.com";
export const APEX_ORIGIN = "https://hedidntjump.com";
const MARKDOWN_TYPE = "text/markdown";

function normalizeHost(value) {
  return String(value || "")
    .trim()
    .toLowerCase()
    .replace(/:\d+$/, "")
    .replace(/\.+$/, "");
}

export function canonicalRedirectUrl(requestUrl, hostHeader) {
  let url;
  try {
    url = new URL(requestUrl);
  } catch {
    return null;
  }
  const headerHost = normalizeHost(hostHeader);
  const urlHost = normalizeHost(url.hostname);
  if (headerHost !== WWW_HOST && urlHost !== WWW_HOST) return null;
  // Never resolve the request path against the apex: "//evil.com" or "/\\evil.com"
  // would be read as a new authority. Start from the fixed apex origin and only
  // set path and query, collapsing any run of leading slashes or backslashes.
  const target = new URL(APEX_ORIGIN);
  target.pathname = "/" + url.pathname.replace(/^[\/\\]+/, "");
  target.search = url.search;
  if (target.origin !== APEX_ORIGIN) return APEX_ORIGIN + "/";
  return target.toString();
}

function acceptRanges(header) {
  return String(header || "")
    .split(",")
    .map((part) => part.trim())
    .filter(Boolean)
    .map((part) => {
      const bits = part.split(";").map((bit) => bit.trim()).filter(Boolean);
      const type = (bits[0] || "").toLowerCase();
      let q = 1;
      for (const bit of bits.slice(1)) {
        const match = /^q=([0-9]*\.?[0-9]+)$/i.exec(bit);
        if (!match) continue;
        const value = Number(match[1]);
        q = Number.isFinite(value) ? Math.min(1, Math.max(0, value)) : 0;
      }
      return { type, q };
    })
    .filter((range) => range.type);
}

function rangeQuality(ranges, wanted) {
  let q = 0;
  const major = wanted.slice(0, wanted.indexOf("/"));
  for (const range of ranges) {
    if (range.type === wanted || range.type === `${major}/*` || range.type === "*/*") {
      if (range.q > q) q = range.q;
    }
  }
  return q;
}

// True when text/markdown outranks text/html. */* alone stays HTML.
export function prefersMarkdown(acceptHeader) {
  const ranges = acceptRanges(acceptHeader);
  if (!ranges.length) return false;
  const explicit = (type) => ranges.filter((range) => range.type === type);
  const markdownExplicit = explicit(MARKDOWN_TYPE);
  const htmlExplicit = explicit("text/html");
  const markdown = markdownExplicit.length
    ? Math.max(...markdownExplicit.map((range) => range.q))
    : rangeQuality(ranges, MARKDOWN_TYPE);
  const html = htmlExplicit.length
    ? Math.max(...htmlExplicit.map((range) => range.q))
    : rangeQuality(ranges, "text/html");
  if (!(markdown > 0)) return false;
  if (markdown > html) return true;
  if (markdown < html) return false;
  if (markdownExplicit.length && !htmlExplicit.length) return true;
  const markdownAt = ranges.findIndex((range) => range.type === MARKDOWN_TYPE);
  const htmlAt = ranges.findIndex((range) => range.type === "text/html");
  if (markdownAt === -1) return false;
  if (htmlAt === -1) return true;
  return markdownAt < htmlAt;
}

function varyAccept(headers) {
  const current = headers.get("Vary");
  if (!current) {
    headers.set("Vary", "Accept");
    return;
  }
  const names = current.split(",").map((part) => part.trim().toLowerCase());
  if (!names.includes("accept")) headers.set("Vary", `${current}, Accept`);
}

function withVaryAccept(response) {
  const headers = new Headers(response.headers);
  varyAccept(headers);
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

function optionsHome() {
  return new Response(null, {
    status: 204,
    headers: { Allow: "GET, HEAD, OPTIONS" },
  });
}

async function markdownHome(context, request) {
  const assets = context.env && context.env.ASSETS;
  if (!assets || typeof assets.fetch !== "function") return null;
  const assetUrl = new URL("/index.md", request.url);
  let upstream;
  try {
    upstream = await assets.fetch(new Request(assetUrl, { method: "GET" }));
  } catch {
    return null;
  }
  if (!upstream || upstream.status !== 200) return null;
  const bytes = await upstream.arrayBuffer();
  const headers = new Headers();
  headers.set("Content-Type", "text/markdown; charset=utf-8");
  headers.set("Vary", "Accept");
  headers.set("Content-Length", String(bytes.byteLength));
  headers.set("Cache-Control", upstream.headers.get("Cache-Control") || "public, max-age=3600");
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Content-Signal", "search=yes, ai-input=yes, ai-train=yes");
  if (request.method === "HEAD") return new Response(null, { status: 200, headers });
  return new Response(bytes, { status: 200, headers });
}

export async function onRequest(context) {
  const request = context.request;
  let url;
  try {
    url = new URL(request.url);
  } catch {
    return context.next();
  }
  const home = url.pathname === "/";
  if (home && request.method === "OPTIONS") return optionsHome();

  const target = canonicalRedirectUrl(request.url, request.headers.get("host"));
  if (target) return Response.redirect(target, 301);

  if (home && (request.method === "GET" || request.method === "HEAD")) {
    if (prefersMarkdown(request.headers.get("accept"))) {
      const markdown = await markdownHome(context, request);
      if (markdown) return markdown;
    }
    return withVaryAccept(await context.next());
  }
  return context.next();
}
