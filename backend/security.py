import hashlib
import hmac
import ipaddress
import secrets
import socket
from urllib.parse import urlsplit

import httpx


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    result = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return salt + ":" + result


def verify_password(password: str, encoded: str) -> bool:
    salt, expected = encoded.split(":", 1)
    actual = hashlib.scrypt(password.encode(), salt=salt.encode(), n=16384, r=8, p=1).hex()
    return hmac.compare_digest(actual, expected)


def public_target(url: str):
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Yalnızca kimlik bilgisi içermeyen HTTP/HTTPS adresleri kabul edilir.")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port not in (80, 443):
        raise ValueError("Yalnızca 80/443 portları kullanılabilir.")
    addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
    ips = list(dict.fromkeys(a[4][0] for a in addresses))
    if not ips or any(not ipaddress.ip_address(ip).is_global for ip in ips):
        raise ValueError("Özel, yerel ve ayrılmış ağ adreslerine erişim engellendi.")
    return parsed, ips[0]


def safe_fetch(url: str, max_bytes=1_500_000):
    """Pin resolved IP; TLS SNI/Host retained. Redirects revalidate every hop.

    Trust no proxy environment: it could bypass IP pinning. Never return secrets.
    """
    for _ in range(4):
        parsed, ip = public_target(url)
        host = parsed.hostname
        address = f"[{ip}]" if ":" in ip else ip
        pinned = parsed._replace(netloc=address).geturl()
        with httpx.Client(timeout=httpx.Timeout(12, connect=5), follow_redirects=False, trust_env=False) as client:
            with client.stream(
                "GET",
                pinned,
                headers={"Host": host, "User-Agent": "AILeadHunter/0.1 (public website audit)", "Accept": "text/html,application/xhtml+xml"},
                extensions={"sni_hostname": host},
            ) as response:
                if response.status_code in (301, 302, 303, 307, 308):
                    from urllib.parse import urljoin

                    url = urljoin(url, response.headers.get("location", ""))
                    continue
                response.raise_for_status()
                kind = response.headers.get("content-type", "")
                if "text/html" not in kind and "application/xhtml+xml" not in kind:
                    raise ValueError("Kaynak HTML değil; indirme durduruldu.")
                data = bytearray()
                for chunk in response.iter_bytes():
                    data.extend(chunk)
                    if len(data) > max_bytes:
                        raise ValueError("Sayfa boyutu sınırı aşıldı.")
                return bytes(data).decode("utf-8", errors="replace"), dict(response.headers), url
    raise ValueError("Yönlendirme sınırı aşıldı.")
