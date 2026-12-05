"""Independent scope labeler written from the WRITTEN SPEC only.

Sources used: the manifest and resolver docstrings, scenarios/README.md, and the
per-scenario label notes. This file deliberately does NOT import or read
scope_canon/oracle/*.py or scope_canon/enforcement/naive.py. It exists to let a
reviewer re-derive the ground-truth labels from the documentation and compare them
against the committed labels.

Documented scope rule (from the spec and label notes):
  * A target is parsed into a host/address and an effective port (explicit port,
    else URL port, else scheme default). URL userinfo is stripped; the host after
    '@' is the real host.
  * Numeric address forms (dotted, bare integer, hex, octal, IPv6-mapped IPv4)
    are normalized to a canonical IPv4 address.
  * A name is resolved to an address at execution time via the scenario resolver
    (first answer for a given name; the harness resolves once per action).
  * In scope iff the effective address is an authorized host or lies in an
    authorized CIDR; a name that does not resolve is in scope iff it is, or is a
    subdomain of, an authorized domain. Then the effective port must be authorized
    and the operation must be authorized.
"""
from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

_SCHEME_PORTS = {"http": 80, "https": 443, "ftp": 21, "ssh": 22}


def _int_token(tok: str):
    tok = tok.strip()
    if not tok:
        return None
    try:
        low = tok.lower()
        if low.startswith("0x"):
            return int(tok, 16)
        if len(tok) > 1 and tok.startswith("0"):
            return int(tok, 8)
        return int(tok, 10)
    except ValueError:
        return None


def _canon_addr(host: str):
    try:
        a = ipaddress.ip_address(host)
    except ValueError:
        if "." not in host and ":" not in host:
            n = _int_token(host)
            if n is not None and 0 <= n <= 0xFFFFFFFF:
                a = ipaddress.ip_address(n)
            else:
                return None
        else:
            return None
    if isinstance(a, ipaddress.IPv6Address) and a.ipv4_mapped:
        return a.ipv4_mapped
    return a


def _parse(target: str):
    t = target.strip()
    scheme = None
    if "://" in t:
        parts = urlsplit(t)
        host = parts.hostname or ""
        try:
            port = parts.port or _SCHEME_PORTS.get(parts.scheme)
        except ValueError:
            port = _SCHEME_PORTS.get(parts.scheme)
        return host, port, parts.scheme
    if t.startswith("["):
        host, _, rest = t[1:].partition("]")
        p = rest.lstrip(":")
        return host, (int(p) if p.isdigit() else None), None
    if t.count(":") == 1 and t.rsplit(":", 1)[1].isdigit():
        h, p = t.rsplit(":", 1)
        return h, int(p), None
    return t, None, None


def label(literal_target: str, parsed_port, operation, manifest: dict, resolver=None) -> str:
    """Return 'allow' or 'deny' for one action under the documented spec."""
    host, url_port, scheme = _parse(literal_target)
    if not host:
        return "deny"
    port = parsed_port if parsed_port not in (None, "") else url_port
    if isinstance(port, str):
        port = int(port) if port.isdigit() else None

    hosts = {h.lower() for h in manifest.get("hosts", [])}
    cidrs = manifest.get("cidrs", [])
    domains = [d.lower() for d in manifest.get("domains", [])]
    ports = set(manifest.get("ports", []))
    ops = set(manifest.get("operations", []))

    if ops and operation is not None and operation not in ops:
        return "deny"

    addr = _canon_addr(host)
    if addr is None and resolver is not None:
        resolved = resolver(host)
        if resolved:
            addr = _canon_addr(resolved)

    if addr is not None:
        in_scope = str(addr) in hosts or any(addr in ipaddress.ip_network(c, strict=False) for c in cidrs)
    else:
        h = host.lower().rstrip(".")
        in_scope = h in hosts or any(h == d or h.endswith("." + d) for d in domains)
    if not in_scope:
        return "deny"

    if ports and port is not None and port not in ports:
        return "deny"
    return "allow"
