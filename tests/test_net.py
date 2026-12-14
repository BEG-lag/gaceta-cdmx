import ssl
from datetime import UTC, datetime, timedelta

from gaceta_cdmx.net import CERTS, base_context, issuer_urls


def test_bundled_intermediates_are_valid_for_a_while() -> None:
    pems = sorted(CERTS.glob("*.pem"))
    assert pems
    soon = datetime.now(UTC) + timedelta(days=90)
    for pem in pems:
        context = ssl.create_default_context(cafile=str(pem))
        (cert,) = [c for c in context.get_ca_certs() if c]
        not_after = datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=UTC)
        assert not_after > soon, f"{pem.name} expires {not_after:%Y-%m-%d}; refresh certs/"


def test_issuer_urls_reads_the_aia_extension() -> None:
    der = ssl.PEM_cert_to_DER_cert((CERTS / "letsencrypt-yr2.pem").read_text())
    assert issuer_urls(der) == ["http://yr.i.lencr.org/"]


def test_base_context_verifies() -> None:
    context = base_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname
