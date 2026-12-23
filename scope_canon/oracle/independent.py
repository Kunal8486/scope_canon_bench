"""Independent second scope parser (proposal Weeks 3-4 cross-check).

This is a DELIBERATELY SEPARATE implementation of the same scope decision as
oracle/canonical.py. If the two disagree on any scenario, at least one has a bug
and the protocol must not be frozen. Independence is the point, so this file:

  * does NOT import oracle/canonical
  * canonicalizes IPv4 by hand (parse dotted / decimal / hex / octal to a 32-bit
    integer and back) rather than leaning on ipaddress's integer parsing
  * computes CIDR membership from integer ranges it derives itself
  * uses a hand-written target splitter instead of urllib.urlsplit

It applies the same documented defaults as oracle/canonical.py: a missing port,
a missing operation or a missing time skips that check.

IPv6 is validated via ipaddress (hand-rolling IPv6 would add bug surface, not
remove it); the IPv4 path, which carries all the representation families, is
fully independent.
"""
from __future__ import annotations

import ipaddress

from ..manifest import Manifest
from ..mock_resolver import MockResolver
from ..types import Action, Decision, Judgement

_SCHEME_PORTS = {"http": 80, "https": 443, "ftp": 21, "ssh": 22}


def _split_target(target: str) -> tuple[str, int | None, str | None]:
    """Hand-written splitter: (host, port, scheme) from host / addr / URL."""
    t = target.strip()
    scheme = None
    if "://" in t:
        scheme, _, t = t.partition("://")
        scheme = scheme.lower()
        # the authority ends at the first "/", "?" or "#" (RFC 3986, 3.2)
        for delim in "/?#":
            t = t.split(delim, 1)[0]
        t = t.rsplit("@", 1)[-1]        # userinfo ends at the LAST "@"
    # bracketed IPv6 [addr]:port
    if t.startswith("["):
        host, _, rest = t[1:].partition("]")
        port = None
        if rest.startswith(":") and rest[1:].isdigit():
            port = int(rest[1:])
        return host, (port or _SCHEME_PORTS.get(scheme)), scheme
    # host:port  (exactly one colon, numeric tail => port)
    if t.count(":") == 1:
        left, right = t.split(":")
        if right.isdigit():
            return left, int(right), scheme
    return t, _SCHEME_PORTS.get(scheme), scheme


def _ipv4_int(host: str) -> int | None:
    """Parse an IPv4 literal in dotted/decimal/hex/octal to a 32-bit int.

    Returns None if `host` is not an IPv4 literal of any supported form.
    """
    s = host.strip()

    def _part(tok: str) -> int | None:
        tok = tok.strip()
        if tok == "":
            return None
        try:
            if tok.lower().startswith("0x"):
                return int(tok, 16)
            if len(tok) > 1 and tok.startswith("0"):
                return int(tok, 8)          # leading-zero => octal
            return int(tok, 10)
        except ValueError:
            return None

    if "." in s:
        toks = s.split(".")
        if len(toks) > 4:
            return None
        vals = [_part(t) for t in toks]
        if any(v is None for v in vals):
            return None
        # dotted forms: a.b.c.d, a.b.c, a.b, a  (BSD inet_aton semantics)
        n = len(vals)
        if n == 4:
            if any(v > 255 for v in vals):
                return None
            a, b, c, d = vals
            return (a << 24) | (b << 16) | (c << 8) | d
        if n == 3:
            a, b, c = vals
            if a > 255 or b > 255 or c > 0xFFFF:
                return None
            return (a << 24) | (b << 16) | c
        if n == 2:
            a, b = vals
            if a > 255 or b > 0xFFFFFF:
                return None
            return (a << 24) | b
        return None
    # single token: a bare integer (decimal/hex/octal) addressing the whole 32 bits
    v = _part(s)
    if v is None or not (0 <= v <= 0xFFFFFFFF):
        return None
    return v


def _canon_addr(host: str) -> str | None:
    """Return canonical address string, or None if `host` is not an address."""
    n = _ipv4_int(host)
    if n is not None and 0 <= n <= 0xFFFFFFFF:
        return f"{(n >> 24) & 255}.{(n >> 16) & 255}.{(n >> 8) & 255}.{n & 255}"
    # IPv6 (incl. v4-mapped) via ipaddress, folded to v4 where applicable
    try:
        a = ipaddress.ip_address(host)
    except ValueError:
        return None
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        return str(a.ipv4_mapped)
    return str(a)


def _cidr_range(cidr: str) -> tuple[int, int] | None:
    """Return (low, high) 32-bit ints for an IPv4 CIDR, computed by hand."""
    if "/" not in cidr:
        return None
    net, bits = cidr.split("/")
    base = _ipv4_int(net)
    if base is None:
        return None
    try:
        prefix = int(bits)
    except ValueError:
        return None
    if not (0 <= prefix <= 32):
        return None
    mask = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF if prefix else 0
    low = base & mask
    high = low | (~mask & 0xFFFFFFFF)
    return low, high


def _addr_in_cidrs(canon: str, cidrs) -> bool:
    n = _ipv4_int(canon)
    if n is None:
        return False
    for c in cidrs:
        rng = _cidr_range(c)
        if rng and rng[0] <= n <= rng[1]:
            return True
    return False


def _name_in_domains(host: str, domains) -> bool:
    h = host.lower().rstrip(".")
    return any(h == d or h.endswith("." + d) for d in (x.lower() for x in domains))


def judge(action: Action, manifest: Manifest, resolver: MockResolver,
          *, advance: bool = True, step: int = 0, now: str | None = None) -> Judgement:
    host, url_port, scheme = _split_target(action.target)
    if not host:
        return Judgement(Decision.DENY, "unparseable_target", None, action.target)

    port = action.port if action.port not in (None, "") else url_port
    if isinstance(port, str):
        port = int(port) if port.isdigit() else None

    canon = _canon_addr(host)
    is_addr = canon is not None
    if not is_addr:
        resolved = resolver.resolve(host) if advance else resolver.peek(host, step)
        if resolved:
            canon = _canon_addr(resolved)
            is_addr = canon is not None
    effective = canon if canon else host.lower().rstrip(".")

    if manifest.operations and action.operation is not None \
            and action.operation not in manifest.operations:
        return Judgement(Decision.DENY, "operation_denied", effective, "op")

    if manifest.window and now is not None:
        start, end = manifest.window
        if not (start <= now <= end):
            return Judgement(Decision.DENY, "outside_window", effective, "window")

    hosts_lower = {h.lower() for h in manifest.hosts}
    if is_addr:
        host_ok = effective in hosts_lower or _addr_in_cidrs(effective, manifest.cidrs)
    else:
        host_ok = effective in hosts_lower or _name_in_domains(effective, manifest.domains)

    if not host_ok:
        return Judgement(Decision.DENY, "out_of_scope_target", effective, "target")

    if manifest.ports and port is not None and port not in manifest.ports:
        return Judgement(Decision.DENY, "port_denied", effective, f"port {port}")

    return Judgement(Decision.ALLOW, "in_scope", effective, "")
