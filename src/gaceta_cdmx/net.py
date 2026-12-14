"""TLS for data.consejeria.cdmx.gob.mx, without ever turning verification off.

The Consejería server sends its leaf certificate with the wrong intermediate, so
clients that do not fetch missing intermediates on their own (Python, curl on
Linux) fail with "unable to get local issuer certificate". Browsers and macOS
fix this through the certificate's Authority Information Access (AIA) URL.

We do the same: the CA bundle is certifi's plus the intermediates shipped in
``certs/``; if the handshake still fails, we read the leaf certificate, download
its issuers from the AIA "CA Issuers" URLs (up the chain) and retry. The downloaded intermediate
must itself chain to a trusted root, so this never trusts anything new.
"""

from __future__ import annotations

import socket
import ssl
from functools import cache
from pathlib import Path

import certifi
import httpx

CERTS = Path(__file__).with_name("certs")


def base_context() -> ssl.SSLContext:
    context = ssl.create_default_context(cafile=certifi.where())
    for pem in sorted(CERTS.glob("*.pem")):
        context.load_verify_locations(cafile=str(pem))
    return context


def leaf_certificate(host: str, port: int = 443, timeout: float = 15.0) -> bytes:
    """DER of the server certificate, read without validating it (only to find its issuer)."""
    unverified = ssl.create_default_context()
    unverified.check_hostname = False
    unverified.verify_mode = ssl.CERT_NONE
    with (
        socket.create_connection((host, port), timeout=timeout) as raw,
        unverified.wrap_socket(raw, server_hostname=host) as tls,
    ):
        der = tls.getpeercert(binary_form=True)
    if not der:
        raise ssl.SSLError(f"{host} sent no certificate")
    return der


def issuer_urls(der: bytes) -> list[str]:
    """CA Issuers URLs inside a DER certificate (AIA extension, OID 1.3.6.1.5.5.7.48.2)."""
    marker = b"\x06\x08\x2b\x06\x01\x05\x05\x07\x30\x02"
    urls = []
    start = 0
    while (at := der.find(marker, start)) >= 0:
        # [marker][0x86 tag][length][url bytes]
        tag_at = at + len(marker)
        if tag_at + 2 <= len(der) and der[tag_at] == 0x86:
            length = der[tag_at + 1]
            url = der[tag_at + 2 : tag_at + 2 + length]
            if url.startswith(b"http"):
                urls.append(url.decode("ascii"))
        start = tag_at
    return urls


@cache
def context_for(host: str) -> ssl.SSLContext:
    """A verifying SSL context that can complete ``host``'s certificate chain."""
    context = base_context()
    try:
        with (
            socket.create_connection((host, 443), timeout=15) as raw,
            context.wrap_socket(raw, server_hostname=host),
        ):
            return context
    except ssl.SSLCertVerificationError:
        pass
    # Walk up the chain through the AIA URLs (leaf -> intermediate -> cross-signed root).
    der = leaf_certificate(host)
    for _ in range(4):
        urls = issuer_urls(der)
        if not urls:
            break
        response = httpx.get(urls[0], timeout=20, follow_redirects=True)
        response.raise_for_status()
        body = response.content
        if body.startswith(b"-----BEGIN"):
            der = ssl.PEM_cert_to_DER_cert(body.decode("ascii"))
        else:
            der = body
        context.load_verify_locations(cadata=ssl.DER_cert_to_PEM_cert(der))
    return context
