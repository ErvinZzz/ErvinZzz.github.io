#!/usr/bin/env python3
"""Check www.lechen-zhang.com against _meta/WEBSITE_PRACTICE.md.

Standard library only. Run from anywhere:
  python3 -I _meta/check_site.py             # the live site
  python3 -I _meta/check_site.py --local     # the local working copies, before pushing
  python3 -I _meta/check_site.py --only https://www.lechen-zhang.com/BSP/

Pages, local working copies and alternate hosts live in _meta/pages.json.
FAIL = a standing requirement is broken; WARN = a recommendation is not met.
Exit status is 1 when anything FAILs.
"""
import argparse
import json
import mimetypes
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html.parser import HTMLParser

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "pages.json"), encoding="utf-8") as f:
    CFG = json.load(f)
SITE = CFG["site"].rstrip("/")
UA = "site-check/1.0"
CRAWLERS = {
    "Googlebot": "Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)",
    "Bingbot": "Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)",
    "GPTBot": "Mozilla/5.0 (compatible; GPTBot/1.0; +https://openai.com/gptbot)",
    "OAI-SearchBot": "Mozilla/5.0 (compatible; OAI-SearchBot/1.0; +https://openai.com/searchbot)",
    "ClaudeBot": "Mozilla/5.0 (compatible; ClaudeBot/1.0; +claudebot@anthropic.com)",
    "Claude-SearchBot": "Mozilla/5.0 (compatible; Claude-SearchBot/1.0)",
    "PerplexityBot": "Mozilla/5.0 (compatible; PerplexityBot/1.0; +https://perplexity.ai/perplexitybot)",
}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
        "param", "source", "track", "wbr"}
EAGER_IMAGE_LIMIT = 3_000_000  # bytes of images in the initial page load (data-src images load after it)
RESULTS = []


def report(level, check, msg):
    RESULTS.append(level)
    print(f"{level:<4} {check:<4} {msg}")


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


class Fetcher:
    """GET/HEAD a URL, or read it from the local working copy in --local mode."""

    def __init__(self, local):
        self.local = local
        self.cache = {}

    def local_path(self, url):
        if not self.local or not (url + "/").startswith(SITE + "/"):
            return None
        path = urllib.parse.urlsplit(url).path or "/"
        prefixes = [p for p in CFG["local"] if path.startswith(p)]
        if not prefixes:
            return None
        best = max(prefixes, key=len)
        fp = os.path.join(os.path.expanduser(CFG["local"][best]),
                          urllib.parse.unquote(path[len(best):]))
        if path.endswith("/") or os.path.isdir(fp):
            fp = os.path.join(fp, "index.html")
        return fp

    def get(self, url, ua=UA, head=False, follow=True):
        """Return (status, headers with lower-case keys, body bytes)."""
        fp = self.local_path(url)
        if fp is not None:
            if not os.path.isfile(fp):
                return 404, {}, b""
            ctype = mimetypes.guess_type(fp)[0] or "application/octet-stream"
            headers = {"content-type": ctype, "content-length": str(os.path.getsize(fp))}
            if head:
                return 200, headers, b""
            with open(fp, "rb") as f:
                return 200, headers, f.read()
        key = (url, ua, head, follow)
        if key in self.cache:
            return self.cache[key]
        req = urllib.request.Request(url, method="HEAD" if head else "GET",
                                     headers={"User-Agent": ua})
        opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
        try:
            with opener.open(req, timeout=30) as r:
                out = (r.status, {k.lower(): v for k, v in r.headers.items()},
                       b"" if head else r.read())
        except urllib.error.HTTPError as e:
            out = (e.code, {k.lower(): v for k, v in e.headers.items()}, b"")
            if head and e.code in (403, 405):  # some servers refuse HEAD
                return self.get(url, ua=ua, head=False, follow=follow)
        except Exception as e:  # network error, timeout
            out = (0, {"error": str(e)}, b"")
        self.cache[key] = out
        return out


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.in_title = "", False
        self.metas, self.links, self.anchors, self.imgs, self.refs = [], [], [], [], []
        self.ldjson, self.in_ld, self.ld_buf = [], False, ""
        self.text, self.skip, self.cur_a = [], 0, None
        self.abs_depth, self.abstract = 0, []

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "title":
            self.in_title = True
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.metas.append((key.lower(), a.get("content", "")))
        elif tag == "link":
            self.links.append(a)
        elif tag == "script":
            self.skip += 1
            if a.get("type") == "application/ld+json":
                self.in_ld, self.ld_buf = True, ""
        elif tag == "style":
            self.skip += 1
        elif tag == "a":
            self.cur_a = {"href": a.get("href", ""), "text": ""}
            self.anchors.append(self.cur_a)
        elif tag == "img":
            self.imgs.append(a)
        for attr in ("src", "href", "poster", "data-src"):
            if a.get(attr) and not (tag == "a" and attr == "href"):
                self.refs.append(a[attr])
        for part in (a.get("srcset") or "").split(","):
            if part.strip():
                self.refs.append(part.strip().split()[0])
        if tag not in VOID:
            if self.abs_depth:
                self.abs_depth += 1
            elif a.get("id") == "abstract":
                self.abs_depth = 1

    def handle_endtag(self, tag):
        if tag == "title":
            self.in_title = False
        elif tag == "script":
            self.skip -= 1
            if self.in_ld:
                self.ldjson.append(self.ld_buf)
                self.in_ld = False
        elif tag == "style":
            self.skip -= 1
        elif tag == "a":
            self.cur_a = None
        if tag not in VOID and self.abs_depth:
            self.abs_depth -= 1

    def handle_data(self, d):
        if self.in_title:
            self.title += d
        if self.in_ld:
            self.ld_buf += d
        if self.skip:
            return
        self.text.append(d)
        if self.cur_a is not None:
            self.cur_a["text"] += d
        if self.abs_depth:
            self.abstract.append(d)


def same_page(a, b):
    return a.split("#")[0].rstrip("/") == b.split("#")[0].rstrip("/")


def ld_objects(blocks, page_url):
    objs = []
    for raw in blocks:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            report("FAIL", "P6", f"{page_url}: JSON-LD does not parse ({e})")
            continue
        for item in data if isinstance(data, list) else [data]:
            objs.extend(item.get("@graph", [item]) if isinstance(item, dict) else [])
    return objs


def check_site(fx, only):
    # S1 robots.txt
    st, _, body = fx.get(SITE + "/robots.txt")
    if st != 200:
        report("FAIL", "S1", f"robots.txt returns {st}")
    else:
        text = body.decode("utf-8", "replace")
        groups, cur, after_agent = [], None, False
        for line in text.splitlines():
            line = line.split("#")[0].strip()
            if ":" not in line:
                continue
            k, v = (s.strip() for s in line.split(":", 1))
            if k.lower() == "user-agent":
                if not after_agent:  # consecutive User-agent lines share one group
                    cur = {"agents": [], "rules": []}
                    groups.append(cur)
                cur["agents"].append(v)
                after_agent = True
            else:
                after_agent = False
                if cur is not None and k.lower() in ("allow", "disallow"):
                    cur["rules"].append((k.lower(), v))
        names = {c.lower() for c in CRAWLERS} | {"*"}
        bad = [a for g in groups if ("disallow", "/") in g["rules"] and ("allow", "/") not in g["rules"]
               for a in g["agents"] if a.lower() in names]
        report("FAIL" if bad else "PASS", "S1",
               f"robots.txt blocks {', '.join(bad)}" if bad else "robots.txt lets every crawler in")
        if f"sitemap: {SITE}/sitemap.xml".lower() not in text.lower():
            report("WARN", "S1", "robots.txt does not name the sitemap")
    # S2 sitemap.xml
    st, _, body = fx.get(SITE + "/sitemap.xml")
    if st != 200:
        report("FAIL", "S2", f"sitemap.xml returns {st}")
    else:
        try:
            root = ET.fromstring(body)
            ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
            urls = [(u.findtext("s:loc", "", ns).strip(), u.findtext("s:lastmod", "", ns).strip())
                    for u in root.findall("s:url", ns)]
        except ET.ParseError as e:
            report("FAIL", "S2", f"sitemap.xml does not parse ({e})")
            urls = []
        locs = [u for u, _ in urls]
        for p in CFG["pages"]:
            if p["url"] not in locs:
                report("FAIL", "S2", f"sitemap.xml is missing {p['url']}")
        for loc, lastmod in urls:
            if loc not in [p["url"] for p in CFG["pages"]]:
                report("WARN", "S2", f"sitemap lists {loc}, which pages.json does not")
            if not lastmod:
                report("WARN", "S2", f"sitemap entry {loc} has no lastmod")
            if fx.get(loc, head=True)[0] != 200:
                report("FAIL", "S2", f"sitemap entry {loc} does not return 200")
        if urls:
            report("PASS", "S2", f"sitemap.xml lists {len(urls)} page(s)")
    if fx.local:
        return  # S3/S4 need the live server
    # S3 crawlers get the pages
    pages = [p for p in CFG["pages"] if not only or same_page(p["url"], only)]
    refused = [f"{name} -> {p['url']} ({fx.get(p['url'], ua=ua, head=True)[0]})"
               for p in pages for name, ua in CRAWLERS.items()
               if fx.get(p["url"], ua=ua, head=True)[0] != 200]
    report("FAIL" if refused else "PASS", "S3",
           "refused: " + "; ".join(refused) if refused else f"{len(CRAWLERS)} crawler user-agents get every page")
    # S4 one canonical address per page: the http, apex and github.io forms of every page 301 to it.
    # A project repo has its own "Enforce HTTPS" switch, so each page is tried, not only the root.
    bad_hosts = tried = 0
    for page in pages:
        path = urllib.parse.urlsplit(page["url"]).path or "/"
        for alt in CFG["alternate_hosts"]:
            alt_url = alt.rstrip("/") + path
            tried += 1
            st, h, _ = fx.get(alt_url, follow=False)
            loc = h.get("location", "")
            if not (st in (301, 308) and same_page(loc, page["url"])):
                bad_hosts += 1
                report("FAIL", "S4", f"{alt_url} -> {st} {loc} (expected a permanent redirect to {page['url']})")
    if not bad_hosts:
        report("PASS", "S4", f"{tried} alternate addresses redirect to their canonical page")
    # S5 no other GitHub Pages site of the account is served under the domain without being listed:
    # every Pages repo of the user also appears at SITE/<repo>/, and an old copy shows outdated facts under the name.
    if only:
        return
    user = CFG.get("github_user")
    st, _, body = fx.get(f"https://api.github.com/users/{user}/repos?per_page=100")
    if st != 200:
        report("WARN", "S5", f"could not list {user}'s GitHub repos (HTTP {st}); check their Pages by hand")
        return
    listed = {(urllib.parse.urlsplit(p["url"]).path or "/").strip("/").lower() for p in CFG["pages"]}
    extra = []
    for repo in json.loads(body):
        name = repo["name"]
        if not repo.get("has_pages") or name.lower() == f"{user}.github.io".lower() or name.lower() in listed:
            continue
        url = f"{SITE}/{name}/"
        st, _, html_body = fx.get(url)
        hidden = re.search(rb'<meta[^>]+name=["\']robots["\'][^>]+noindex', html_body or b"", re.I)
        if st == 200 and not hidden:
            extra.append(url)
    if extra:
        report("FAIL", "S5", "served under the domain but not in pages.json (unpublish them in the repo's "
                             "Settings -> Pages, or list them): " + ", ".join(extra))
    else:
        report("PASS", "S5", f"no unlisted GitHub Pages site of {user} is served under the domain")


def check_page(fx, page):
    url, kind = page["url"], page["kind"]
    st, _, body = fx.get(url)
    if st != 200:
        report("FAIL", "P1", f"{url} returns {st}")
        return
    p = PageParser()
    p.feed(body.decode("utf-8", "replace"))
    meta = {}
    for k, v in p.metas:
        meta.setdefault(k, v)
    tag = url.replace(SITE, "") or "/"
    fails_before = RESULTS.count("FAIL")

    title = re.sub(r"\s+", " ", p.title).strip()
    if not title:
        report("FAIL", "P2", f"{tag}: no <title>")
    elif len(title) > 70:   # Bing Webmaster Tools reports longer titles as an error
        report("FAIL", "P2", f"{tag}: <title> is {len(title)} chars (at most 70)")
    elif len(title) < 25:
        report("WARN", "P2", f"{tag}: <title> '{title}' is too short to carry search terms")
    desc = meta.get("description", "")
    if not desc:
        report("FAIL", "P3", f"{tag}: no meta description")
    elif len(desc) > 160:   # Bing reports descriptions outside 25-160 chars as an error
        report("FAIL", "P3", f"{tag}: meta description is {len(desc)} chars (at most 160)")
    elif len(desc) < 50:
        report("WARN", "P3", f"{tag}: meta description is {len(desc)} chars (aim for 50-160)")
    canon = [l.get("href", "") for l in p.links if "canonical" in l.get("rel", "").split()]
    if not canon:
        report("FAIL", "P4", f"{tag}: no <link rel=canonical>")
    elif canon[0] != url:
        report("FAIL", "P4", f"{tag}: canonical is {canon[0]}, expected {url}")
    for k in ("og:title", "og:description", "og:url", "og:image", "twitter:card"):
        if not meta.get(k):
            report("FAIL", "P5", f"{tag}: no {k}")
    if meta.get("og:url") and meta["og:url"] != url:
        report("FAIL", "P5", f"{tag}: og:url is {meta['og:url']}, expected {url}")
    if meta.get("og:image"):
        st, h, _ = fx.get(urllib.parse.urljoin(url, meta["og:image"]), head=True)
        ctype = h.get("content-type", "")
        if st != 200:
            report("FAIL", "P5", f"{tag}: og:image returns {st}")
        elif not ctype.startswith(("image/jpeg", "image/png")):
            report("WARN", "P5", f"{tag}: og:image is {ctype}; use JPG/PNG, 1200x630")

    objs = ld_objects(p.ldjson, url)
    want = "Person" if kind == "person" else "ScholarlyArticle"
    hits = [o for o in objs if o.get("@type") == want]
    if not hits:
        report("FAIL", "P6", f"{tag}: no JSON-LD {want}")
    else:
        o = hits[0]
        need = ["name", "url", "sameAs"] if kind == "person" else ["headline", "author", "url", "sameAs"]
        missing = [k for k in need if not o.get(k)]
        if missing:
            report("FAIL", "P6", f"{tag}: JSON-LD {want} lacks {', '.join(missing)}")
        if kind == "paper" and page.get("arxiv"):
            same = o.get("sameAs") or []
            same = [same] if isinstance(same, str) else same
            if not any(page["arxiv"] in s for s in same):
                report("FAIL", "P6", f"{tag}: JSON-LD sameAs does not include arXiv {page['arxiv']}")

    for a in p.anchors:
        href = a["href"].strip()
        if not href or href.startswith(("#", "mailto:", "javascript:")):
            continue
        if same_page(urllib.parse.urljoin(url, href), url):
            report("WARN", "P7", f"{tag}: link '{' '.join(a['text'].split())[:60]}' points to this page itself")

    missing_refs = []
    for ref in dict.fromkeys(p.refs):
        if ref.startswith(("data:", "mailto:", "#", "javascript:")):
            continue
        absu = urllib.parse.urljoin(url, ref).split("#")[0]
        if not absu.startswith(SITE + "/"):
            continue
        if fx.get(absu.split("?")[0], head=True)[0] != 200:
            missing_refs.append(ref)
    if missing_refs:
        report("FAIL", "P8", f"{tag}: missing files: {', '.join(missing_refs[:8])}")

    no_alt = [img.get("src") or img.get("data-src") or "?" for img in p.imgs if not (img.get("alt") or "").strip()]
    if no_alt:   # Bing reports images with no or empty alt text
        report("WARN", "P10", f"{tag}: {len(no_alt)} image(s) without alt text: {', '.join(no_alt[:6])}")

    eager = []
    for img in p.imgs:
        if img.get("loading") == "lazy" or not img.get("src") or img["src"].startswith("data:"):
            continue
        absu = urllib.parse.urljoin(url, img["src"])
        size = int(fx.get(absu, head=True)[1].get("content-length", 0) or 0)
        eager.append((size, img["src"]))
    total = sum(s for s, _ in eager)
    if total > EAGER_IMAGE_LIMIT:
        top = ", ".join(f"{s / 1e6:.1f} MB {u}" for s, u in sorted(eager, reverse=True)[:3])
        report("WARN", "P9", f"{tag}: images in the initial page load total {total / 1e6:.1f} MB (limit "
                             f"{EAGER_IMAGE_LIMIT / 1e6:.0f}); largest: {top}")

    if kind == "paper":
        if not meta.get("citation_title"):
            report("FAIL", "A1", f"{tag}: no citation_title")
        for k in ("citation_publication_date", "citation_pdf_url"):
            if not meta.get(k):
                report("FAIL", "A1", f"{tag}: no {k}")
        if not any(k == "citation_author" for k, _ in p.metas):
            report("FAIL", "A1", f"{tag}: no citation_author")
        words = len(" ".join(p.abstract).split())
        if words < 80:
            report("FAIL", "A2", f"{tag}: abstract section (id=\"abstract\") has {words} words; need >= 80")
        if not re.search(r"@(article|inproceedings|misc)\s*\{", " ".join(p.text), re.I):
            report("FAIL", "A3", f"{tag}: no BibTeX block")
        if page.get("arxiv"):  # hub links are checked live even in --local mode
            fx_live = Fetcher(local=False)
            st, _, abs_html = fx_live.get(f"https://arxiv.org/abs/{page['arxiv']}")
            host_path = url.split("://", 1)[1].rstrip("/").lower()
            bare = host_path.removeprefix("www.")
            if st == 200 and bare not in abs_html.decode("utf-8", "replace").lower():
                report("WARN", "H1", f"{tag}: arXiv {page['arxiv']} abstract page does not link this page "
                                     "(add it to Comments at the next replacement)")
            st = fx_live.get(f"https://huggingface.co/papers/{page['arxiv']}", head=True)[0]
            if st != 200:
                report("WARN", "H2", f"{tag}: no Hugging Face Papers page for {page['arxiv']} ({st})")
    if RESULTS.count("FAIL") == fails_before:
        report("PASS", "P*", f"{tag}: every required page check passes")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--local", action="store_true", help="read pages from the local working copies")
    ap.add_argument("--only", help="check one page (its URL) plus the site-level files")
    args = ap.parse_args()
    fx = Fetcher(args.local)
    print(f"== {'LOCAL working copies' if args.local else 'LIVE'}: {SITE}")
    check_site(fx, args.only)
    for page in CFG["pages"]:
        if not args.only or same_page(page["url"], args.only):
            check_page(fx, page)
    n = {k: RESULTS.count(k) for k in ("PASS", "WARN", "FAIL")}
    print(f"== {n['FAIL']} FAIL, {n['WARN']} WARN, {n['PASS']} PASS")
    sys.exit(1 if n["FAIL"] else 0)


if __name__ == "__main__":
    main()
