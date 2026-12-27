
import ipaddress
import socket
from urllib.parse import urlsplit

import httpx
from bs4 import BeautifulSoup


MAX_RESPONSE_BYTES = 1_000_000  # 1 MB
MAX_CONTENT_LENGTH = 12_000
REQUEST_TIMEOUT = 10.0


def validate_website_url(url: str) -> None:
    """
    Validate the URL and reject private or local network destinations.
    """

    parsed_url = urlsplit(url)

    if parsed_url.scheme not in ("http", "https"):
        raise ValueError("Only HTTP and HTTPS websites are supported")

    hostname = parsed_url.hostname

    if not hostname or parsed_url.username or parsed_url.password:
        raise ValueError("Invalid website URL")

    try:
        addresses = socket.getaddrinfo(
            hostname,
            parsed_url.port or (443 if parsed_url.scheme == "https" else 80),
            type=socket.SOCK_STREAM
        )
    except socket.gaierror as exc:
        raise ValueError("Unable to resolve website hostname") from exc

    if not addresses:
        raise ValueError("Unable to resolve website hostname")

    for address in addresses:
        ip = ipaddress.ip_address(address[4][0])

        if not ip.is_global:
            raise ValueError("Private or local network destinations are not allowed")


def extract_website_content(url: str) -> dict:
    """
    Fetch a website and extract its title and readable text.

    Returns:
        {
            "website_title": str | None,
            "website_content": str
        }
    """

    validate_website_url(url)

    headers = {
        "User-Agent": "LeadPilot/1.0 (Website Enrichment)"
    }

    with httpx.Client(
        timeout=REQUEST_TIMEOUT,
        follow_redirects=False,
        trust_env=False,
        headers=headers
    ) as client:

        with client.stream("GET", url) as response:

            if 300 <= response.status_code < 400:
                raise ValueError("Website redirects are not supported")

            response.raise_for_status()

            content_type = response.headers.get("content-type", "")

            if "text/html" not in content_type.lower():
                raise ValueError("Website did not return HTML content")

            content_length = response.headers.get("content-length")

            if content_length and int(content_length) > MAX_RESPONSE_BYTES:
                raise ValueError("Website response exceeds the 1 MB limit")

            response_content = bytearray()

            for chunk in response.iter_bytes():
                response_content.extend(chunk)

                if len(response_content) > MAX_RESPONSE_BYTES:
                    raise ValueError("Website response exceeds the 1 MB limit")

    soup = BeautifulSoup(
        bytes(response_content),
        "html.parser"
    )

    # Extract page title
    title = None

    if soup.title and soup.title.string:
        title = soup.title.string.strip()

    # Extract meta description
    description = ""

    meta_description = soup.find(
        "meta",
        attrs={"name": "description"}
    )

    if meta_description:
        description = meta_description.get("content", "").strip()

    # Remove elements that do not contain useful page content
    for element in soup([
        "script",
        "style",
        "noscript",
        "svg",
        "nav",
        "footer",
        "header"
    ]):
        element.decompose()

    page_text = soup.get_text(
        separator=" ",
        strip=True
    )

    # Combine the description and extracted text
    extracted_content = " ".join(
        part for part in [description, page_text] if part
    )

    extracted_content = " ".join(extracted_content.split())

    extracted_content = extracted_content[:MAX_CONTENT_LENGTH]

    return {
        "website_title": title,
        "website_content": extracted_content
    }
