/**
 * EU AI Act Article 50: Interaction disclosures & machine-readable synthetic content provenance.
 */
import { createHash, createHmac, timingSafeEqual } from "node:crypto";
import { canonicalJson } from "./logging.ts";

export type ContentType = "text" | "image" | "audio" | "video" | "multimodal";
export type ManipulationType = "generated" | "manipulated" | "deepfake";

export interface InteractionDisclosure {
  article: string;
  system_id: string;
  locale: string;
  notice: string;
  aria_label: string;
}

export interface DisclosureHeaderOptions {
  article?: string;
  notice?: string;
  versionFingerprint?: string;
}

export interface ContentProvenance {
  ai_generated: boolean;
  content_type: ContentType;
  manipulation_type: ManipulationType;
  system_id: string;
  model_id: string;
  version_fingerprint: string | null;
  generated_at_utc: string;
  content_sha256: string;
  human_reviewed: boolean;
  editorial_owner: string | null;
  disclosure_notice: string;
  signature_hmac_sha256: string | null;
}

export interface TagSyntheticContentOptions {
  contentType: ContentType;
  systemId: string;
  modelId: string;
  manipulationType?: ManipulationType;
  versionFingerprint?: string | null;
  humanReviewed?: boolean;
  editorialOwner?: string | null;
  disclosureNotice?: string;
  signingSecret?: string | Uint8Array;
}

function toBytes(content: string | Uint8Array): Uint8Array {
  return typeof content === "string" ? Buffer.from(content, "utf8") : content;
}

function safeHexEqual(a: string, b: string): boolean {
  const bufA = Buffer.from(a, "utf8");
  const bufB = Buffer.from(b, "utf8");
  if (bufA.length !== bufB.length) return false;
  return timingSafeEqual(bufA, bufB);
}

function signProvenanceBody(
  body: Omit<ContentProvenance, "signature_hmac_sha256">,
  secret: string | Uint8Array,
): string {
  return createHmac("sha256", secret).update(canonicalJson(body), "utf8").digest("hex");
}

export function buildInteractionDisclosure(
  systemId: string,
  options: { systemName?: string; locale?: string } = {},
): InteractionDisclosure {
  const label = options.systemName ?? systemId;
  const notice = `You are interacting with an AI system (${label}). Responses are AI-generated and may contain errors.`;
  return {
    article: "50(1)",
    system_id: systemId,
    locale: options.locale ?? "en",
    notice,
    aria_label: `AI disclosure: ${notice}`,
  };
}

export function buildDisclosureHeaders(
  systemId: string,
  options: DisclosureHeaderOptions = {},
): Record<string, string> {
  const headers: Record<string, string> = {
    "X-AI-Generated": "true",
    "X-AI-System-Id": systemId,
    "X-EU-AI-Act-Article": options.article ?? "50(1)",
    "X-AI-Disclosure": options.notice ?? `AI-generated output from ${systemId}`,
  };
  if (options.versionFingerprint) {
    headers["X-AI-Version-Fingerprint"] = options.versionFingerprint;
  }
  return headers;
}

export function requiresPublicInterestDisclosure(input: {
  humanReviewed: boolean;
  editorialOwner?: string | null;
}): boolean {
  return !(input.humanReviewed && Boolean(input.editorialOwner && input.editorialOwner.trim()));
}

export function tagSyntheticContent(
  content: string | Uint8Array,
  options: TagSyntheticContentOptions,
): ContentProvenance {
  const manipulationType = options.manipulationType ?? "generated";
  const digest = createHash("sha256").update(toBytes(content)).digest("hex");
  const notice =
    options.disclosureNotice ??
    `This ${options.contentType} content was artificially ${manipulationType} by AI system '${options.systemId}'.`;

  const body: Omit<ContentProvenance, "signature_hmac_sha256"> = {
    ai_generated: true,
    content_type: options.contentType,
    manipulation_type: manipulationType,
    system_id: options.systemId,
    model_id: options.modelId,
    version_fingerprint: options.versionFingerprint ?? null,
    generated_at_utc: new Date().toISOString(),
    content_sha256: digest,
    human_reviewed: options.humanReviewed ?? false,
    editorial_owner: options.editorialOwner ?? null,
    disclosure_notice: notice,
  };

  const signature =
    options.signingSecret !== undefined ? signProvenanceBody(body, options.signingSecret) : null;

  return Object.freeze({ ...body, signature_hmac_sha256: signature });
}

export function verifyContentProvenance(
  content: string | Uint8Array,
  provenance: ContentProvenance,
  signingSecret?: string | Uint8Array,
): boolean {
  const actualDigest = createHash("sha256").update(toBytes(content)).digest("hex");
  if (!safeHexEqual(actualDigest, provenance.content_sha256)) {
    return false;
  }

  if (signingSecret !== undefined) {
    if (!provenance.signature_hmac_sha256) {
      return false;
    }
    const { signature_hmac_sha256: _ignored, ...body } = provenance;
    const expectedSig = signProvenanceBody(body, signingSecret);
    return safeHexEqual(expectedSig, provenance.signature_hmac_sha256);
  }

  return true;
}
