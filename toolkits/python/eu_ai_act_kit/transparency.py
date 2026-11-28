"""EU AI Act Article 50: Interaction disclosures & machine-readable synthetic content provenance."""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Literal

ContentType = Literal["text", "image", "audio", "video", "multimodal"]
ManipulationType = Literal["generated", "manipulated", "deepfake"]


def _canonical_json(payload: Any) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _content_bytes(content: str | bytes) -> bytes:
    return content if isinstance(content, bytes) else content.encode("utf-8")


def build_interaction_disclosure(
    system_id: str,
    *,
    system_name: str | None = None,
    locale: str = "en",
) -> dict[str, str]:
    """Build an accessible Art. 50(1) & 50(5) first-interaction notice for chatbots/agents."""
    label = system_name or system_id
    notice = f"You are interacting with an AI system ({label}). Responses are AI-generated and may contain errors."
    return {
        "article": "50(1)",
        "system_id": system_id,
        "locale": locale,
        "notice": notice,
        "aria_label": f"AI disclosure: {notice}",
    }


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


def requires_public_interest_disclosure(
    *,
    human_reviewed: bool,
    editorial_owner: str | None,
) -> bool:
    """Art. 50(4) editorial-control check for AI-generated text on matters of public interest.

    Disclosure is required UNLESS the text underwent human review/editorial control AND a
    natural or legal person holds editorial responsibility.
    """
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
    return hmac.new(key, _canonical_json(body).encode("utf-8"), hashlib.sha256).hexdigest()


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
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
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
