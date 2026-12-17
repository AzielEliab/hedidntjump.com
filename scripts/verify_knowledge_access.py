#!/usr/bin/env python3
"""Assert Wave 1 knowledge-access files stay additive and honest."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

_SCRIPTS = Path(__file__).resolve().parent
if str(_SCRIPTS) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS))

from write_knowledge_access import (  # noqa: E402
    AUTHOR,
    DISCOVERY_DAY,
    FEED_LINK,
    FEED_VERSION,
    MARKDOWN_LINK,
    PERSON,
    QUERY_URLS,
    RIGHTS,
    ROBOT_AGENTS,
    SITEMAP_LOCS,
    TDM_BODY,
    TREES,
    citation_date,
    main as write_main,
    parse_how_to_cite,
    patch_html,
    render_block,
    volume_rows,
)
from write_rss import build_items, channel_description  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
BANNED = (
    "Indiana",
    "Indianapolis",
    "immutable",
    "dual-lattice",
    "decryption_complete",
    "15:20",
)
PUBLISHED_DATES = {
    "foia.html": "2026/07/28",
    "rubye.html": "2026/07/01",
    "aziel.html": "2026/09/12",
    "official-narrative.html": "2026/09/12",
}
NEW_PATHS = (
    "/feed.json",
    "/cite.bib",
    "/cite.csl.json",
    "/index.md",
    "/.well-known/tdmrep.json",
)


def head_body(text: str) -> tuple[str, str]:
    head, sep, body = text.partition("</head>")
    if not sep:
        raise SystemExit("missing </head>")
    return head, body


def our_lines(text: str) -> str:
    return "".join(
        line
        for line in text.splitlines(keepends=True)
        if line.startswith("<link rel=\"alternate\" type=\"application/feed+json\" ")
        or line.startswith("<link rel=\"alternate\" type=\"text/markdown\" ")
        or line.startswith("<meta name=\"citation_")
        or line.startswith("<meta name=\"DC.")
    )


def main() -> None:
    write_main()
    docs = ROOT / "docs"
    dist = ROOT / "dist"
    cite = json.loads((docs / "cite.json").read_text(encoding="utf-8"))
    year, title, url = parse_how_to_cite(cite)
    volumes = volume_rows(cite)
    assert title == "He Didn't Jump"
    assert url == "https://www.hedidntjump.com/"
    assert cite["doi"] is None
    assert cite["author_id"] == PERSON
    assert cite["person_id"] == PERSON
    for query in QUERY_URLS:
        assert query in cite["query_urls"]
    items = build_items(docs)
    assert items == build_items(dist)
    description = channel_description(docs)
    feed = json.loads((docs / "feed.json").read_text(encoding="utf-8"))
    assert feed["version"] == FEED_VERSION
    assert feed["title"] == "He Didn't Jump"
    assert feed["home_page_url"] == "https://hedidntjump.com/"
    assert feed["feed_url"] == "https://hedidntjump.com/feed.json"
    assert feed["description"] == description
    assert feed["authors"] == [{"name": AUTHOR, "url": PERSON}]
    assert "www.hedidntjump.com" not in json.dumps(feed)
    assert len(feed["items"]) == len(items)
    for row, item in zip(feed["items"], items):
        assert row["id"] == row["url"] == item.link
        assert row["title"] == item.title
        assert row["content_text"] == item.description
        assert row["date_modified"] == item.updated
        assert row["authors"] == [{"name": AUTHOR, "url": PERSON}]
        if item.updated_source == "datePublished":
            assert row["date_published"] == item.updated
        else:
            assert "date_published" not in row
        if item.enclosure is None:
            assert "attachments" not in row
        else:
            attachment = row["attachments"][0]
            assert attachment["url"] == item.enclosure.href
            assert attachment["mime_type"] == item.enclosure.mime
            assert attachment["size_in_bytes"] == item.enclosure.length
    csl = json.loads((docs / "cite.csl.json").read_text(encoding="utf-8"))
    assert [entry["id"] for entry in csl] == [f"eliab{year}hedidntjump"] + [
        f"eliab{year}volume{row['n']}" for row in volumes
    ]
    assert csl[0]["title"] == title
    assert csl[0]["URL"] == url
    assert csl[0]["author"] == [{"family": "Eliab", "given": "Aziel"}]
    assert csl[0]["issued"] == {"date-parts": [[int(year)]]}
    assert csl[0]["note"].startswith(cite["how_to_cite"])
    assert PERSON in csl[0]["note"]
    assert RIGHTS in csl[0]["note"]
    for entry, row in zip(csl[1:], volumes):
        assert entry["title"] == row["title"]
        assert entry["URL"] == row["canonical"]
        assert entry["volume"] == row["roman"]
        assert row["pdf"] in entry["note"]
        assert "doi" not in entry
        if row["azdoc"]:
            assert row["azdoc"] in entry["note"]
        else:
            assert "AZDOC" not in entry["note"]
    bib = (docs / "cite.bib").read_text(encoding="utf-8")
    assert f"@misc{{eliab{year}hedidntjump," in bib
    assert "author = {Eliab, Aziel}," in bib
    assert "doi" not in bib.lower()
    assert PERSON in bib
    assert RIGHTS in bib
    for row in volumes:
        assert f"@misc{{eliab{year}volume{row['n']}," in bib
        assert row["pdf"] in bib
    tdm = (docs / ".well-known" / "tdmrep.json").read_text(encoding="utf-8")
    assert tdm == TDM_BODY
    assert json.loads(tdm) == [{"location": "/", "tdm-reservation": 0}]
    assert (docs / "index.md").read_bytes() == (docs / "llms.txt").read_bytes()
    assert (docs / "llms.txt").read_text(encoding="utf-8").startswith(
        "# He Didn't Jump — Marion A. Zioncheck archive"
    )
    for rel in (
        "feed.json",
        "cite.bib",
        "cite.csl.json",
        "index.md",
        ".well-known/tdmrep.json",
        "robots.txt",
        "_headers",
        "sitemap.xml",
        "llms.txt",
        "ai.txt",
        "cite.json",
        "openapi.json",
    ):
        assert (docs / rel).read_bytes() == (dist / rel).read_bytes(), rel
    for blob_name in ("cite.bib", "cite.csl.json", ".well-known/tdmrep.json"):
        blob = (docs / blob_name).read_text(encoding="utf-8")
        for banned in BANNED:
            assert banned not in blob, (blob_name, banned)
    openapi = json.loads((docs / "openapi.json").read_text(encoding="utf-8"))
    for path in NEW_PATHS:
        assert path in openapi["paths"], path
    robots = (docs / "robots.txt").read_text(encoding="utf-8")
    assert [line for line in robots.splitlines() if line.startswith("Disallow:")] == [
        "Disallow: /api/",
        "Disallow: /functions/",
    ]
    assert [line for line in robots.splitlines() if line.startswith("Content-Signal:")] == [
        "Content-Signal: search=yes, ai-input=yes, ai-train=yes",
    ]
    for agent in ROBOT_AGENTS:
        idx = robots.find(f"User-agent: {agent}\n")
        assert idx >= 0, agent
        chunk = robots[idx : idx + 80]
        assert "Allow: /" in chunk, agent
        assert "Disallow" not in chunk, agent
    for path in (
        "/feed.json",
        "/cite.bib",
        "/cite.csl.json",
        "/index.md",
        "/.well-known/tdmrep.json",
    ):
        assert f"Allow: {path}\n" in robots
    headers = (docs / "_headers").read_text(encoding="utf-8")
    assert 'rel="alternate"; type="application/feed+json"' in headers
    assert 'rel="alternate"; type="text/markdown"' in headers
    assert "Content-Type: application/feed+json; charset=utf-8" in headers
    assert "Content-Type: application/x-bibtex; charset=utf-8" in headers
    assert "Content-Type: application/vnd.citationstyles.csl+json; charset=utf-8" in headers
    assert "Content-Type: text/markdown; charset=utf-8" in headers
    assert "Content-Type: application/tdmrep+json\n" in headers
    assert "application/tdmrep+json; charset" not in headers
    sitemap = (docs / "sitemap.xml").read_text(encoding="utf-8")
    pairs = re.findall(r"<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>", sitemap)
    found = dict(pairs)
    for loc, _priority in SITEMAP_LOCS:
        assert found[loc] == DISCOVERY_DAY, loc
    assert found["https://hedidntjump.com/"] == "2026-10-30"
    assert found["https://hedidntjump.com/rss.xml"] == "2026-11-20"
    for loc, day in found.items():
        if loc not in {item[0] for item in SITEMAP_LOCS}:
            assert day != DISCOVERY_DAY, loc
    for tree in TREES:
        pages = list(tree.glob("*.html"))
        assert pages
        for page in pages:
            text = page.read_text(encoding="utf-8")
            assert patch_html(text, page.name, year) == text, page.name
            block = render_block(text, page.name, year)
            head, body = head_body(text)
            assert block in head, page.name
            assert FEED_LINK in head, page.name
            assert "feed.json" not in body, page.name
            assert "citation_title" not in body, page.name
            lines = our_lines(text)
            for banned in BANNED:
                assert banned not in lines, (page.name, banned)
            if page.name == "404.html":
                assert "citation_title" not in text
                assert MARKDOWN_LINK not in text
                continue
            assert f'<meta name="citation_author" content="{AUTHOR}">' in head
            assert f'<meta name="DC.creator" content="{AUTHOR}">' in head
            assert f'<meta name="DC.rights" content="{RIGHTS}">' in head
            assert 'name="citation_public_url"' in head
            assert 'name="DC.identifier"' in head
            expect = PUBLISHED_DATES.get(page.name, year)
            assert f'<meta name="citation_date" content="{expect}">' in head, page.name
            if page.name == "index.html":
                assert MARKDOWN_LINK in head
                assert 'content="2026/"' not in head
                assert "Inquiries of the Record" in body
                assert "The Record, Not the Verdict" in body
            else:
                assert MARKDOWN_LINK not in head
            if page.name in {"volumes.html", "archives.html"}:
                for number in range(1, 6):
                    pdf = f"https://hedidntjump.com/volumes/volume-{number}.pdf"
                    assert f'<meta name="citation_pdf_url" content="{pdf}">' in head
            elif page.name == "foia.html":
                pdf = "https://hedidntjump.com/assets/foia-binary-acknowledgement.pdf"
                assert f'<meta name="citation_pdf_url" content="{pdf}">' in head
                assert (tree / "assets" / "foia-binary-acknowledgement.pdf").is_file()
            else:
                assert "citation_pdf_url" not in text, page.name
        who = (tree / "who.html").read_text(encoding="utf-8")
        assert "1 Chronicles 15:20" in who
        assert "15:20" not in our_lines(who)
        assert not (tree / "security.txt").exists()
        assert not (tree / ".well-known" / "security.txt").exists()
    middleware = (ROOT / "functions" / "_lib" / "www-canonical.mjs").read_text(encoding="utf-8")
    assert "status: 204" in middleware
    assert 'Allow: "GET, HEAD, OPTIONS"' in middleware
    assert 'headers.set("Vary", "Accept")' in middleware
    assert "text/markdown" in middleware
    workflow = (ROOT / ".github" / "workflows" / "verify.yml").read_text(encoding="utf-8")
    assert "scripts/verify_knowledge_access.py" in workflow
    snapshot = {
        rel: (docs / rel).read_bytes()
        for rel in (
            "feed.json",
            "cite.bib",
            "cite.csl.json",
            "index.md",
            ".well-known/tdmrep.json",
            "robots.txt",
            "index.html",
            "llms.txt",
        )
    }
    write_main()
    for rel, blob in snapshot.items():
        assert (docs / rel).read_bytes() == blob, rel
        assert (dist / rel).read_bytes() == blob, rel
    subprocess.check_call([sys.executable, str(ROOT / "scripts" / "write_knowledge_access.py")], cwd=ROOT)
    for rel, blob in snapshot.items():
        assert (docs / rel).read_bytes() == blob, rel
    print(f"knowledge access OK year={year} items={len(items)}")


if __name__ == "__main__":
    main()
