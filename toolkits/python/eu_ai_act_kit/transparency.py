"""EU AI Act Article 50: Localized disclosures, ASGI/WSGI middleware & synthetic content provenance."""

from __future__ import annotations

import hashlib
import hmac
import html
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Awaitable, Callable, Iterable, Literal

from .logging import canonical_json

ContentType = Literal["text", "image", "audio", "video", "multimodal"]
ManipulationType = Literal["generated", "manipulated", "deepfake"]

_INTERACTION_TEMPLATES: dict[str, str] = {
    "en": "You are interacting with an AI system ({label}). Responses are AI-generated and may contain errors.",
    "de": "Sie interagieren mit einem KI-System ({label}). Antworten werden KI-generiert und können Fehler enthalten.",
    "fr": "Vous interagissez avec un système d'IA ({label}). Les réponses sont générées par l'IA et peuvent contenir des erreurs.",
    "es": "Está interactuando con un sistema de IA ({label}). Las respuestas son generadas por IA y pueden contener errores.",
    "it": "Stai interagendo con un sistema di IA ({label}). Le risposte sono generate dall'IA e possono contenere errori.",
    "nl": "U communiceert met een AI-systeem ({label}). Antwoorden worden door AI gegenereerd en kunnen fouten bevatten.",
    "pl": "Korzystasz z systemu AI ({label}). Odpowiedzi są generowane przez AI i mogą zawierać błędy.",
    "pt": "Está a interagir com um sistema de IA ({label}). As respostas são geradas por IA e podem conter erros.",
    "hr": "Komunicirate s AI sustavom ({label}). Odgovore generira umjetna inteligencija i mogu sadržavati pogreške.",
}


def _content_bytes(content: str | bytes) -> bytes:
    return content if isinstance(content, bytes) else content.encode("utf-8")


def build_interaction_disclosure(
    system_id: str,
    *,
    system_name: str | None = None,
    locale: str = "en",
    custom_template: str | None = None,
) -> dict[str, str]:
    """Build an accessible, localized Art. 50(1) & 50(5) first-interaction notice."""
    label = system_name or system_id
    lang = locale.lower().split("-")[0].split("_")[0]
    template = custom_template or _INTERACTION_TEMPLATES.get(lang, _INTERACTION_TEMPLATES["en"])
    resolved_locale = lang if lang in _INTERACTION_TEMPLATES else "en"
    notice = template.format(label=label)
    return {
        "article": "50(1)",
        "system_id": system_id,
        "locale": resolved_locale if custom_template is None else locale,
        "notice": notice,
        "aria_label": f"AI disclosure: {notice}",
    }


def render_html_disclosure_banner(
    system_id: str,
    *,
    system_name: str | None = None,
    locale: str = "en",
) -> str:
    """Render an accessible Art. 50(1)/(5) HTML banner safe against XSS."""
    disclosure = build_interaction_disclosure(system_id, system_name=system_name, locale=locale)
    escaped_notice = html.escape(disclosure["notice"])
    escaped_aria = html.escape(disclosure["aria_label"], quote=True)
    escaped_id = html.escape(system_id, quote=True)
    return (
        f'<aside class="eu-ai-act-disclosure" role="note" aria-label="{escaped_aria}" '
        f'data-ai-system-id="{escaped_id}" data-eu-ai-act-article="50(1)">'
        f"{escaped_notice}</aside>"
    )


def build_disclosure_headers(
    system_id: str,
    *,
    article: str = "50(1)",
    notice: str | None = None,
    version_fingerprint: str | None = None,
) -> dict[str, str]:
    """Return standard HTTP headers exposing Art. 50 AI interaction/generation metadata."""
    headers = {
        "X-AI-Generated": "true",
        "X-AI-System-Id": system_id,
        "X-EU-AI-Act-Article": article,
        "X-AI-Disclosure": notice or f"AI-generated output from {system_id}",
    }
    if version_fingerprint:
        headers["X-AI-Version-Fingerprint"] = version_fingerprint
    return headers


class AITransparencyASGIMiddleware:
    """Zero-dependency ASGI middleware (FastAPI / Starlette / Litestar) injecting Art. 50 headers."""

    def __init__(
        self,
        app: Callable[..., Awaitable[Any]],
        *,
        system_id: str,
        article: str = "50(1)",
        notice: str | None = None,
        version_fingerprint: str | None = None,
        path_prefixes: Iterable[str] = ("/",),
    ) -> None:
        self.app = app
        self.path_prefixes = tuple(path_prefixes)
        self._header_pairs = [
            (k.lower().encode("latin-1"), v.encode("latin-1"))
            for k, v in build_disclosure_headers(
                system_id,
                article=article,
                notice=notice,
                version_fingerprint=version_fingerprint,
            ).items()
        ]

    async def __call__(self, scope: dict[str, Any], receive: Any, send: Any) -> None:
        if scope.get("type") != "http" or not str(scope.get("path", "")).startswith(self.path_prefixes):
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message: dict[str, Any]) -> None:
            if message.get("type") == "http.response.start":
                headers = list(message.get("headers", []))
                existing = {k.lower() for k, _ in headers}
                for key, val in self._header_pairs:
                    if key not in existing:
                        headers.append((key, val))
                message = {**message, "headers": headers}
            await send(message)

        await self.app(scope, receive, send_with_headers)


class AITransparencyWSGIMiddleware:
    """Zero-dependency WSGI middleware (Flask / Django) injecting Art. 50 headers."""

    def __init__(
        self,
        app: Callable[..., Any],
        *,
        system_id: str,
        article: str = "50(1)",
        notice: str | None = None,
        version_fingerprint: str | None = None,
        path_prefixes: Iterable[str] = ("/",),
    ) -> None:
        self.app = app
        self.path_prefixes = tuple(path_prefixes)
        self._headers = build_disclosure_headers(
            system_id,
            article=article,
            notice=notice,
            version_fingerprint=version_fingerprint,
        )

    def __call__(self, environ: dict[str, Any], start_response: Callable[..., Any]) -> Any:
        path = str(environ.get("PATH_INFO", ""))
        if not path.startswith(self.path_prefixes):
            return self.app(environ, start_response)

        def wrapped_start_response(status: str, headers: list[tuple[str, str]], exc_info: Any = None) -> Any:
            existing = {k.lower() for k, _ in headers}
            augmented = list(headers)
            for k, v in self._headers.items():
                if k.lower() not in existing:
                    augmented.append((k, v))
            return start_response(status, augmented, exc_info)

        return self.app(environ, wrapped_start_response)


def requires_public_interest_disclosure(
    *,
    human_reviewed: bool,
    editorial_owner: str | None,
) -> bool:
    """Art. 50(4) editorial-control check for AI-generated text on matters of public interest."""
    return not (human_reviewed and bool(editorial_owner and editorial_owner.strip()))


@dataclass(frozen=True)
class ContentProvenance:
    ai_generated: bool
    content_type: ContentType
    manipulation_type: ManipulationType
    system_id: str
    model_id: str
    version_fingerprint: str | None
    generated_at_utc: str
    content_sha256: str
    human_reviewed: bool
    editorial_owner: str | None
    disclosure_notice: str
    signature_hmac_sha256: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sign_provenance_body(body: dict[str, Any], secret_key: str | bytes) -> str:
    key = secret_key if isinstance(secret_key, bytes) else secret_key.encode("utf-8")
    return hmac.new(key, canonical_json(body).encode("utf-8"), hashlib.sha256).hexdigest()


def tag_synthetic_content(
    content: str | bytes,
    *,
    content_type: ContentType,
    system_id: str,
    model_id: str,
    manipulation_type: ManipulationType = "generated",
    version_fingerprint: str | None = None,
    human_reviewed: bool = False,
    editorial_owner: str | None = None,
    disclosure_notice: str | None = None,
    signing_secret: str | bytes | None = None,
) -> ContentProvenance:
    """Create a machine-readable Art. 50(2)/(4) provenance record for synthetic content."""
    digest = hashlib.sha256(_content_bytes(content)).hexdigest()
    notice = disclosure_notice or (
        f"This {content_type} content was artificially {manipulation_type} by AI system '{system_id}'."
    )
    body: dict[str, Any] = {
        "ai_generated": True,
        "content_type": content_type,
        "manipulation_type": manipulation_type,
        "system_id": system_id,
        "model_id": model_id,
        "version_fingerprint": version_fingerprint,
        "generated_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "content_sha256": digest,
        "human_reviewed": human_reviewed,
        "editorial_owner": editorial_owner,
        "disclosure_notice": notice,
    }
    signature = _sign_provenance_body(body, signing_secret) if signing_secret is not None else None
    return ContentProvenance(**body, signature_hmac_sha256=signature)


def verify_content_provenance(
    content: str | bytes,
    provenance: ContentProvenance,
    *,
    signing_secret: str | bytes | None = None,
) -> bool:
    """Verify content hash and (when provided) HMAC signature of a provenance record."""
    actual_digest = hashlib.sha256(_content_bytes(content)).hexdigest()
    if not hmac.compare_digest(actual_digest, provenance.content_sha256):
        return False

    if signing_secret is not None:
        if not provenance.signature_hmac_sha256:
            return False
        body = {k: v for k, v in provenance.to_dict().items() if k != "signature_hmac_sha256"}
        expected_sig = _sign_provenance_body(body, signing_secret)
        return hmac.compare_digest(expected_sig, provenance.signature_hmac_sha256)

    return True
