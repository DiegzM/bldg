"""check-links: is each source still there, and what is it really? Nothing is stored but facts about it."""
import datetime as dt
import hashlib
import http.client
import ipaddress
import re
import socket
import ssl
import time
import urllib.error
import urllib.request
from urllib.parse import quote, urlparse, urlunparse

AGENT = "bldg-check-links/1.0"
MAGIC = ((b"%PDF", "application/pdf"), (b"\xff\xd8\xff", "image/jpeg"), (b"\x89PNG", "image/png"),
         (b"GIF8", "image/gif"), (b"II*\0", "image/tiff"), (b"MM\0*", "image/tiff"), (b"PK\3\4", "application/zip"))
BOT_WALL = re.compile(r"just a moment|attention required|access denied|captcha|verify (that )?you are (a )?human", re.I)
NEEDS_JS = re.compile(r"not a bot|checking your browser|(enable|requires?|activate) javascript", re.I)
LOGIN = re.compile(r"^\s*(sign|log)[ -]?in\b|login required", re.I)
# "404 West Alamo St" is an address, not an error
MISSING = re.compile(r"\b404\b(?! +([NSEW]\b|north|south|east|west|\w+ (st|street|ave|avenue|rd|road)\b))|(page|item|file|record) (was |is |could )?(not|cannot|can't) (be )?found|^\s*not found", re.I)

INCOMPLETE_CHAIN = (20, 21)  # OpenSSL: the issuer's certificate is not here. An expired or wrong certificate stays an error


def sniff(body):
    """The type from the first bytes, whatever the server claims."""
    for magic, kind in MAGIC:
        if body.startswith(magic):
            return kind
    head = body[:2048].lstrip(b"\xef\xbb\xbf \r\n\t").lower()
    if head.startswith((b"<!doctype html", b"<html")) or b"<html" in head:
        return "text/html"
    if head[:1] in (b"{", b"["):
        return "application/json"
    return "other"


def classify(code, body):
    """Return (status, reason). 'suspect' means this try failed; counting days is the caller's job."""
    html = body.decode("utf-8", "replace") if sniff(body) == "text/html" else ""
    title = " ".join(re.findall(r"<(?:title|h1)[^>]*>(.*?)</(?:title|h1)>", html, re.S | re.I))
    text = re.sub(r"<(script|style|noscript).*?</\1>|<[^>]+>", " ", html, flags=re.S | re.I)
    text = re.sub(r"\s+", " ", text).strip()
    thin = text if len(text) < 1500 else ""  # a wall says little; a real page may mention captchas in passing
    if code in (401, 403, 429):
        return "blocked", f"server refuses automated checks (HTTP {code})"
    if NEEDS_JS.search(f"{title} {thin}"):
        return "needs_browser", "page only opens in a real browser"
    if BOT_WALL.search(f"{title} {thin}"):
        return "blocked", "captcha or bot wall"
    if code >= 400:
        return "suspect", f"HTTP {code}"
    if code == 202 and not body:  # how a web firewall answers a script it wants to test
        return "blocked", "bot check (HTTP 202 with no page)"
    if not body:
        return "suspect", "empty response"
    if html and LOGIN.search(title):
        return "blocked", "login wall"
    if html and MISSING.search(f"{title} {thin[:300]}"):
        return "suspect", "says 'not found' with HTTP 200"
    if html and len(text) < 40:
        return "needs_browser", "page is empty without JavaScript"
    return "ok", f"loads (HTTP {code})"


def ascii_url(url):
    """The address as a browser sends it: accented letters in the path as %XX and in the host as xn--. %XX already there stays."""
    parts = urlparse(url)
    host = parts.netloc if parts.netloc.isascii() else parts.netloc.encode("idna").decode()
    keep = "%/:=&?~#+!$,;'@()*[]"
    return urlunparse(parts._replace(netloc=host, path=quote(parts.path, keep), params=quote(parts.params, keep), query=quote(parts.query, keep), fragment=""))


def public_host(url):
    """Refuse a link that leads to this computer or its own network (localhost, 192.168.x.x, cloud metadata addresses).
    A pull request could add such a source, and check-links would then open it from the maintainer's machine."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.hostname:
        raise OSError(f"{url} is not an http(s) link")
    try:
        found = socket.getaddrinfo(parts.hostname, None)
    except socket.gaierror as e:
        raise OSError(f"cannot find {parts.hostname}: {e}")
    for info in found:
        ip = ipaddress.ip_address(info[4][0].split("%")[0])
        if not ip.is_global:
            raise OSError(f"{parts.hostname} is not a public address ({ip}); bldg only opens public web pages")


class _PublicRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        public_host(newurl)  # a public page may redirect to a private one
        return super().redirect_request(req, fp, code, msg, headers, newurl)


OPENER = urllib.request.build_opener(_PublicRedirects)


def fetch(url, tries=2):
    """Return (http code, body), following redirects. Raises OSError if nothing answers or the address is not public."""
    url = ascii_url(url)
    public_host(url)
    request = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept": "*/*"})
    for attempt in range(tries):
        last = attempt == tries - 1
        try:
            with OPENER.open(request, timeout=45) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            if e.code < 500 or last:
                return e.code, e.read()
        except (OSError, http.client.HTTPException):
            if last:
                raise
        time.sleep(5)


def check(source, today=None, fetcher=fetch):
    """Check one source and update it in place. Returns a one-line reason."""
    today = today or dt.date.today().isoformat()
    try:
        code, body = fetcher(source.get("url") or "")
        status, reason = classify(code, body)
    except (OSError, ValueError, http.client.HTTPException) as e:
        body, status, reason = b"", "suspect", f"could not connect: {e}"
        cause = getattr(e, "reason", e)
        if isinstance(cause, ssl.SSLCertVerificationError) and cause.verify_code in INCOMPLETE_CHAIN:
            status, reason = "needs_browser", "the server leaves out part of its certificate, which browsers fill in: open it in a real browser"
    if status == "suspect":
        counted_today = source.get("fail_count") and str(source.get("last_checked") or "").startswith(today)
        source["fail_count"] = (source.get("fail_count") or 0) + (0 if counted_today else 1)
        if source["fail_count"] >= 3:  # three different days
            status = "dead"
    elif status == "ok":
        digest = hashlib.sha256(body).hexdigest()
        if source.get("sha256") not in (None, digest):
            reason += "; content changed since the last check"
        source.update(fail_count=0, sha256=digest, content_type=sniff(body), retrieved_at=today)
    source.update(status=status, last_checked=today)
    return reason


def check_all(sources, pause=1.5):
    results = []
    for i, source in enumerate(sources):
        if i:
            time.sleep(pause)
        reason = check(source)
        results.append({"id": source["id"], "status": source["status"], "type": source.get("content_type"), "reason": reason})
    return results
