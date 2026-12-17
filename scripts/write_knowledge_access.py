#!/usr/bin/env python3
"""Additive knowledge-access files for the Marion Zioncheck archive.

Writes citation meta tags, JSON Feed, BibTeX, CSL-JSON, TDM Reservation,
and a Markdown copy of /llms.txt. Published sentences are not rewritten.
No DOI, CID, signature, or immutability claim is added. Public identity
stays Aziel Eliab. Person @id stays https://www.azieleliab.com/#aziel.
"""
from __future__ import annotations

import html
import json
import re
import urllib.parse
from pathlib import Path

from write_rss import (
    APEX,
    AUTHOR,
    HEAD_LINKS,
    PERSON,
    build_items,
    channel_description,
    date_published,
)

ROOT = Path(__file__).resolve().parents[1]
TREES = [ROOT / "docs", ROOT / "dist"]
RIGHTS = f"{APEX}/copyrights"
DISCOVERY_DAY = "2026-12-17"
TDM_BODY = '[{"location":"/","tdm-reservation":0}]\n'
FEED_VERSION = "https://jsonfeed.org/version/1.1"
HOSTS = {"hedidntjump.com", "www.hedidntjump.com"}
AZDOC_RE = re.compile(r"^AZDOC-[0-9A-F]{12}$")
HOW_TO_CITE_RE = re.compile(
    r"^Eliab, Aziel\. \((20\d{2})\)\. (.+) \[Historical archive\]\. "
    r"(https://www\.hedidntjump\.com/)$"
)
TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
CANONICAL_RE = re.compile(r'<link rel="canonical" href="([^"]+)">')
OUR_PREFIXES = (
    '<link rel="alternate" type="application/feed+json" ',
    '<link rel="alternate" type="text/markdown" title="He Didn\'t Jump (Markdown)" ',
    '<meta name="citation_title" ',
    '<meta name="citation_author" ',
    '<meta name="citation_public_url" ',
    '<meta name="citation_date" ',
    '<meta name="citation_pdf_url" ',
    '<meta name="DC.title" ',
    '<meta name="DC.creator" ',
    '<meta name="DC.identifier" ',
    '<meta name="DC.rights" ',
)
QUERY_URLS = (
    f"{APEX}/feed.json",
    f"{APEX}/cite.bib",
    f"{APEX}/cite.csl.json",
    f"{APEX}/index.md",
    f"{APEX}/.well-known/tdmrep.json",
)
ROBOT_AGENTS = (
    "archive.org_bot",
    "ia_archiver",
    "SemanticScholarBot",
    "OpenAlex",
    "FeedFetcher-Google",
    "Twitterbot",
    "Slackbot",
    "Discordbot",
    "AhrefsBot",
    "UptimeRobot",
)
SITEMAP_LOCS = (
    (f"{APEX}/feed.json", "0.5"),
    (f"{APEX}/cite.bib", "0.4"),
    (f"{APEX}/cite.csl.json", "0.4"),
    (f"{APEX}/index.md", "0.4"),
    (f"{APEX}/.well-known/tdmrep.json", "0.4"),
)
ATOM_LLMS = (
    "- [https://hedidntjump.com/atom.xml](https://hedidntjump.com/atom.xml) "
    "\u2014 Atom of the same items\n"
)
ATOM_AI = "- https://hedidntjump.com/atom.xml \u2014 Atom of the same items\n"
ATOM_CITE = '    "https://hedidntjump.com/atom.xml",\n'
ATOM_ALLOW = "Allow: /atom.xml\n"
HEADER_LINK_ANCHOR = ', </atom.xml>; rel="alternate"; type="application/atom+xml"'
LLMS_EXTRA = (
    "- [https://hedidntjump.com/feed.json](https://hedidntjump.com/feed.json) "
    "\u2014 JSON Feed 1.1 of the same published papers and Volumes I-V\n"
    "- [https://hedidntjump.com/cite.bib](https://hedidntjump.com/cite.bib) "
    "\u2014 BibTeX citation export from cite.json\n"
    "- [https://hedidntjump.com/cite.csl.json](https://hedidntjump.com/cite.csl.json) "
    "\u2014 CSL-JSON citation export from cite.json\n"
    "- [https://hedidntjump.com/index.md](https://hedidntjump.com/index.md) "
    "\u2014 Markdown representation of this file\n"
    "- [https://hedidntjump.com/.well-known/tdmrep.json]"
    "(https://hedidntjump.com/.well-known/tdmrep.json) "
    "\u2014 TDM Reservation Protocol record; tdm-reservation 0 for /\n"
)
AI_EXTRA = (
    "- https://hedidntjump.com/feed.json \u2014 JSON Feed 1.1 of the same published papers and Volumes I-V\n"
    "- https://hedidntjump.com/cite.bib \u2014 BibTeX citation export from cite.json\n"
    "- https://hedidntjump.com/cite.csl.json \u2014 CSL-JSON citation export from cite.json\n"
    "- https://hedidntjump.com/index.md \u2014 Markdown representation of /llms.txt\n"
    "- https://hedidntjump.com/.well-known/tdmrep.json \u2014 TDM Reservation Protocol record; tdm-reservation 0 for /\n"
)
ROBOT_ALLOWS = (
    "Allow: /feed.json\n"
    "Allow: /cite.bib\n"
    "Allow: /cite.csl.json\n"
    "Allow: /index.md\n"
    "Allow: /.well-known/tdmrep.json\n"
)
HEADER_TYPES = """
/feed.json
  Content-Type: application/feed+json; charset=utf-8
  Cache-Control: public, max-age=3600

/cite.bib
  Content-Type: application/x-bibtex; charset=utf-8
  Cache-Control: public, max-age=3600

/cite.csl.json
  Content-Type: application/vnd.citationstyles.csl+json; charset=utf-8
  Cache-Control: public, max-age=3600

/index.md
  Content-Type: text/markdown; charset=utf-8
  Cache-Control: public, max-age=3600

/.well-known/tdmrep.json
  Content-Type: application/tdmrep+json
  Cache-Control: public, max-age=3600
"""
HEADER_LINK_ADD = (
    ', </feed.json>; rel="alternate"; type="application/feed+json"'
    ', </index.md>; rel="alternate"; type="text/markdown"'
)
OPENAPI_EXTRA = """    "/feed.json": {
      "get": {
        "summary": "JSON Feed 1.1 of the same published papers and Volumes I-V as /rss.xml and /atom.xml",
        "responses": {
          "200": {
            "description": "application/feed+json"
          }
        }
      }
    },
    "/cite.bib": {
      "get": {
        "summary": "BibTeX citation export generated from cite.json",
        "responses": {
          "200": {
            "description": "application/x-bibtex"
          }
        }
      }
    },
    "/cite.csl.json": {
      "get": {
        "summary": "CSL-JSON citation export generated from cite.json",
        "responses": {
          "200": {
            "description": "application/vnd.citationstyles.csl+json"
          }
        }
      }
    },
    "/index.md": {
      "get": {
        "summary": "Markdown representation generated from /llms.txt",
        "responses": {
          "200": {
            "description": "text/markdown"
          }
        }
      }
    },
    "/.well-known/tdmrep.json": {
      "get": {
        "summary": "TDM Reservation Protocol record. tdm-reservation 0 for /",
        "responses": {
          "200": {
            "description": "application/tdmrep+json"
          }
        }
      }
    }
"""
FEED_LINK = (
    '<link rel="alternate" type="application/feed+json" '
    'title="He Didn\'t Jump (JSON Feed)" href="https://hedidntjump.com/feed.json">\n'
)
MARKDOWN_LINK = (
    '<link rel="alternate" type="text/markdown" '
    'title="He Didn\'t Jump (Markdown)" href="https://hedidntjump.com/index.md">\n'
)


def insert_after(text: str, anchor: str, addition: str, label: str) -> str:
    if addition in text:
        return text
    count = text.count(anchor)
    if count != 1:
        raise SystemExit(f"{label}: anchor count {count}")
    return text.replace(anchor, anchor + addition, 1)


def plain(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(fragment)).strip()


def attr(value: str) -> str:
    return html.escape(value, quote=False).replace('"', "&quot;")


def meta(name: str, content: str) -> str:
    return f'<meta name="{name}" content="{attr(content)}">\n'


def bib_escape(value: str) -> str:
    return (
        value.replace("\\", "\\textbackslash{}")
        .replace("&", "\\&")
        .replace("%", "\\%")
        .replace("$", "\\$")
        .replace("#", "\\#")
        .replace("_", "\\_")
        .replace("{", "\\{")
        .replace("}", "\\}")
    )


def bib_field(name: str, value: str) -> str:
    return f"  {name} = {{{bib_escape(value)}}},\n"


def parse_how_to_cite(cite: dict) -> tuple[str, str, str]:
    how = cite.get("how_to_cite")
    if not isinstance(how, str):
        raise SystemExit("cite.json how_to_cite missing")
    match = HOW_TO_CITE_RE.fullmatch(how)
    if not match:
        raise SystemExit(f"how_to_cite is not the published pattern: {how!r}")
    year, title, url = match.group(1), match.group(2), match.group(3)
    if cite.get("title") != title:
        raise SystemExit("how_to_cite title differs from cite.json title")
    if cite.get("site") != url:
        raise SystemExit("how_to_cite URL differs from cite.json site")
    if cite.get("author") != AUTHOR or cite.get("identity") != AUTHOR:
        raise SystemExit("cite.json author is not Aziel Eliab")
    if cite.get("author_id") != PERSON or cite.get("person_id") != PERSON:
        raise SystemExit("cite.json person @id moved")
    if cite.get("doi") is not None:
        raise SystemExit("cite.json doi must stay null")
    return year, title, url


def volume_rows(cite: dict) -> list[dict]:
    rows = cite.get("research_volumes")
    if not isinstance(rows, list) or [row.get("n") for row in rows] != [1, 2, 3, 4, 5]:
        raise SystemExit("research_volumes is not Volumes I-V")
    cleaned = []
    for row in rows:
        pdf = row.get("pdf")
        canonical = row.get("canonical")
        title = row.get("title")
        purpose = row.get("purpose")
        roman = row.get("roman")
        azdoc = row.get("azdoc")
        if not all(isinstance(value, str) and value for value in (pdf, canonical, title, purpose, roman)):
            raise SystemExit(f"volume {row.get('n')} is missing published fields")
        if not pdf.startswith(f"{APEX}/volumes/volume-{row['n']}.pdf"):
            raise SystemExit(f"unexpected pdf url {pdf}")
        if azdoc is not None and (not isinstance(azdoc, str) or not AZDOC_RE.fullmatch(azdoc)):
            raise SystemExit(f"unexpected azdoc {azdoc!r}")
        cleaned.append(
            {
                "n": row["n"],
                "roman": roman,
                "title": title,
                "purpose": purpose,
                "canonical": canonical,
                "pdf": pdf,
                "azdoc": azdoc,
            }
        )
    return cleaned


def cite_note(how: str) -> str:
    return f"{how} Author @id {PERSON}. Rights: {RIGHTS}."


def volume_note(row: dict) -> str:
    parts = [row["purpose"].strip(), row["canonical"]]
    if row["azdoc"]:
        parts.append(f"AZDOC: {row['azdoc']}")
    parts.append(f"PDF: {row['pdf']}")
    parts.append(f"Author @id {PERSON}. Rights: {RIGHTS}.")
    return " ".join(parts)


def render_bib(year: str, title: str, url: str, how: str, volumes: list[dict]) -> str:
    lines = [
        f"% Generated from {APEX}/cite.json\n",
        f"% Public identity: {AUTHOR}\n",
        f"% Person @id: {PERSON}\n",
        f"% Rights: {RIGHTS}\n",
        "\n",
        f"@misc{{eliab{year}hedidntjump,\n",
        bib_field("author", "Eliab, Aziel"),
        bib_field("title", title),
        bib_field("year", year),
        bib_field("url", url),
        bib_field("language", "en"),
        bib_field("note", cite_note(how)),
        "}\n",
    ]
    for row in volumes:
        lines.extend(
            [
                "\n",
                f"@misc{{eliab{year}volume{row['n']},\n",
                bib_field("author", "Eliab, Aziel"),
                bib_field("title", row["title"]),
                bib_field("year", year),
                bib_field("volume", row["roman"]),
                bib_field("series", title),
                bib_field("url", row["canonical"]),
                bib_field("language", "en"),
                bib_field("note", volume_note(row)),
                "}\n",
            ]
        )
    return "".join(lines)


def csl_author() -> list[dict]:
    return [{"family": "Eliab", "given": "Aziel"}]


def render_csl(year: str, title: str, url: str, how: str, volumes: list[dict]) -> str:
    issued = {"date-parts": [[int(year)]]}
    entries = [
        {
            "id": f"eliab{year}hedidntjump",
            "type": "report",
            "title": title,
            "author": csl_author(),
            "issued": issued,
            "URL": url,
            "publisher": AUTHOR,
            "language": "en",
            "note": cite_note(how),
        }
    ]
    for row in volumes:
        entries.append(
            {
                "id": f"eliab{year}volume{row['n']}",
                "type": "report",
                "title": row["title"],
                "collection-title": title,
                "volume": row["roman"],
                "author": csl_author(),
                "issued": issued,
                "URL": row["canonical"],
                "publisher": AUTHOR,
                "language": "en",
                "note": volume_note(row),
            }
        )
    return json.dumps(entries, ensure_ascii=False, indent=2) + "\n"


def render_feed(items, description: str) -> str:
    payload = {
        "version": FEED_VERSION,
        "title": "He Didn't Jump",
        "home_page_url": f"{APEX}/",
        "feed_url": f"{APEX}/feed.json",
        "description": description,
        "language": "en-us",
        "authors": [{"name": AUTHOR, "url": PERSON}],
        "icon": f"{APEX}/assets/logo.jpg",
        "favicon": f"{APEX}/favicon.svg",
        "items": [],
    }
    for item in items:
        row = {
            "id": item.link,
            "url": item.link,
            "title": item.title,
            "content_text": item.description,
            "date_modified": item.updated,
            "authors": [{"name": AUTHOR, "url": PERSON}],
        }
        if item.updated_source == "datePublished":
            row["date_published"] = item.updated
        if item.enclosure:
            row["attachments"] = [
                {
                    "url": item.enclosure.href,
                    "mime_type": item.enclosure.mime,
                    "size_in_bytes": item.enclosure.length,
                }
            ]
        payload["items"].append(row)
    return json.dumps(payload, ensure_ascii=False, indent=2) + "\n"


def patch_llms(text: str) -> str:
    return insert_after(text, ATOM_LLMS, LLMS_EXTRA, "llms.txt")


def patch_ai(text: str) -> str:
    return insert_after(text, ATOM_AI, AI_EXTRA, "ai.txt")


def patch_cite(text: str) -> str:
    addition = "".join(f'    "{url}",\n' for url in QUERY_URLS)
    text = insert_after(text, ATOM_CITE, addition, "cite.json")
    parsed = json.loads(text)
    for url in QUERY_URLS:
        if url not in parsed["query_urls"]:
            raise SystemExit(f"cite.json query_urls missing {url}")
    parse_how_to_cite(parsed)
    return text if text.endswith("\n") else text + "\n"


def patch_openapi(text: str) -> str:
    if '"/feed.json"' in text and '"/.well-known/tdmrep.json"' in text:
        parsed = json.loads(text)
        for path in ("/feed.json", "/cite.bib", "/cite.csl.json", "/index.md", "/.well-known/tdmrep.json"):
            if path not in parsed["paths"]:
                raise SystemExit(f"openapi missing {path}")
        return text if text.endswith("\n") else text + "\n"
    marker = '"summary": "Atom feed of the same published papers and Volumes I'
    idx = text.find(marker)
    if idx < 0 or text.find(marker, idx + 1) != -1:
        raise SystemExit("openapi.json: atom summary count")
    close = text.find("\n    }", idx)
    if close < 0:
        raise SystemExit("openapi.json: atom path close")
    end = close + len("\n    }")
    text = text[:end] + ",\n" + OPENAPI_EXTRA + text[end:]
    parsed = json.loads(text)
    for path in ("/feed.json", "/cite.bib", "/cite.csl.json", "/index.md", "/.well-known/tdmrep.json"):
        if path not in parsed["paths"]:
            raise SystemExit(f"openapi missing {path}")
    return text if text.endswith("\n") else text + "\n"


def patch_robots(text: str) -> str:
    text = insert_after(text, ATOM_ALLOW, ROBOT_ALLOWS, "robots allows")
    missing = []
    for agent in ROBOT_AGENTS:
        if f"User-agent: {agent}\n" not in text:
            missing.append(f"User-agent: {agent}\nAllow: /\n\n")
    if missing:
        marker = "\nSitemap:"
        count = text.count(marker)
        if count < 1:
            raise SystemExit("robots.txt: no Sitemap line")
        text = text.replace(marker, "\n" + "".join(missing) + "Sitemap:", 1)
    disallows = [line for line in text.splitlines() if line.startswith("Disallow:")]
    if disallows != ["Disallow: /api/", "Disallow: /functions/"]:
        raise SystemExit(f"robots.txt Disallow changed: {disallows}")
    return text if text.endswith("\n") else text + "\n"


def patch_headers(text: str) -> str:
    text = insert_after(text, HEADER_LINK_ANCHOR, HEADER_LINK_ADD, "_headers link")
    if "\n/feed.json\n" not in text:
        if not text.endswith("\n"):
            text += "\n"
        text += HEADER_TYPES.lstrip("\n")
        if not text.endswith("\n"):
            text += "\n"
    return text


def sitemap_entry(loc: str, priority: str) -> str:
    return (
        "  <url>\n"
        f"    <loc>{loc}</loc>\n"
        f"    <lastmod>{DISCOVERY_DAY}</lastmod>\n"
        "    <changefreq>weekly</changefreq>\n"
        f"    <priority>{priority}</priority>\n"
        "  </url>\n"
    )


def patch_sitemap(text: str) -> str:
    if text.count("</urlset>") != 1:
        raise SystemExit("sitemap.xml: expected one urlset")
    if not text.endswith("\n"):
        text += "\n"
    for loc, priority in SITEMAP_LOCS:
        needle = f"<loc>{loc}</loc>"
        if needle in text:
            continue
        text = text.replace("</urlset>\n", sitemap_entry(loc, priority) + "</urlset>\n", 1)
    return text


def canonical_of(page: str, name: str) -> str | None:
    found = CANONICAL_RE.findall(page)
    if not found:
        if name != "404.html":
            raise SystemExit(f"{name}: no canonical")
        return None
    if len(found) != 1:
        raise SystemExit(f"{name}: {len(found)} canonicals")
    url = found[0]
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.netloc not in HOSTS:
        raise SystemExit(f"{name}: canonical host {parsed.netloc}")
    return url


def path_of(url: str) -> str:
    path = urllib.parse.urlparse(url).path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return path


def citation_date(page: str, year: str) -> str:
    published = date_published(page)
    if published:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", published):
            raise SystemExit(f"bad datePublished {published}")
        return published.replace("-", "/")
    return year


def pdfs_for(path: str, page: str) -> list[str]:
    if path in {"/volumes", "/archives"}:
        urls = []
        for number in range(1, 6):
            href = f"/volumes/volume-{number}.pdf"
            if href not in page and f"{APEX}{href}" not in page:
                raise SystemExit(f"{path} missing {href}")
            urls.append(f"{APEX}{href}")
        return urls
    if path == "/foia":
        href = "/assets/foia-binary-acknowledgement.pdf"
        if href not in page and f"{APEX}{href}" not in page:
            raise SystemExit("foia page missing citation pdf")
        return [f"{APEX}{href}"]
    return []


def strip_block(text: str) -> str:
    kept = []
    for line in text.splitlines(keepends=True):
        if line.startswith(OUR_PREFIXES):
            continue
        kept.append(line)
    return "".join(kept)


def render_block(page: str, name: str, year: str) -> str:
    lines = [FEED_LINK]
    canonical = canonical_of(page, name)
    if canonical is None:
        return "".join(lines)
    path = path_of(canonical)
    if path == "/":
        lines.append(MARKDOWN_LINK)
    title_match = TITLE_RE.search(page)
    if not title_match:
        raise SystemExit(f"{name}: no title")
    title = plain(title_match.group(1))
    if not title:
        raise SystemExit(f"{name}: empty title")
    lines.extend(
        [
            meta("citation_title", title),
            meta("citation_author", AUTHOR),
            meta("citation_public_url", canonical),
            meta("citation_date", citation_date(page, year)),
        ]
    )
    for pdf in pdfs_for(path, page):
        lines.append(meta("citation_pdf_url", pdf))
    lines.extend(
        [
            meta("DC.title", title),
            meta("DC.creator", AUTHOR),
            meta("DC.identifier", canonical),
            meta("DC.rights", RIGHTS),
        ]
    )
    return "".join(lines)


def patch_html(text: str, name: str, year: str) -> str:
    if text.count(HEAD_LINKS) != 1:
        raise SystemExit(f"{name}: RSS/Atom head links count {text.count(HEAD_LINKS)}")
    text = strip_block(text)
    if text.count(HEAD_LINKS) != 1:
        raise SystemExit(f"{name}: head links lost")
    block = render_block(text, name, year)
    return text.replace(HEAD_LINKS, HEAD_LINKS + block, 1)


def patch_tree_text(tree: Path) -> None:
    patches = {
        "llms.txt": patch_llms,
        "ai.txt": patch_ai,
        "cite.json": patch_cite,
        "openapi.json": patch_openapi,
        "robots.txt": patch_robots,
        "_headers": patch_headers,
        "sitemap.xml": patch_sitemap,
    }
    for name, patch in patches.items():
        path = tree / name
        path.write_text(patch(path.read_text(encoding="utf-8")), encoding="utf-8")


def write_trees() -> None:
    docs_items = build_items(ROOT / "docs")
    dist_items = build_items(ROOT / "dist")
    if docs_items != dist_items:
        raise SystemExit("docs and dist feed items differ")
    description = channel_description(ROOT / "docs")
    if description != channel_description(ROOT / "dist"):
        raise SystemExit("docs and dist descriptions differ")
    for tree in TREES:
        patch_tree_text(tree)
    docs_cite = json.loads((ROOT / "docs" / "cite.json").read_text(encoding="utf-8"))
    dist_cite = json.loads((ROOT / "dist" / "cite.json").read_text(encoding="utf-8"))
    docs_core = (parse_how_to_cite(docs_cite), volume_rows(docs_cite))
    dist_core = (parse_how_to_cite(dist_cite), volume_rows(dist_cite))
    if docs_core != dist_core:
        raise SystemExit("docs and dist citation cores differ")
    (year, title, url), volumes = docs_core
    how = docs_cite["how_to_cite"]
    bib = render_bib(year, title, url, how, volumes)
    csl = render_csl(year, title, url, how, volumes)
    feed = render_feed(docs_items, description)
    json.loads(csl)
    json.loads(feed)
    json.loads(TDM_BODY)
    for tree in TREES:
        (tree / "cite.bib").write_text(bib, encoding="utf-8")
        (tree / "cite.csl.json").write_text(csl, encoding="utf-8")
        (tree / "feed.json").write_text(feed, encoding="utf-8")
        well = tree / ".well-known"
        well.mkdir(exist_ok=True)
        (well / "tdmrep.json").write_text(TDM_BODY, encoding="utf-8")
        for page in sorted(tree.glob("*.html")):
            text = page.read_text(encoding="utf-8")
            page.write_text(patch_html(text, page.name, year), encoding="utf-8")
        llms = (tree / "llms.txt").read_bytes()
        (tree / "index.md").write_bytes(llms)
    print("knowledge access OK", year, "items", len(docs_items))


def main() -> None:
    write_trees()


if __name__ == "__main__":
    main()
