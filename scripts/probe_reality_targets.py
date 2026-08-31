#!/usr/bin/env python3
"""Read-only REALITY target probe for DNS, TLS 1.3, h2, redirects, and latency."""

from __future__ import annotations

import argparse
import ipaddress
import json
import shutil
import socket
import ssl
import statistics
import subprocess
import sys
import time
from dataclasses import asdict, dataclass, field
from typing import List, Optional, Tuple
from urllib.parse import urlparse


@dataclass
class ProbeResult:
    host: str
    port: int
    addresses: List[str] = field(default_factory=list)
    addresses_global: bool = False
    attempts: int = 0
    successful_attempts: int = 0
    tls_version: Optional[str] = None
    alpn: Optional[str] = None
    median_ms: Optional[float] = None
    http_status: Optional[int] = None
    redirect: Optional[str] = None
    cross_host_redirect: bool = False
    xray_ping: str = "not-run"
    post_quantum: str = "unknown"
    verdict: str = "FAIL"
    errors: List[str] = field(default_factory=list)


def parse_endpoint(value: str, default_port: int) -> Tuple[str, int]:
    value = value.strip()
    if not value:
        raise ValueError("empty target")
    if value.startswith("[") and "]:" in value:
        host, port = value[1:].split("]:", 1)
        parsed_port = int(port)
        if not 1 <= parsed_port <= 65535:
            raise ValueError("port must be between 1 and 65535")
        return normalize_host(host), parsed_port
    if value.count(":") == 1:
        host, possible_port = value.rsplit(":", 1)
        if possible_port.isdigit():
            parsed_port = int(possible_port)
            if not 1 <= parsed_port <= 65535:
                raise ValueError("port must be between 1 and 65535")
            return normalize_host(host), parsed_port
    return normalize_host(value), default_port


def normalize_host(value: str) -> str:
    host = value.strip().rstrip(".")
    if not host:
        raise ValueError("empty hostname")
    try:
        ipaddress.ip_address(host.split("%", 1)[0])
    except ValueError:
        try:
            host = host.encode("idna").decode("ascii").lower()
        except UnicodeError as exc:
            raise ValueError(f"invalid hostname: {exc}") from exc
        if any(not label for label in host.split(".")):
            raise ValueError("invalid hostname")
        return host
    raise ValueError("target must be a hostname, not an IP address")


def resolve(host: str, port: int) -> List[str]:
    infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    return sorted({item[4][0] for item in infos})


def globally_routable(addresses: List[str]) -> bool:
    if not addresses:
        return False
    try:
        return all(
            ipaddress.ip_address(address.split("%", 1)[0]).is_global
            for address in addresses
        )
    except ValueError:
        return False


def tls_attempt(host: str, port: int, timeout: float) -> Tuple[float, str, Optional[str]]:
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.set_alpn_protocols(["h2", "http/1.1"])
    started = time.monotonic()
    with socket.create_connection((host, port), timeout=timeout) as raw:
        raw.settimeout(timeout)
        with context.wrap_socket(raw, server_hostname=host) as tls:
            elapsed = (time.monotonic() - started) * 1000
            return elapsed, tls.version() or "unknown", tls.selected_alpn_protocol()


def http_redirect(
    host: str, port: int, timeout: float
) -> Tuple[Optional[int], Optional[str], bool]:
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.set_alpn_protocols(["http/1.1"])
    request = (
        f"GET / HTTP/1.1\r\nHost: {host}\r\n"
        "User-Agent: reality-target-probe/1\r\n"
        "Accept: */*\r\nRange: bytes=0-0\r\nConnection: close\r\n\r\n"
    ).encode("ascii")
    data = bytearray()
    with socket.create_connection((host, port), timeout=timeout) as raw:
        raw.settimeout(timeout)
        with context.wrap_socket(raw, server_hostname=host) as tls:
            tls.sendall(request)
            while len(data) < 65536 and b"\r\n\r\n" not in data:
                chunk = tls.recv(4096)
                if not chunk:
                    break
                data.extend(chunk)
    header = bytes(data).split(b"\r\n\r\n", 1)[0].decode("iso-8859-1", "replace")
    lines = header.split("\r\n")
    status = None
    if lines:
        parts = lines[0].split()
        if len(parts) >= 2 and parts[1].isdigit():
            status = int(parts[1])
    location = None
    for line in lines[1:]:
        if line.lower().startswith("location:"):
            location = line.split(":", 1)[1].strip()
            break
    parsed = urlparse(location) if location else None
    cross_host = bool(parsed and parsed.hostname and parsed.hostname.lower() != host.lower())
    return status, location, cross_host


def find_xray(explicit: Optional[str]) -> Optional[str]:
    if explicit:
        return explicit
    for candidate in (shutil.which("xray"), "/usr/local/bin/xray", "/usr/bin/xray"):
        if candidate and shutil.which(candidate):
            return candidate
    return None


def xray_probe(
    binary: Optional[str], host: str, port: int, timeout: float
) -> Tuple[str, str]:
    if not binary:
        return "not-found", "unknown"
    endpoint = host if port == 443 else f"{host}:{port}"
    try:
        completed = subprocess.run(
            [binary, "tls", "ping", endpoint],
            check=False,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            timeout=max(timeout * 3, 10),
        )
    except (OSError, subprocess.TimeoutExpired):
        return "error", "unknown"
    output = completed.stdout.lower()
    pq = "yes" if "x25519mlkem768" in output else "not-reported"
    return ("pass" if completed.returncode == 0 else "fail"), pq


def probe(
    host: str, port: int, attempts: int, timeout: float, xray: Optional[str]
) -> ProbeResult:
    result = ProbeResult(host=host, port=port)
    result.attempts = attempts
    try:
        result.addresses = resolve(host, port)
        result.addresses_global = globally_routable(result.addresses)
        if not result.addresses_global:
            result.errors.append(
                "DNS: resolved address is not globally routable; possible private or Fake-IP DNS"
            )
    except (OSError, OverflowError, socket.gaierror) as exc:
        result.errors.append(f"DNS: {exc}")
        return result

    timings: List[float] = []
    versions: List[str] = []
    alpns: List[Optional[str]] = []
    for _ in range(attempts):
        try:
            elapsed, version, alpn = tls_attempt(host, port, timeout)
            timings.append(elapsed)
            versions.append(version)
            alpns.append(alpn)
        except (OSError, ssl.SSLError) as exc:
            result.errors.append(f"TLS: {exc}")

    if timings:
        result.successful_attempts = len(timings)
        result.median_ms = round(statistics.median(timings), 1)
        result.tls_version = versions[-1]
        result.alpn = alpns[-1]

    stable_tls = (
        len(timings) == attempts
        and all(version == "TLSv1.3" for version in versions)
        and all(alpn == "h2" for alpn in alpns)
    )
    if timings and not stable_tls:
        result.errors.append("TLS: repeated probes did not consistently negotiate TLSv1.3 with h2")

    try:
        result.http_status, result.redirect, result.cross_host_redirect = http_redirect(
            host, port, timeout
        )
    except (OSError, ssl.SSLError) as exc:
        result.errors.append(f"HTTP: {exc}")

    result.xray_ping, result.post_quantum = xray_probe(xray, host, port, timeout)

    mandatory = (
        bool(result.addresses)
        and result.addresses_global
        and stable_tls
        and result.http_status is not None
        and not result.cross_host_redirect
        and result.xray_ping not in {"fail", "error"}
    )
    if mandatory:
        result.verdict = "PASS" if result.xray_ping == "pass" else "PRECHECK"
    else:
        result.verdict = "FAIL"
    return result


def markdown(results: List[ProbeResult]) -> str:
    rows = [
        "| Candidate | Result | DNS | TLS | ALPN | Attempts | Median | Redirect | Xray ping | PQ |",
        "|---|---|---|---|---|---:|---:|---|---|---|",
    ]
    for item in results:
        endpoint = item.host if item.port == 443 else f"{item.host}:{item.port}"
        if item.cross_host_redirect:
            redirect = "cross-host"
        elif item.http_status is None:
            redirect = "unknown"
        else:
            redirect = item.redirect or "none"
        if len(redirect) > 40:
            redirect = redirect[:37] + "..."
        median = f"{item.median_ms:.1f} ms" if item.median_ms is not None else "-"
        rows.append(
            f"| {endpoint} | {item.verdict} | {'global' if item.addresses_global else 'invalid'} | "
            f"{item.tls_version or '-'} | {item.alpn or '-'} | "
            f"{item.successful_attempts}/{item.attempts} | {median} | {redirect} | {item.xray_ping} | "
            f"{item.post_quantum} |"
        )
    return "\n".join(rows)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Read-only probe of bounded REALITY target candidates."
    )
    parser.add_argument(
        "targets",
        nargs="*",
        default=["www.intel.com"],
        help="Hostnames or host:port values; defaults to www.intel.com",
    )
    parser.add_argument("--port", type=int, default=443, help="Default port")
    parser.add_argument("--attempts", type=int, default=3, help="TLS attempts per target")
    parser.add_argument("--timeout", type=float, default=5.0, help="Per-operation timeout")
    parser.add_argument("--xray", help="Explicit Xray binary path")
    parser.add_argument("--json", action="store_true", help="Emit JSON instead of Markdown")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if not 1 <= args.port <= 65535:
        raise SystemExit("--port must be between 1 and 65535")
    if not 1 <= args.attempts <= 10:
        raise SystemExit("--attempts must be between 1 and 10")
    xray = find_xray(args.xray)
    results: List[ProbeResult] = []
    for value in args.targets:
        try:
            host, port = parse_endpoint(value, args.port)
        except (TypeError, ValueError) as exc:
            results.append(ProbeResult(host=value, port=args.port, errors=[str(exc)]))
            continue
        results.append(probe(host, port, args.attempts, args.timeout, xray))

    if args.json:
        print(json.dumps([asdict(item) for item in results], indent=2, ensure_ascii=False))
    else:
        print(markdown(results))
        for item in results:
            if item.errors:
                print(f"\n{item.host}: " + "; ".join(item.errors), file=sys.stderr)
    return 0 if any(item.verdict in {"PASS", "PRECHECK"} for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
