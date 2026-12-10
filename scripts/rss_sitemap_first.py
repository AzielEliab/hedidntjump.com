"""First sitemap listing for Atom entries that have no JSON-LD datePublished.

CI checks out with actions/checkout@v4 at the default depth of 1, so git log
is not run in CI. This table is the committed result of a full local history
search and must not be regenerated from a shallow checkout.

Method: `git log --follow --reverse` on docs/sitemap.xml and on
dist/sitemap.xml. For each URL, the row is the earliest commit whose file
contains that exact `<loc>` (`&` in query URLs is stored as `&amp;`).
`updated` is that commit's author timestamp (`%aI`). It is not truncated
to midnight, it is not the 2026-11-20 discovery-file lastmod from 0a0d887
(llms.txt, ai.txt, and /doors), and it is not the day the feed files were
added (0ada431, 2026-11-27).

Every URL below was found in sitemap.xml. None fell through to the earliest
commit that added the page file.
"""

from __future__ import annotations

SITEMAP_FIRST: dict[str, dict[str, str]] = {
    "/": {
        "updated": "2026-09-12T09:42:51+00:00",
        "commit": "88b9ac4bb23b223798fd43755102edc414a74810",
    },
    "/case": {
        "updated": "2026-09-13T02:57:20+00:00",
        "commit": "254b634cd18f377096790e6e7aa11d3ec1c1f39a",
    },
    "/inquiries": {
        "updated": "2026-09-13T02:57:20+00:00",
        "commit": "254b634cd18f377096790e6e7aa11d3ec1c1f39a",
    },
    "/volumes": {
        "updated": "2026-09-13T02:57:20+00:00",
        "commit": "254b634cd18f377096790e6e7aa11d3ec1c1f39a",
    },
    "/reader?volume=1&page=1": {
        "updated": "2026-10-02T05:14:05-07:00",
        "commit": "a0557b05da3eb9d71eaf925a4becfcee4b2278b9",
    },
    "/reader?volume=2&page=1": {
        "updated": "2026-10-02T05:14:05-07:00",
        "commit": "a0557b05da3eb9d71eaf925a4becfcee4b2278b9",
    },
    "/reader?volume=3&page=1": {
        "updated": "2026-10-02T05:14:05-07:00",
        "commit": "a0557b05da3eb9d71eaf925a4becfcee4b2278b9",
    },
    "/reader?volume=4&page=1": {
        "updated": "2026-10-02T05:14:05-07:00",
        "commit": "a0557b05da3eb9d71eaf925a4becfcee4b2278b9",
    },
    "/reader?volume=5&page=1": {
        "updated": "2026-10-02T05:14:05-07:00",
        "commit": "a0557b05da3eb9d71eaf925a4becfcee4b2278b9",
    },
    "/press": {
        "updated": "2026-09-13T02:57:20+00:00",
        "commit": "254b634cd18f377096790e6e7aa11d3ec1c1f39a",
    },
    "/archives": {
        "updated": "2026-09-13T02:57:20+00:00",
        "commit": "254b634cd18f377096790e6e7aa11d3ec1c1f39a",
    },
    "/reader": {
        "updated": "2026-09-13T01:11:08+00:00",
        "commit": "8e3dd4c83c83fb8a9ec5bc333d56fcba75c9d4ed",
    },
    "/who": {
        "updated": "2026-09-13T11:37:35+00:00",
        "commit": "3ba9ae8d136213500a29d105d6f84495ee14247c",
    },
    "/doors": {
        "updated": "2026-10-02T05:14:05-07:00",
        "commit": "a0557b05da3eb9d71eaf925a4becfcee4b2278b9",
    },
    "/copyrights": {
        "updated": "2026-09-13T02:57:20+00:00",
        "commit": "254b634cd18f377096790e6e7aa11d3ec1c1f39a",
    },
    "/receipts": {
        "updated": "2026-09-14T00:19:37+00:00",
        "commit": "e6020f9a164b5d71c92b89511e7386b4fb91bf54",
    },
}
