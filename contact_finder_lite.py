#!/usr/bin/env python3
"""contact-finder-lite: find the public contact details on one website.

  contact-finder-lite example.com
  contact-finder-lite https://example.com --json --max-pages 3

Looks at the home page plus a few same-site contact and about pages. Finds emails
(also "name [at] site [dot] com"), phone links, and LinkedIn, X, Facebook and Instagram pages.
Polite by default: obeys robots.txt, waits between pages, and stops at a small page limit.
Free and open source (MIT). Part of Tidy Byte Tools.
"""
import argparse
import json
import logging
import sys
import time
import urllib.error
import urllib.request
import urllib.robotparser

import html, re, urllib.parse
from html.parser import HTMLParser

EMAIL = re.compile(r"(?<![\w.+-])[A-Za-z0-9._%+-]{1,64}@[A-Za-z0-9.-]{1,253}\.[A-Za-z]{2,24}(?![\w-])")
OBF = re.compile(r"([A-Za-z0-9._%+-]{1,64})\s*[\[\(\{]\s*at\s*[\]\)\}]\s*([A-Za-z0-9-]{1,63}(?:\s*[\[\(\{]\s*dot\s*[\]\)\}]\s*[A-Za-z0-9-]{1,63})+)", re.I)
BAD_TLD = {"png", "jpg", "jpeg", "gif", "svg", "webp", "css", "js", "ico", "avif", "bmp", "tif", "mp4", "woff", "woff2"}
BAD_LOCAL = ("sentry", "example", "your", "name@", "email@", "user@", "wixpress", "u00")
SOCIAL = {
    "linkedin": re.compile(r"^https?://([a-z]{2,3}\.)?linkedin\.com/(company|in|school|showcase)/[^/?#]+", re.I),
    "x": re.compile(r"^https?://(www\.)?(twitter|x)\.com/(?!intent|share|home|search|hashtag|i/)[A-Za-z0-9_]{1,15}/?$", re.I),
    "facebook": re.compile(r"^https?://(www\.|m\.)?facebook\.com/(?!sharer|share|dialog|plugins|tr\b)[^/?#]+", re.I),
    "instagram": re.compile(r"^https?://(www\.)?instagram\.com/(?!p/|reel/|explore)[A-Za-z0-9_.]+/?$", re.I),
}
PLACEHOLDER = re.compile(r"""placeholder\\?["']?\s*[=:]\s*\\?(["'])(?:(?!\1).){0,300}?\\?\1""", re.I)
CONTACT_HINT = re.compile(r"contact|about|team|impressum|imprint|kontakt|contacto|contato|support|company|legal|reach|get-in-touch|press", re.I)


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links, self.text, self.title, self._in_title, self._a = [], [], "", False, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "a" and a.get("href"):
            self._a = [a["href"], ""]
            self.links.append(self._a)
        elif tag == "title":
            self._in_title = True
        elif tag == "meta" and (a.get("property") or a.get("name") or "").lower() in ("og:email", "contact:email"):
            self.text.append(a.get("content") or "")

    def handle_endtag(self, tag):
        if tag == "a":
            self._a = None
        elif tag == "title":
            self._in_title = False

    def handle_data(self, data):
        self.text.append(data)
        if self._a is not None:
            self._a[1] += data
        if self._in_title:
            self.title += data


def clean_email(e):
    e = e.strip(".").strip()
    low = e.lower()
    local, _, dom = low.partition("@")
    if dom.rsplit(".", 1)[-1] in BAD_TLD or any(b in low for b in BAD_LOCAL) or re.search(r"@\d+x\.", low):
        return None
    if len(local) > 40 and re.fullmatch(r"[0-9a-f]+", local):
        return None  # tracking hashes
    return low


def norm_phone(p):
    p = urllib.parse.unquote(p).strip()
    digits = re.sub(r"[^\d+]", "", p)
    return digits if 7 <= len(digits.lstrip("+")) <= 15 else None


def parse(body, base):
    """Returns dict(emails, phones, socials, links[(abs_url, text)], title)."""
    p = Page()
    try:
        p.feed(body)
    except Exception:
        pass
    # Drop form placeholders (e.g. placeholder="john@company.com"): they are examples, not contacts.
    raw = html.unescape(PLACEHOLDER.sub(" ", body))
    text = " ".join(p.text)
    emails, phones, socials, links = set(), set(), {}, []
    for m in EMAIL.findall(raw):
        e = clean_email(m)
        if e:
            emails.add(e)
    for user, dom in OBF.findall(text):
        dom = re.sub(r"\s*[\[\(\{]\s*dot\s*[\]\)\}]\s*", ".", dom, flags=re.I)
        e = clean_email(f"{user}@{dom}")
        if e:
            emails.add(e)
    for href, label in p.links:
        h = href.strip()
        low = h.lower()
        if low.startswith("mailto:"):
            addr = urllib.parse.unquote(h[7:].split("?")[0])
            for a in addr.split(","):
                e = clean_email(a)
                if e and EMAIL.fullmatch(e):
                    emails.add(e)
            continue
        if low.startswith("tel:"):
            ph = norm_phone(h[4:])
            if ph:
                phones.add(ph)
            continue
        absu = urllib.parse.urljoin(base, h).split("#")[0]
        for net, rx in SOCIAL.items():
            if rx.match(absu):
                sp = urllib.parse.urlsplit(absu)
                host = sp.netloc.lower()
                if net in ("linkedin", "facebook", "instagram", "youtube", "tiktok", "github", "threads") and not host.startswith("www.") and host.count(".") == 1:
                    host = "www." + host
                socials.setdefault(net, set()).add(f"https://{host}{sp.path}".rstrip("/"))
        links.append((absu, label.strip()[:80]))
    return {"emails": emails, "phones": phones, "socials": socials, "links": links, "title": p.title.strip()[:200]}


def same_site(a, b):
    ha, hb = (urllib.parse.urlsplit(x).hostname or "" for x in (a, b))
    strip = lambda h: h[4:] if h.startswith("www.") else h
    return strip(ha) == strip(hb)


def pick_contact_pages(links, start, limit):
    seen, out = set(), []
    for u, label in links:
        if not u.startswith(("http://", "https://")) or not same_site(u, start):
            continue
        path = urllib.parse.urlsplit(u).path or "/"
        if re.search(r"\.(pdf|jpg|png|zip|docx?|xlsx?)$", path, re.I):
            continue
        if CONTACT_HINT.search(path) or CONTACT_HINT.search(label or ""):
            key = path.rstrip("/").lower()
            if key and key not in seen:
                seen.add(key)
                out.append(u)
    # contact pages first, then about, then the rest
    rank = lambda u: 0 if re.search(r"contact|kontakt|impressum|imprint", u, re.I) else 1 if re.search(r"about|team", u, re.I) else 2
    return sorted(out, key=rank)[:limit]


def normalize_start(u):
    u = str(u or "").strip()
    if not u:
        return None
    if not re.match(r"^https?://", u, re.I):
        u = "https://" + u
    return u


__version__ = "1.0.0"
log = logging.getLogger("contact-finder-lite")
UA = f"contact-finder-lite/{__version__} (+https://github.com/tidybytetools/contact-finder-lite)"
MAX_BYTES = 5 * 1024 * 1024


class FetchError(Exception):
    pass


def get(url, timeout=20, retries=2):
    """GET a page. Retries busy answers (429, 5xx) and network errors with a growing wait."""
    last = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,*/*;q=0.5"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                ctype = r.headers.get("Content-Type", "")
                if ctype and "html" not in ctype and "text" not in ctype:
                    raise FetchError(f"not a web page ({ctype.split(';')[0]})")
                data = r.read(MAX_BYTES + 1)[:MAX_BYTES]
                return data.decode(r.headers.get_content_charset() or "utf-8", "replace"), r.geturl()
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code not in (429, 500, 502, 503, 504):
                raise FetchError(last) from None
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            if isinstance(e, FetchError):
                raise
            last = str(getattr(e, "reason", e))
        if attempt < retries:
            time.sleep(2 ** attempt)
    raise FetchError(f"could not load after {retries + 1} tries: {last}")


def robots_for(start, timeout=10):
    sp = urllib.parse.urlsplit(start)
    rp = urllib.robotparser.RobotFileParser()
    try:
        body, _ = get(f"{sp.scheme}://{sp.netloc}/robots.txt", timeout, retries=0)
        rp.parse(body.splitlines())
    except FetchError:
        rp.parse([])  # no robots.txt = allowed
    return rp


def scan(start, max_pages=4, delay=1.0, timeout=20):
    if "://" in str(start or "") and not str(start).lower().startswith(("http://", "https://")):
        raise ValueError("only http:// and https:// websites")
    start = normalize_start(start)
    if not start:
        raise ValueError("give a website, like example.com")
    sp = urllib.parse.urlsplit(start)
    if sp.scheme not in ("http", "https") or not sp.hostname:
        raise ValueError("only http:// and https:// websites")
    rp = robots_for(start)
    if not rp.can_fetch(UA, start):
        raise ValueError("robots.txt asks bots not to visit this site")
    body, final = get(start, timeout)
    first = parse(body, final)
    out = {"website": final, "title": first["title"], "emails": set(first["emails"]), "phones": set(first["phones"]),
           "socials": {k: set(v) for k, v in first["socials"].items()}, "pages_checked": [final], "skipped_by_robots": []}
    for u in pick_contact_pages(first["links"], final, max_pages - 1):
        if not rp.can_fetch(UA, u):
            out["skipped_by_robots"].append(u)
            continue
        time.sleep(delay)  # be polite: one page at a time, with a pause
        try:
            b, f = get(u, timeout)
        except FetchError as e:
            log.info("skip %s: %s", u, e)
            continue
        got = parse(b, f)
        out["emails"] |= got["emails"]
        out["phones"] |= got["phones"]
        for k, v in got["socials"].items():
            out["socials"].setdefault(k, set()).update(v)
        out["pages_checked"].append(f)
    out["emails"] = sorted(out["emails"])
    out["phones"] = sorted(out["phones"])
    out["socials"] = {k: sorted(v) for k, v in sorted(out["socials"].items())}
    return out


def main(argv=None):
    p = argparse.ArgumentParser(prog="contact-finder-lite", description="Find public emails, phone links and social pages on one website.")
    p.add_argument("website", help="a website, like example.com or https://example.com")
    p.add_argument("--max-pages", type=int, default=4, help="pages to check, home page included (1-6, default 4)")
    p.add_argument("--delay", type=float, default=1.0, help="seconds to wait between pages (default 1, minimum 0.5)")
    p.add_argument("--timeout", type=float, default=20, help="seconds to wait for each page (default 20)")
    p.add_argument("--json", action="store_true")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO if a.verbose else logging.WARNING, format="%(message)s")
    if not 1 <= a.max_pages <= 6:
        p.error("--max-pages must be 1 to 6")
    if a.delay < 0.5 or a.timeout <= 0:
        p.error("--delay must be 0.5 or more and --timeout above 0")
    try:
        r = scan(a.website, a.max_pages, a.delay, a.timeout)
    except (ValueError, FetchError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print(f"{r['website']}  ({len(r['pages_checked'])} pages checked)")
        print("emails:    " + (", ".join(r["emails"]) or "none found"))
        print("phones:    " + (", ".join(r["phones"]) or "none found"))
        for k, v in r["socials"].items():
            print(f"{k + ':':<11}" + ", ".join(v))
        if r["skipped_by_robots"]:
            print(f"skipped {len(r['skipped_by_robots'])} pages because of robots.txt")
    found = r["emails"] or r["phones"] or r["socials"]
    return 0 if found else 1


if __name__ == "__main__":
    sys.exit(main())
