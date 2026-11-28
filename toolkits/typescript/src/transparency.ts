/**
 * EU AI Act Article 50: Localized disclosures, HTTP/Fetch/Express middleware & synthetic provenance.
 */
import { createHash, createHmac, timingSafeEqual } from "node:crypto";
import { canonicalJson } from "./logging.ts";

export type ContentType = "text" | "image" | "audio" | "video" | "multimodal";
export type ManipulationType = "generated" | "manipulated" | "deepfake";

const INTERACTION_TEMPLATES: Record<string, string> = {
  en: "You are interacting with an AI system ({label}). Responses are AI-generated and may contain errors.",
  de: "Sie interagieren mit einem KI-System ({label}). Antworten werden KI-generiert und können Fehler enthalten.",
  fr: "Vous interagissez avec un système d'IA ({label}). Les réponses sont générées par l'IA et peuvent contenir des erreurs.",
  es: "Está interactuando con un sistema de IA ({label}). Las respuestas son generadas por IA y pueden contener errores.",
  it: "Stai interagendo con un sistema di IA ({label}). Le risposte sono generate dall'IA e possono contenere errori.",
  nl: "U communiceert met een AI-systeem ({label}). Antwoorden worden door AI gegenereerd en kunnen fouten bevatten.",
  pl: "Korzystasz z systemu AI ({label}). Odpowiedzi są generowane przez AI i mogą zawierać błędy.",
  pt: "Está a interagir com um sistema de IA ({label}). As respostas são geradas por IA e podem conter erros.",
  hr: "Komunicirate s AI sustavom ({label}). Odgovore generira umjetna inteligencija i mogu sadržavati pogreške.",
};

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

function escapeHtml(text: string): string {
  return text
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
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
  options: { systemName?: string; locale?: string; customTemplate?: string } = {},
): InteractionDisclosure {
  const label = options.systemName ?? systemId;
  const rawLocale = options.locale ?? "en";
  const lang = rawLocale.toLowerCase().split("-")[0].split("_")[0];
  const template = options.customTemplate ?? INTERACTION_TEMPLATES[lang] ?? INTERACTION_TEMPLATES.en;
  const resolvedLocale = options.customTemplate
    ? rawLocale
    : lang in INTERACTION_TEMPLATES
      ? lang
      : "en";
  const notice = template.replace("{label}", label);
  return {
    article: "50(1)",
    system_id: systemId,
    locale: resolvedLocale,
    notice,
    aria_label: `AI disclosure: ${notice}`,
  };
}

export function renderHtmlDisclosureBanner(
  systemId: string,
  options: { systemName?: string; locale?: string } = {},
): string {
  const disclosure = buildInteractionDisclosure(systemId, options);
  return (
    `<aside class="eu-ai-act-disclosure" role="note" aria-label="${escapeHtml(disclosure.aria_label)}" ` +
    `data-ai-system-id="${escapeHtml(systemId)}" data-eu-ai-act-article="50(1)">` +
    `${escapeHtml(disclosure.notice)}</aside>`
  );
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

/**
 * Attach Art. 50 headers onto a standard Web Fetch API Response (Next.js App Router, Hono, Workers, Node).
 */
export function withTransparencyHeaders(
  response: Response,
  systemId: string,
  options: DisclosureHeaderOptions = {},
): Response {
  const headers = new Headers(response.headers);
  for (const [k, v] of Object.entries(buildDisclosureHeaders(systemId, options))) {
    if (!headers.has(k)) {
      headers.set(k, v);
    }
  }
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers,
  });
}

/**
 * Zero-dependency Express / Connect / Node HTTP middleware injecting Art. 50 headers.
 */
export function createExpressTransparencyMiddleware(
  systemId: string,
  options: DisclosureHeaderOptions & { pathPrefixes?: readonly string[] } = {},
): (
  req: { url?: string; path?: string },
  res: { setHeader(name: string, value: string): unknown },
  next: () => void,
) => void {
  const prefixes = options.pathPrefixes ?? ["/"];
  const disclosureHeaders = buildDisclosureHeaders(systemId, options);

  return (req, res, next) => {
    const reqPath = req.path ?? req.url ?? "/";
    if (prefixes.some((p) => reqPath.startsWith(p))) {
      for (const [key, val] of Object.entries(disclosureHeaders)) {
        res.setHeader(key, val);
      }
    }
    next();
  };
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
