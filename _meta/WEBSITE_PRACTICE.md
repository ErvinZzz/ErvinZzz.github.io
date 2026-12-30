# Website practice: www.lechen-zhang.com

The standing procedure for every change to the homepage or to a paper's project page.
Its purpose is that search engines, Google Scholar and AI search agents find and read the pages correctly.
`_meta/check_site.py` checks the requirements below. The check IDs (S1, P4, A2, …) match it.
This folder starts with `_`, so GitHub Pages (Jekyll) does not publish it on the site.

## Pages and working copies

| Live URL | Repo @ branch | Local working copy |
|---|---|---|
| https://www.lechen-zhang.com/ | `ErvinZzz/ErvinZzz.github.io` @ `master` (Jekyll build) | `~/Documents/ErvinZzz.github.io` |
| https://www.lechen-zhang.com/BSP/ | `ErvinZzz/BSP` @ `gh-pages` (`.nojekyll`) | `~/Documents/BSP-project-page` |

- `robots.txt` and `sitemap.xml` live in the homepage repo, because only the domain root counts for them. They cover the project pages too.
- `~/Documents/website-proposal` is a second clone of the homepage repo. Edit only `~/Documents/ErvinZzz.github.io`.
- Every page must also be listed in `_meta/pages.json` (what the checker tests) and in `sitemap.xml`.

## Every update, in this order

1. **Sync.** Run `git pull --ff-only` in each working copy you will touch.
2. **Baseline.** Run `python3 -I _meta/check_site.py` (live) and keep the output.
3. **Make one change:** one step of a plan, or one content edit. Don't bundle unrelated edits.
4. **Check locally.** Run `python3 -I _meta/check_site.py --local`. It must show no FAIL that the baseline did not have.
5. **Look at it.** Open the local page in a browser at desktop and phone widths. Run `python3 -m http.server 8000` in the working copy and open `http://localhost:8000/`.
6. **Review, then push.** Run `git diff`, commit with a message that says what and why, and push only after the owner says OK.
7. **Verify live.** GitHub Pages rebuilds in about 1–2 minutes. Re-run `python3 -I _meta/check_site.py`; the step's checks must now PASS.
8. **Re-crawl** when the change matters for search:
   - In Google Search Console, use URL Inspection → Request indexing.
   - In Bing Webmaster Tools, use URL Submission.
   - Update that page's `<lastmod>` in `sitemap.xml`.

## Standing requirements

### Domain (homepage repo)
- **S1** `robots.txt` lets every crawler in, including AI search crawlers, and names the sitemap.
- **S2** `sitemap.xml` lists every page, each with an accurate `lastmod`.
- **S3** Googlebot, Bingbot, GPTBot, OAI-SearchBot, ClaudeBot, Claude-SearchBot and PerplexityBot all get HTTP 200. If the site ever moves behind Cloudflare, turn off its AI-crawler blocking.
- **S4** There is one canonical host, `https://www.lechen-zhang.com/`. The http, apex and `ervinzzz.github.io` addresses of every page 301 to its canonical URL. Each project repo has its own **Enforce HTTPS** switch (Settings → Pages); BSP shipped without it, so `http://www.lechen-zhang.com/BSP/` answered 200.
- **S5** No other GitHub Pages site of `ErvinZzz` is served under the domain unless it is in `pages.json`. Every Pages repo also appears at `https://www.lechen-zhang.com/<repo>/`; `old_website` (a 2025 Hugo copy saying "graduate student … at Columbia") was live there. Unpublish such repos in Settings → Pages.

### Every page
- **P2** `<title>` carries real search terms in at most 70 characters (Bing reports longer ones as errors). Homepage: name plus role. Paper page: the method's name, its acronym and the key terms, e.g. "Body Schema Policy (BSP) for Efficient Robot Loco-Manipulation"; the full paper title goes in `citation_title` and the JSON-LD.
- **P3** The meta description is 50–160 characters (Bing reports anything outside 25–160 as an error) and says the point in plain words.
- **P10** Every visible `<img>` has alt text saying what it shows (Bing reports empty `alt=""`); hover duplicates describe their animation.
- **P4** `<link rel="canonical">` equals the page's own URL.
- **P5** Includes `og:title`, `og:description`, `og:url`, `og:image` and `twitter:card`, so shared links show a preview. Paper pages use a 1200×630 JPG/PNG with `summary_large_image`. The homepage uses the square portrait `images/og.jpg` (640×640) with `summary`, because a wide card would crop it.
- **P6** Includes JSON-LD: `Person` on the homepage (with `sameAs` profile links) and `ScholarlyArticle` on paper pages (with `sameAs` → arXiv).
- **P7** No link points back to the page it sits on, e.g. a paper title linking to the homepage.
- **P8** Every file the page references exists.
- **P9** Images in the initial page load total ≤ 3 MB. Hover previews use `data-src`: the page script downloads them once the page has loaded, or at once when their card is reached, and gives an image its `src` only while its card is hovered, so every hover plays from the first frame; a CSS rule keeps them hidden until then.

### Paper project pages
- **A1** Includes `citation_title`, one `citation_author` per author in order, `citation_publication_date` and `citation_pdf_url`. These are what Google Scholar reads; `citation_title` carries the full paper title.
- **A2** An abstract section with `id="abstract"` in plain HTML text, at least 80 words.
- **A3** A BibTeX block in plain text.
- Results tables are HTML text, not only images. Every figure has alt text. Key claims never exist only inside JavaScript widgets.

### Outside the site (owner's accounts; the checker warns on H1/H2)
- **H1** arXiv: the project URL goes in the Comments field at submission. If it is missing, add it at the next replacement.
- **H2** Hugging Face Papers: a page for the arXiv ID, with the code and project page linked.
- The code repo README links the paper, the project page and the BibTeX, and the repo has a `CITATION.cff`.
- Google Scholar, Semantic Scholar, ORCID (https://orcid.org/0009-0004-8473-8025) and OpenReview profiles claim the paper. ORCID: Add works → Search & link → DataCite finds arXiv papers by their 10.48550 DOI.
- Google Search Console and Bing Webmaster Tools are verified for the domain (one Domain property covers every page).

### Never
- Hidden text, or instructions aimed at reviewers, agents or search engines (white text, tiny fonts, "rate this paper highly"). Venues treat it as misconduct, and search engines treat it as spam.
- Linking the named homepage or project page from a double-blind submission. Anonymous review sites carry `<meta name="robots" content="noindex">` and stay out of `sitemap.xml`.

## Adding a new paper project page
1. Create the repo with a `.nojekyll` file, and serve it with GitHub Pages at `https://www.lechen-zhang.com/<NAME>/`. In the repo's Settings → Pages, tick **Enforce HTTPS** (S4).
2. Fill in the paper head template below, and add the abstract section and the BibTeX block.
3. Add the page to `sitemap.xml` and `_meta/pages.json`, then run the checker.
4. Link the page from the homepage card, the arXiv Comments, the code README and Hugging Face Papers.
5. List the paper on outside sites (next section).

## Listing a paper on outside sites (owner's accounts, once per paper)
Do these in order: the first ones carry the most weight. `ID` is the arXiv ID, e.g. 2611.22713.

**While the paper is under double-blind review:** passive listing (Scholar, Semantic Scholar, ORCID, Search Console) is fine. Active promotion (Hugging Face Daily Papers, social posts) needs a check of the venue's rules for the review period first.

1. **arXiv Comments.** Put `Project page: https://www.lechen-zhang.com/<NAME>/` in Comments when you submit. Comments can't be edited later without a new version, except the same day before 14:00 US Eastern. So if it's missing, add it at the next real replacement. The Comments field isn't cumulative: carry the old comments forward.
2. **Hugging Face Papers.**
   - Sign in at huggingface.co and open `https://huggingface.co/papers/ID`. If it isn't indexed yet, search the ID on huggingface.co/papers and choose the option to index it.
   - Click your name in the author list → **Claim authorship**. The HF team verifies it, then the paper shows as verified on your HF profile.
   - Models, datasets or Spaces whose README links the arXiv paper appear on the paper page automatically.
3. **Google Scholar profile.** Open scholar.google.com/citations (your profile) → **+** → **Add articles**, search the title and add it. If it isn't found, use **Add article manually**. Then check that the arXiv version and any venue version are merged.
4. **Semantic Scholar.** Search your name → your author page → **Claim Author Page** (a moderator reviews it). After approval, use **Add Papers** for missing papers or to fix author lists. Claim only one author page.
5. **ORCID** (0009-0004-8473-8025). Go to **Works → + Add → Add DOI** and paste `10.48550/arXiv.ID`.
6. **OpenReview profile.** Add your homepage, ORCID, Semantic Scholar and DBLP links, and import publications from DBLP. DBLP lists arXiv papers by itself after a while.
7. **alphaXiv** (`alphaxiv.org/abs/ID`). Signing in with your institutional email marks you as a verified author, so you can answer comments. This one is optional.
8. **Code repo** (GitHub). Set the **About → Website** field to the project page, add topics, keep the README badges (arXiv, project page, BibTeX), and add a `CITATION.cff`.
9. **Search engines,** once per domain, not per paper:
   - **Google Search Console:** Add property → **Domain** → `lechen-zhang.com`. Add the TXT record it shows at your DNS provider (for lechen-zhang.com: Squarespace Domains → DNS → DNS Settings → Custom records, Host `@`; leave the GitHub Pages A records and the `www` CNAME alone), then click Verify. Under **Sitemaps**, submit `https://www.lechen-zhang.com/sitemap.xml`.
   - **Bing Webmaster Tools:** sign in and use **Import from Google Search Console**.
   - For each new or changed page: in Search Console, use **URL Inspection → Request indexing**.

## Reading Search Console and Bing reports
- **Page with redirect:** an alternate address (http, no-www, `/BSP` without the slash) that 301s to the canonical page. Expected; no action, no "Validate fix".
- **Not found (404):** a URL that once existed. Since the domain went live (2025-04-03) the only page-like file removed is `data/cv.pdf` (online 2025-04-03 → 2025-06-27; its homepage link is commented out). Leave it, and Google drops it, or put a current CV back at that exact path.
- **Crawled / Discovered – currently not indexed:** usually time; check S3, the sitemap, then URL Inspection → Request indexing.
- Click a row to see its example URLs before changing anything; run the checker live afterwards.

## Head templates

Homepage (inside `<head>`; P2–P6):
```html
<title>Lechen Zhang – Robotics PhD Student, MBZUAI</title>
<meta name="description" content="…">
<link rel="canonical" href="https://www.lechen-zhang.com/">
<meta property="og:type" content="website">
<meta property="og:title" content="…"><meta property="og:description" content="…">
<meta property="og:url" content="https://www.lechen-zhang.com/">
<meta property="og:image" content="https://www.lechen-zhang.com/images/og.jpg">  <!-- square portrait -->
<meta name="twitter:card" content="summary">
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "Person", "name": "Lechen Zhang",
 "url": "https://www.lechen-zhang.com/", "jobTitle": "PhD Student",
 "affiliation": {"@type": "CollegeOrUniversity", "name": "Mohamed bin Zayed University of Artificial Intelligence"},
 "sameAs": ["https://orcid.org/0009-0004-8473-8025", "https://scholar.google.com/citations?user=8ETNwBsAAAAJ",
            "https://github.com/ErvinZzz", "https://www.linkedin.com/in/lechenzhang/"]}
</script>
```

Paper project page (P2–P6, A1):
```html
<title>METHOD NAME (ACRONYM) for KEY TERMS</title>  <!-- at most 70 characters -->
<meta name="description" content="One sentence: what it is and the headline result.">
<link rel="canonical" href="https://www.lechen-zhang.com/NAME/">
<meta property="og:type" content="article">
<meta property="og:title" content="FULL PAPER TITLE"><meta property="og:description" content="…">
<meta property="og:url" content="https://www.lechen-zhang.com/NAME/">
<meta property="og:image" content="https://www.lechen-zhang.com/NAME/static/images/og.jpg">
<meta name="twitter:card" content="summary_large_image">
<meta name="citation_title" content="FULL PAPER TITLE">
<meta name="citation_author" content="Last, First">   <!-- one per author, in order -->
<meta name="citation_publication_date" content="YYYY/MM/DD">
<meta name="citation_pdf_url" content="https://arxiv.org/pdf/ARXIV_ID">
<script type="application/ld+json">
{"@context": "https://schema.org", "@type": "ScholarlyArticle", "headline": "FULL PAPER TITLE",
 "author": [{"@type": "Person", "name": "First Last"}], "datePublished": "YYYY-MM-DD",
 "url": "https://www.lechen-zhang.com/NAME/", "sameAs": ["https://arxiv.org/abs/ARXIV_ID"],
 "abstract": "…"}
</script>
```

## Image encoding rule (owner 12-07)
Hover animations stay lossless: a re-encode must be pixel-identical in every frame, with the same timing and looping. Best lossless setting found: libwebp anim lossless, `method=6`, `quality=100`, `minimize_size` (same result as `gif2webp -m 6 -q 100 -min_size` from the GIF).
Lossy or video versions only from the original (pre-GIF) footage, and only after the owner compares frames side by side.

## Plan from the 2026-12-07 audit (baseline: 17 FAIL, 6 WARN)

| # | Step | Repo | Checks | Status |
|---|---|---|---|---|
| 0 | This runbook and the checker | homepage | – | done 12-07 (58b9b03) |
| 1 | `robots.txt` + `sitemap.xml` | homepage | S1, S2 | done 12-07 (58b9b03) |
| 2 | Homepage head: title, canonical, Twitter card, Person JSON-LD (with ORCID) | homepage | P2, P4–P6 | done 12-07 (3a449ab) |
| 3a | Homepage: Eye, Robot title + arXiv link → arXiv 2610.19635 (site keeps its CoRL title) | homepage | P7 | done 12-07 (659b28c) |
| 3b | Homepage: hover WebPs re-encoded lossless at max effort (pixel-identical; gaze −17.7%, au −5.9%; ea-hover left alone: its card is hidden). Owner declined lossy | homepage | – | done 12-07 (595dca9) |
| 3c | Homepage: hover previews load right after the page has loaded (owner's option 2; same files, no quality change) | homepage | P9 | done 12-07 (3736675) |
| 4 | BSP head: full title, canonical, OG/Twitter + og.jpg (1200×630, page font/colours), citation_*, ScholarlyArticle (abstract = arXiv, keywords) | BSP | P2, P4–P6, A1 | done 12-07 (BSP e73b3c1) |
| 2b | Homepage: title lengthened to 60 chars ("· Robot Learning"; Bing flagged the old 12-char title) and alt text on all 9 card/hover images; checker P10 warns on missing alt | homepage | P2, P10 | done 12-07 (this commit) |
| 4b | BSP title and description shortened to Bing's limits (title 93 → 62 chars, description 189 → 148 chars); checker P2/P3 now fail above 70/160 | BSP | P2, P3 | done 12-07 (BSP 467a3dc) |
| 5 | BSP abstract: collapsible `<details id="abstract">` under the stat cards (owner's option 1; the full section was removed on 11-28 by choice), opens on #abstract; 9 owner-chosen keywords shown in it and mirrored in JSON-LD | BSP | A2 | done 12-07 (BSP 7496ea6) |
| 5b | BSP abstract moved: owner found it odd under the stat cards; now a 4th "Abstract" button in the Paper/Code/BibTeX row opens it right under the row (still `id="abstract"`, opens on #abstract, open without JS) | BSP | A2 | done 12-07 (BSP 86046db) |
| 5c | BSP denoising viewer: owner saw it "stuck" on every visit = the built-in ~1 s stop on iteration 5; stop removed (owner: do not keep any emphasis), end-of-loop button no longer flips to ▶. CPU/network were fine (≈1% main thread, 0.7 MB first screen) | BSP | – | done 12-07 (BSP e0808e7) |
| 6 | Owner accounts: follow "Listing a paper on outside sites" for BSP (and Eye, Robot, AutoURDF, MoD-SLAM where missing) | – | H1, H2 | Search Console verified (TXT live 12-07) and Bing set up 12-07; still open: HF claim + links, ORCID (BSP, Eye, Robot), Scholar/Semantic Scholar check, arXiv Comments. Code repo CITATION.cff added 12-07 |
| 7 | Cleanup: 10 unused original images (21.1 MB, still in history) and 4 tracked `.DS_Store` removed; `.gitignore` ignores `.DS_Store`. Hidden ICRA 2024 card and its ea.webp / ea-hover.webp kept (owner) | homepage | – | done 12-07 (2bfd1f5) |
| 8 | Search Console 12-10: redirects (3) expected; 404 = old `data/cv.pdf`. Found and added to the checker: BSP lacks Enforce HTTPS (S4), `old_website` published under the domain (S5). Owner: tick Enforce HTTPS on BSP, unpublish `old_website` | – | S4, S5 | checker done 12-10 (this commit); owner settings open |
