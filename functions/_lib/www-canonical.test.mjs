import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import test from "node:test";

import { canonicalRedirectUrl, onRequest, prefersMarkdown } from "./www-canonical.mjs";

test("www root redirects to the apex", () => {
  assert.equal(
    canonicalRedirectUrl("https://www.hedidntjump.com/", "www.hedidntjump.com"),
    "https://hedidntjump.com/",
  );
});

test("path and query survive the redirect", () => {
  assert.equal(
    canonicalRedirectUrl(
      "https://www.hedidntjump.com/doors?x=1&y=hello%20world",
      "www.hedidntjump.com",
    ),
    "https://hedidntjump.com/doors?x=1&y=hello%20world",
  );
});

test("a www Host header redirects even when the URL host differs", () => {
  assert.equal(
    canonicalRedirectUrl(
      "https://hedidntjump.pages.dev/case?volume=1",
      "www.hedidntjump.com:443",
    ),
    "https://hedidntjump.com/case?volume=1",
  );
});

test("apex, preview, and other hosts stay put", () => {
  for (const [url, host] of [
    ["https://hedidntjump.com/doors?x=1", "hedidntjump.com"],
    ["https://hedidntjump.pages.dev/doors", "hedidntjump.pages.dev"],
    ["http://localhost:8000/doors?x=1", "localhost"],
  ]) {
    assert.equal(canonicalRedirectUrl(url, host), null);
  }
});

test("onRequest returns 301 with the canonical Location", async () => {
  const request = new Request("https://www.hedidntjump.com/foia?ref=paper#ignored");
  let nextCalled = false;
  const response = await onRequest({
    request,
    next: async () => {
      nextCalled = true;
      return new Response("page");
    },
  });
  assert.equal(nextCalled, false);
  assert.equal(response.status, 301);
  assert.equal(response.headers.get("location"), "https://hedidntjump.com/foia?ref=paper");
});

test("onRequest passes apex traffic through", async () => {
  const request = new Request("https://hedidntjump.com/doors");
  const response = await onRequest({
    request,
    next: async () => new Response("doors", { status: 200 }),
  });
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "doors");
});

test("protocol-relative and backslash paths stay on the apex", () => {
  for (const path of ["//evil.com", "///evil.com/x", "/\\evil.com", "/\\/evil.com", "//%2F%2Fevil.com", "/%5C%5Cevil.com"]) {
    const out = canonicalRedirectUrl("https://www.hedidntjump.com" + path, "www.hedidntjump.com");
    assert.ok(out, path);
    const u = new URL(out);
    assert.equal(u.origin, "https://hedidntjump.com", path);
    assert.ok(!u.pathname.startsWith("//"), path);
  }
});

test("percent-encoded slashes never throw", async () => {
  const request = new Request("https://www.hedidntjump.com//%2F%2F");
  const response = await onRequest({ request, next: async () => new Response("x") });
  assert.equal(response.status, 301);
  assert.equal(new URL(response.headers.get("location")).origin, "https://hedidntjump.com");
});

test("trailing-dot www host redirects", () => {
  assert.equal(
    canonicalRedirectUrl("https://www.hedidntjump.com./case", "www.hedidntjump.com."),
    "https://hedidntjump.com/case",
  );
});

test("extra slash, at-sign, query, backslash, and dot-segment payloads stay on the apex", () => {
  const cases = [
    ["///evil.com", "https://hedidntjump.com/evil.com"],
    ["////evil.com", "https://hedidntjump.com/evil.com"],
    ["//@evil.com", "https://hedidntjump.com/@evil.com"],
    ["//evil.com?x=1", "https://hedidntjump.com/evil.com?x=1"],
    ["/foo/../..///evil.com", "https://hedidntjump.com/evil.com"],
    [String.raw`/\\evil.com`, "https://hedidntjump.com/evil.com"],
    [String.raw`/\/\/evil.com`, "https://hedidntjump.com/evil.com"],
  ];
  for (const [path, expected] of cases) {
    const out = canonicalRedirectUrl("https://www.hedidntjump.com" + path, "www.hedidntjump.com");
    assert.equal(out, expected, path);
    const location = new URL(out);
    assert.equal(location.origin, "https://hedidntjump.com", path);
    assert.equal(location.hostname, "hedidntjump.com", path);
    assert.ok(!location.pathname.startsWith("//"), path);
  }
});

test("markdown preference follows Accept quality", () => {
  assert.equal(prefersMarkdown("text/markdown"), true);
  assert.equal(prefersMarkdown("text/markdown, text/html;q=0.9"), true);
  assert.equal(prefersMarkdown("text/html, text/markdown;q=0.1"), false);
  assert.equal(prefersMarkdown("text/markdown, text/html"), true);
  assert.equal(prefersMarkdown("text/html, text/markdown"), false);
  assert.equal(prefersMarkdown("text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8"), false);
  assert.equal(prefersMarkdown("*/*"), false);
  assert.equal(prefersMarkdown("text/markdown;q=0"), false);
  assert.equal(prefersMarkdown(""), false);
});

test("OPTIONS / is 204 with Allow, including on www", async () => {
  for (const url of ["https://hedidntjump.com/", "https://www.hedidntjump.com/"]) {
    let nextCalled = false;
    const response = await onRequest({
      request: new Request(url, { method: "OPTIONS" }),
      next: async () => {
        nextCalled = true;
        return new Response(null, { status: 405 });
      },
    });
    assert.equal(nextCalled, false, url);
    assert.equal(response.status, 204, url);
    assert.equal(response.headers.get("allow"), "GET, HEAD, OPTIONS", url);
    assert.equal(await response.text(), "");
  }
});

test("OPTIONS on other paths stays with the static handler", async () => {
  const response = await onRequest({
    request: new Request("https://hedidntjump.com/case", { method: "OPTIONS" }),
    next: async () => new Response(null, { status: 405 }),
  });
  assert.equal(response.status, 405);
});

test("GET / with text/markdown returns index.md and Vary: Accept", async () => {
  const bytes = await readFile(new URL("../../docs/index.md", import.meta.url));
  const llms = await readFile(new URL("../../docs/llms.txt", import.meta.url));
  assert.deepEqual(bytes, llms);
  let nextCalled = false;
  const response = await onRequest({
    request: new Request("https://hedidntjump.com/?ref=machine", {
      headers: { Accept: "text/markdown" },
    }),
    env: {
      ASSETS: {
        fetch: async (request) => {
          assert.equal(new URL(request.url).pathname, "/index.md");
          return new Response(bytes, { status: 200, headers: { "Content-Type": "text/plain" } });
        },
      },
    },
    next: async () => {
      nextCalled = true;
      return new Response("html", { status: 200, headers: { "Content-Type": "text/html" } });
    },
  });
  assert.equal(nextCalled, false);
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("content-type"), "text/markdown; charset=utf-8");
  assert.equal(response.headers.get("vary"), "Accept");
  assert.equal(response.headers.get("content-signal"), "search=yes, ai-input=yes, ai-train=yes");
  assert.equal(response.headers.get("content-length"), String(bytes.byteLength));
  assert.deepEqual(Buffer.from(await response.arrayBuffer()), bytes);
});

test("HEAD / with text/markdown keeps the headers and omits the body", async () => {
  const bytes = await readFile(new URL("../../docs/index.md", import.meta.url));
  const response = await onRequest({
    request: new Request("https://hedidntjump.com/", {
      method: "HEAD",
      headers: { Accept: "text/markdown" },
    }),
    env: {
      ASSETS: {
        fetch: async () => new Response(bytes, { status: 200 }),
      },
    },
    next: async () => {
      throw new Error("HTML handler should not run");
    },
  });
  assert.equal(response.status, 200);
  assert.equal(response.headers.get("content-type"), "text/markdown; charset=utf-8");
  assert.equal(response.headers.get("vary"), "Accept");
  assert.equal(await response.text(), "");
});

test("a browser Accept on / stays HTML and advertises Vary: Accept", async () => {
  let assetsCalled = false;
  const response = await onRequest({
    request: new Request("https://hedidntjump.com/", {
      headers: { Accept: "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" },
    }),
    env: {
      ASSETS: {
        fetch: async () => {
          assetsCalled = true;
          return new Response("markdown", { status: 200 });
        },
      },
    },
    next: async () =>
      new Response("<html>home</html>", {
        status: 200,
        headers: { "Content-Type": "text/html; charset=utf-8", Vary: "Accept-Encoding" },
      }),
  });
  assert.equal(assetsCalled, false);
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "<html>home</html>");
  assert.equal(response.headers.get("content-type"), "text/html; charset=utf-8");
  assert.equal(response.headers.get("vary"), "Accept-Encoding, Accept");
});

test("www GET / still redirects when the client asks for markdown", async () => {
  let nextCalled = false;
  const response = await onRequest({
    request: new Request("https://www.hedidntjump.com/", {
      headers: { Accept: "text/markdown" },
    }),
    next: async () => {
      nextCalled = true;
      return new Response("html");
    },
  });
  assert.equal(nextCalled, false);
  assert.equal(response.status, 301);
  assert.equal(response.headers.get("location"), "https://hedidntjump.com/");
});

test("markdown negotiation falls through to HTML when the asset is missing", async () => {
  const response = await onRequest({
    request: new Request("https://hedidntjump.com/", {
      headers: { Accept: "text/markdown" },
    }),
    env: { ASSETS: { fetch: async () => new Response("missing", { status: 404 }) } },
    next: async () => new Response("html-home", { status: 200 }),
  });
  assert.equal(response.status, 200);
  assert.equal(await response.text(), "html-home");
  assert.equal(response.headers.get("vary"), "Accept");
});

test("tdmrep.json is the no-reservation record", async () => {
  const text = await readFile(new URL("../../docs/.well-known/tdmrep.json", import.meta.url), "utf8");
  assert.deepEqual(JSON.parse(text), [{ location: "/", "tdm-reservation": 0 }]);
  const feed = JSON.parse(await readFile(new URL("../../docs/feed.json", import.meta.url), "utf8"));
  assert.equal(feed.version, "https://jsonfeed.org/version/1.1");
  assert.equal(feed.feed_url, "https://hedidntjump.com/feed.json");
});
