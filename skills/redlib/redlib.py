#!/usr/bin/env python3
"""Search and read Reddit through a self-hosted redlib instance.

Python stdlib plus the system `curl`. Everything is parsed out of redlib's
HTML, so the tool works whether or not the instance exposes RSS or JSON. The
markup quirks that break naive parsers:

  * posts are <div id="..." class="post"> -- the id sits between tag and class
  * a post's <h2 class="post_title"> holds the FLAIR anchor first, then the
    title anchor; the title is the one whose href contains /comments/
  * scores are in a title="" attribute (visible text is a bullet when hidden)
  * comments nest inside <blockquote class="replies">, so each split chunk
    contains its children -- the first comment_body in a chunk is its own
"""
import argparse, html, json, os, re, subprocess, sys, urllib.parse

DEFAULT_URL = "http://localhost:8080"  # redlib's own default port
CONFIG = os.path.expanduser("~/.config/redlib/url")


def base_url_source():
    """Where the instance lives, and where that came from: $REDLIB_URL, else
    the first line of ~/.config/redlib/url, else localhost:8080. The file is
    there because an env var set in a shell profile does not reach every agent
    launch path."""
    url = os.environ.get("REDLIB_URL", "").strip()
    if url:
        return url.rstrip("/"), "$REDLIB_URL"
    try:
        with open(CONFIG) as f:
            url = f.readline().strip()
    except OSError:
        pass
    if url:
        return url.rstrip("/"), CONFIG
    return DEFAULT_URL, "default"


def base_url() -> str:
    return base_url_source()[0]


def clean_url(raw: str) -> str:
    """An instance URL as pasted: scheme and host, maybe a port or a path
    prefix. Query strings and fragments are dropped; anything else is refused
    rather than written to the config file."""
    raw = raw.strip().strip("'\"<>")
    if raw and "://" not in raw:
        raw = "https://" + raw
    u = urllib.parse.urlsplit(raw)
    if u.scheme not in ("http", "https") or not u.hostname or re.search(r"\s", raw):
        raise ValueError(f"not an http(s) URL: {raw!r}")
    return urllib.parse.urlunsplit((u.scheme, u.netloc, u.path.rstrip("/"), "", ""))


def configure(raw, check=True):
    """`config`: with a URL, check that it answers like redlib and save it to
    ~/.config/redlib/url; without one, show what is in use."""
    global BASE
    if raw is None:
        url, src = base_url_source()
        print(f"instance: {url}\nfrom:     {src}")
        if src == "default":
            print(f"set one with: redlib.py config <url>  (saved to {CONFIG})")
        return
    try:
        url = clean_url(raw)
    except ValueError as e:
        sys.exit(f"redlib: {e}")
    if check:
        BASE = url
        try:
            doc = get("/r/popular")
        except SystemExit as e:
            hint = ("" if "://" in raw else
                    "; for a plain-HTTP instance, include http://")
            sys.exit(f"{e.code}\nnot saved{hint} (--no-check saves it anyway)")
        if 'class="post' not in doc:
            sys.exit(f"redlib: {url} answered, but not with a redlib post "
                     "listing; not saved (use --no-check to save it anyway)")
    os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
    with open(CONFIG, "w") as f:
        f.write(url + "\n")
    print(f"saved {url} to {CONFIG}" + ("" if check else " (not checked)"))
    env = os.environ.get("REDLIB_URL", "").strip()
    if env:
        print(f"note: $REDLIB_URL is set ({env}) and takes precedence over "
              "the file; unset it to use the saved URL")


BASE = base_url()


def get(path: str) -> str:
    """The only network call in this tool. GET only, no body, ever.

    Deliberately read-only: this exists to search and read, never to write.
    redlib itself is an unauthenticated read-only frontend with no posting
    capability, so this is belt-and-braces -- but the guard is explicit so a
    future edit cannot quietly turn it into a write path.

    Fetched with curl, not urllib: on macOS, Local Network privacy can block
    a Homebrew (ad-hoc-signed) Python from LAN hosts ("No route to host",
    EHOSTDOWN) even with Python allowed, and each Python upgrade can re-break
    it. curl (Apple-signed) is unaffected. Do not "simplify" this to urllib.

    -g turns off curl's URL globbing, so [ ] { } in a path are sent as-is.
    """
    cmd = ["curl", "-g", "-sS", "-L", "--max-time", "30", "-A", "redlib-cli",
           "-w", "\n%{http_code}", "--", BASE + path]
    # no -d/-F/-T/-X/--data*/--json/--upload-file: a plain URL is always a GET
    assert not any(a.startswith(("-d", "-F", "-T", "-X", "--data", "--json",
                                 "--form", "--upload", "--request"))
                   for a in cmd[:-1]), "redlib client is read-only"
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode:
        sys.exit(f"redlib: curl failed ({r.returncode}) for {BASE}: "
                 f"{r.stderr.decode().strip()}")
    doc, _, code = r.stdout.decode("utf-8", "replace").rpartition("\n")
    blocked = CHALLENGE.search(doc[:20000]) and 'class="post' not in doc
    if blocked or code in ("403", "418", "429") and not _redlib_error(doc):
        sys.exit(f"redlib: {BASE} answered HTTP {code} with a bot check: it "
                 "blocks scripted clients. Use another instance or self-host.")
    if not code.startswith("2"):
        why = _redlib_error(doc) or "no error text"
        sys.exit(f"redlib: {BASE} answered HTTP {code}: {why}")
    return doc


# Public instances often sit behind Anubis, go-away or Cloudflare, which a
# script cannot pass. Say so instead of printing "no results".
CHALLENGE = re.compile(r"anubis|go-away|Just a moment|cf-chl|captcha", re.I)


def _redlib_error(doc):
    """redlib's own error page: <title>Error: ...</title> and a detail line.
    On public instances this is usually Reddit refusing or rate-limiting the
    instance, not a problem with the request."""
    title = _first(doc, r"<title>\s*Error:\s*(.*?)</title>")
    if not title:
        return ""
    detail = txt(_first(doc, r'<p class="error_detail">(.*?)</p>'))
    return txt(title) + (f". {detail}" if detail else "")


def txt(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def _first(blk, pat, default=""):
    m = re.search(pat, blk, re.S)
    return m.group(1) if m else default


def posts(doc):
    for b in re.split(r'<div class="post"', doc)[1:]:
        t = re.search(r'<a href="(/r/[^"]*?/comments/[^"]+)"[^>]*>(.*?)</a>', b, re.S)
        if not t:
            continue
        yield dict(
            title=txt(t.group(2)), url=t.group(1),
            score=_first(b, r'class="post_score"[^>]*title="([^"]*)"'),
            when=_first(b, r'class="created"[^>]*title="([^"]*)"'),
            author=txt(_first(b, r'class="post_author[^"]*"[^>]*>(.*?)</a>')),
            flair=txt(_first(b, r'class="post_flair"[^>]*>(.*?)</a>')),
            ncom=txt(_first(b, r'class="post_comments"[^>]*>(.*?)</a>')),
        )


def comments(doc):
    for b in re.split(r'<div id="[^"]*" class="comment"[^>]*>', doc)[1:]:
        body = re.search(r'<div class="comment_body[^"]*"><div class="md">(.*?)</div></div>', b, re.S)
        if not body:
            continue
        yield dict(
            score=_first(b, r'class="comment_score" title="([^"]*)"'),
            author=txt(_first(b, r'class="comment_author[^"]*"[^>]*>(.*?)</a>')),
            body=txt(body.group(1)),
        )


def post_head(doc, url):
    """The post on its own page. Unlike a listing it is <div class="post
    highlighted">, and the title is bare text in <h1 class="post_title">
    after the flair anchor, not a /comments/ link."""
    b = doc[doc.find('<div class="post highlighted"'):]
    h1 = _first(b, r'<h1 class="post_title">(.*?)</h1>')
    if not h1:
        return None
    return dict(
        title=txt(re.sub(r'<a [^>]*class="post_flair".*?</a>', " ", h1, flags=re.S)),
        url=url,
        score=_first(b, r'class="post_score"[^>]*title="([^"]*)"'),
        when=_first(b, r'class="created"[^>]*title="([^"]*)"'),
        author=txt(_first(b, r'class="post_author[^"]*"[^>]*>(.*?)</a>')),
        flair=txt(_first(h1, r'class="post_flair"[^>]*>(.*?)</a>')),
        link=html.unescape(_first(b, r'<a id="post_url" href="([^"]*)"')),
    )


def selftext(doc):
    # target the markdown div directly: matching post_body loosely swallows
    # redlib's "you are about to leave Redlib" modal that follows it
    return txt(_first(doc, r'<div class="post_body[^"]*">\s*(?:<!-- SC_OFF -->)?\s*<div class="md">(.*?)</div>'))


def _num(s):
    try:
        return int(s)
    except (TypeError, ValueError):
        return 0


def main():
    ap = argparse.ArgumentParser(description="Search/read Reddit via redlib")
    sub = ap.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("search", help="search a subreddit (or all of reddit)")
    s.add_argument("query")
    s.add_argument("-r", "--sub", help="restrict to this subreddit")
    s.add_argument("--sort", default="relevance",
                   choices=["relevance", "hot", "top", "new", "comments"])
    s.add_argument("-t", "--time", default="all",
                   choices=["hour", "day", "week", "month", "year", "all"])
    s.add_argument("-n", type=int, default=15)

    f = sub.add_parser("feed", help="browse a subreddit")
    f.add_argument("sub")
    f.add_argument("--sort", default="hot", choices=["hot", "new", "top", "rising"])
    f.add_argument("-n", type=int, default=15)

    p = sub.add_parser("post", help="read a post and its comments")
    p.add_argument("url", help="redlib path or full URL")
    p.add_argument("-n", type=int, default=20, help="top N comments by score")
    p.add_argument("--min-len", type=int, default=50, help="skip shorter comments")

    for x in (s, f, p):
        x.add_argument("--json", action="store_true")

    c = sub.add_parser("config", help="save the instance URL, or show it")
    c.add_argument("url", nargs="?", help="instance URL; omit to show the current one")
    c.add_argument("--no-check", action="store_true",
                   help="save without checking that the instance answers")
    a = ap.parse_args()

    if a.cmd == "config":
        configure(a.url, check=not a.no_check); return

    if a.cmd in ("search", "feed"):
        if a.cmd == "search":
            q = {"q": a.query, "sort": a.sort, "t": a.time}
            if a.sub:
                q["restrict_sr"] = "on"
            path = (f"/r/{a.sub}" if a.sub else "") + "/search?" + urllib.parse.urlencode(q)
        else:
            path = f"/r/{a.sub}/{a.sort}"
        rows = list(posts(get(path)))[: a.n]
        if a.json:
            print(json.dumps(rows, indent=2)); return
        for i, r in enumerate(rows, 1):
            print(f"{i:2}. {r['score']:>6} pts  {r['ncom']:<13} {r['when']}")
            print(f"    {r['title']}")
            print(f"    {r['author']}  [{r['flair']}]  {r['url']}")
        if not rows:
            print("no results")
        return

    path = a.url if a.url.startswith("/") else urllib.parse.urlparse(a.url).path
    doc = get(path)
    head = post_head(doc, path)
    body = selftext(doc)
    cs = [c for c in comments(doc) if len(c["body"]) >= a.min_len]
    cs.sort(key=lambda c: -_num(c["score"]))
    cs = cs[: a.n]
    if a.json:
        print(json.dumps({"post": head, "selftext": body, "comments": cs}, indent=2)); return
    if head:
        flair = f" [{head['flair']}]" if head["flair"] else ""
        print(f"# {head['title']}{flair}\n  {head['score']} pts | {head['author']} | {head['when']}")
        if head["link"]:
            print(f"  link: {head['link']}")
        print()
    if body:
        print(f"{body}\n")
    print(f"--- top {len(cs)} comments ---\n")
    for c in cs:
        print(f"[{c['score']:>5}] {c['author']}\n  {c['body']}\n")


if __name__ == "__main__":
    main()
