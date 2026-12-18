"""Controlled HTTP fetch and extraction provider."""

import re
import time
from typing import Any, Dict
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup
from newspaper import Article, Config

from ...core.interfaces.providers.i_web_fetch_provider import IWebFetchProvider, WebContent
from ...core.results.result import Result
from ..url_safety import validate_public_destination


class HttpWebFetchProvider(IWebFetchProvider):
    """Fetch bounded public HTTP(S) resources and extract article text."""

    MAX_BYTES = 5 * 1024 * 1024
    MAX_REDIRECTS = 5
    OVERALL_TIMEOUT = 45.0

    def __init__(self, user_agent: str | None = None):
        self.user_agent = user_agent or (
            "Mozilla/5.0 (compatible; DiscoveryBot/1.0; +https://example.invalid)"
        )
        self.headers = {
            "User-Agent": self.user_agent,
            "Accept": "text/html,application/xhtml+xml,text/plain;q=0.9",
        }

    def validate_url(self, url: str) -> Result[bool]:
        try:
            validate_public_destination(url)
            return Result.success(True)
        except ValueError as exc:
            return Result.failure(str(exc), "unsafe_url" if "public" in str(exc).lower() or "port" in str(exc).lower() else "invalid_url")

    def fetch_url(self, url: str, timeout: int = 30) -> Result[WebContent]:
        started = time.monotonic()
        attempts = 0
        submitted_url = url

        while attempts < 2:
            attempts += 1
            remaining = self.OVERALL_TIMEOUT - (time.monotonic() - started)
            if remaining <= 0:
                return Result.failure("Article fetch exceeded the 45-second deadline", "timeout", True)

            try:
                current = validate_public_destination(url)
            except ValueError as exc:
                category = "unsafe_url" if "public" in str(exc).lower() else "invalid_url"
                return Result.failure(str(exc), category, False)

            try:
                with httpx.Client(
                    follow_redirects=False,
                    trust_env=False,
                    verify=True,
                    timeout=httpx.Timeout(10.0, read=min(20.0, remaining)),
                ) as client:
                    visited = set()
                    for _ in range(self.MAX_REDIRECTS + 1):
                        try:
                            current = validate_public_destination(current)
                        except ValueError as exc:
                            return Result.failure(str(exc), "unsafe_url", False)
                        if current in visited:
                            return Result.failure("Redirect loop detected", "unresolved_redirect", False)
                        visited.add(current)

                        response = client.send(
                            client.build_request("GET", current, headers=self.headers),
                            stream=True,
                        )

                        if response.status_code in (301, 302, 303, 307, 308):
                            location = response.headers.get("location")
                            if not location:
                                response.close()
                                return Result.failure("Redirect response has no destination", "unresolved_redirect", False)
                            response.close()
                            current = urljoin(str(response.url), location)
                            continue

                        if response.status_code == 429:
                            retry_after = response.headers.get("retry-after")
                            response.close()
                            if retry_after:
                                try:
                                    delay = float(retry_after)
                                    if delay > remaining:
                                        return Result.failure("Rate limited and Retry-After exceeds the remaining deadline", "rate_limited", False)
                                except ValueError:
                                    pass
                            return Result.failure("Too many requests; try this article again later", "rate_limited", True)
                        if response.status_code in (401, 403):
                            response.close()
                            return Result.failure("Publisher denied automated access", "access_denied", False)
                        if response.status_code == 404:
                            response.close()
                            return Result.failure("Article was not found", "not_found", False)
                        if response.status_code >= 500:
                            response.close()
                            if attempts == 1:
                                time.sleep(min(1.0, max(0.0, remaining - 1.0)))
                                break
                            return Result.failure(f"Publisher unavailable (HTTP {response.status_code})", "timeout" if response.status_code == 504 else "access_denied", True)
                        if not 200 <= response.status_code < 300:
                            response.close()
                            return Result.failure(f"HTTP request failed with status {response.status_code}", "access_denied", False)

                        data = bytearray()
                        try:
                            for chunk in response.iter_bytes():
                                data.extend(chunk)
                                if len(data) > self.MAX_BYTES:
                                    response.close()
                                    return Result.failure("Article response exceeded the 5 MiB limit", "unsupported_content", False)
                        finally:
                            response.close()

                        content_type = response.headers.get("content-type", "").split(";")[0].strip().lower()
                        if content_type and not any(item in content_type for item in ("text/html", "application/xhtml+xml", "text/plain")):
                            return Result.failure("Publisher returned unsupported content", "unsupported_content", False)

                        final_url = current
                        return self._extract(submitted_url, final_url, bytes(data), content_type)

                    if attempts == 1:
                        continue
                    return Result.failure("Too many redirects", "unresolved_redirect", False)

            except httpx.TimeoutException:
                if attempts == 1:
                    continue
                return Result.failure("Article request timed out", "timeout", True)
            except httpx.RequestError:
                if attempts == 1:
                    continue
                return Result.failure("Could not connect to the publisher", "timeout", True)

        return Result.failure("Could not complete the article request", "timeout", True)

    def _extract(self, submitted_url: str, final_url: str, data: bytes, content_type: str) -> Result[WebContent]:
        charset = "utf-8"
        text_bytes = data
        if "text/plain" in content_type:
            text = text_bytes.decode(charset, errors="replace").strip()
            title = urlsplit(final_url).path.rstrip("/").split("/")[-1] or final_url
            metadata = {"submitted_url": submitted_url, "final_url": final_url, "content_type": content_type}
        else:
            html = text_bytes.decode(charset, errors="replace")
            if not html.strip():
                return Result.failure("Downloaded page was empty", "low_quality", False)

            soup = BeautifulSoup(html, "html.parser")
            title_tag = soup.find("title")
            title = title_tag.get_text(" ", strip=True) if title_tag else ""
            canonical_tag = soup.find("link", rel=lambda value: value and "canonical" in value)
            canonical = canonical_tag.get("href") if canonical_tag else None

            text = ""
            try:
                article = Article(final_url, config=Config())
                article.set_html(html)
                article.parse()
                text = (article.text or "").strip()
            except Exception:
                text = ""

            if len(text) < 50:
                paragraphs = soup.find_all(["p", "article"])
                text = "\n\n".join(p.get_text(" ", strip=True) for p in paragraphs)
                text = re.sub(r"\s+", " ", text).strip()

            metadata = {
                "submitted_url": submitted_url,
                "final_url": final_url,
                "canonical_url_hint": canonical,
                "content_type": content_type,
            }

        if not text:
            return Result.failure("No article text could be extracted", "extraction_failed", False)
        if len(text) < 50:
            return Result.failure("Extracted content is too short and may not be an article", "low_quality", False)

        lowered = text.lower()
        challenge_markers = ("please enable javascript", "captcha", "cloudflare", "verify you are human")
        access_markers = ("sign in to continue", "log in to read", "subscribe to continue", "accept cookies")
        if any(marker in lowered for marker in challenge_markers):
            return Result.failure("Publisher presented a challenge page", "low_quality", False)
        if any(marker in lowered for marker in access_markers):
            return Result.failure("Publisher requires sign-in or subscription", "access_denied", False)

        return Result.success(WebContent(
            url=final_url,
            title=title or final_url,
            html=data.decode(charset, errors="replace"),
            text=text,
            metadata=metadata,
        ))

    def extract_main_content(self, html: str) -> Result[str]:
        if not html or not html.strip():
            return Result.failure("HTML content cannot be empty", "extraction_failed")
        soup = BeautifulSoup(html, "html.parser")
        paragraphs = soup.find_all(["p", "article"])
        text = re.sub(r"\s+", " ", "\n".join(p.get_text(" ", strip=True) for p in paragraphs)).strip()
        if len(text) < 50:
            return Result.failure("Extracted content is too short", "low_quality")
        return Result.success(text)
