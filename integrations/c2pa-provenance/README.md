# C2PA Content Credentials for Synthetic Media (Article 50(2) & 50(4))

**Legal Basis:** Regulation (EU) 2024/1689 — Art. 50(2) (machine-readable marking & detectability of synthetic audio, image, video, and text) and Art. 50(4) (deepfake disclosure).

Detached JSON provenance works for APIs, **but for downloadable images, audio, and video**, metadata should be embedded directly into the media container using **C2PA Content Credentials** (the open Coalition for Content Provenance and Authenticity standard) paired with robust watermarking where available.

## Official IPTC Digital Source Types for Art. 50(2)
- **Fully AI-generated media:** `http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia`
- **AI-edited / composite / deepfake media:** `http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia`

---

## Python Recipe (`c2pa-python`)

```bash
pip install c2pa-python
```

```python
import json
import c2pa

def build_eu_ai_act_c2pa_manifest(
    *,
    system_id: str,
    model_id: str,
    version_fingerprint: str,
    manipulation_type: str = "generated",  # "generated" | "manipulated" | "deepfake"
) -> dict:
    source_type = (
        "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
        if manipulation_type == "generated"
        else "http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia"
    )
    return {
        "claim_generator_info": [{"name": system_id, "version": version_fingerprint[:12]}],
        "assertions": [
            {
                "label": "c2pa.actions",
                "data": {
                    "actions": [
                        {
                            "action": "c2pa.created" if manipulation_type == "generated" else "c2pa.edited",
                            "digitalSourceType": source_type,
                            "softwareAgent": {"name": model_id},
                        }
                    ]
                },
            },
            {
                "label": "org.eu-ai-act.transparency",
                "data": {
                    "article": "50(2)",
                    "ai_generated": True,
                    "manipulation_type": manipulation_type,
                    "system_id": system_id,
                    "model_id": model_id,
                    "version_fingerprint": version_fingerprint,
                },
            },
        ],
    }

# Sign an image/video/audio asset using your X.509 signing cert & private key (use HSM/KMS in prod)
def sign_media_file(input_path: str, output_path: str, manifest: dict, cert_pem: bytes, key_pem: bytes) -> None:
    signer = c2pa.create_signer(
        lambda data: ...,  # Plug in your KMS / HSM / ES256 signer
        c2pa.SigningAlg.ES256,
        cert_pem,
        "http://timestamp.digicert.com",
    )
    builder = c2pa.Builder(json.dumps(manifest))
    builder.sign_file(signer, input_path, output_path)
```

---

## TypeScript / Node Recipe (`c2pa-node`)

```bash
npm install c2pa-node
```

```ts
import { createC2pa, ManifestBuilder } from "c2pa-node";

export function buildEuAiActC2paManifest(input: {
  systemId: string;
  modelId: string;
  versionFingerprint: string;
  manipulationType?: "generated" | "manipulated" | "deepfake";
}) {
  const mode = input.manipulationType ?? "generated";
  const digitalSourceType =
    mode === "generated"
      ? "http://cv.iptc.org/newscodes/digitalsourcetype/trainedAlgorithmicMedia"
      : "http://cv.iptc.org/newscodes/digitalsourcetype/compositeWithTrainedAlgorithmicMedia";

  return new ManifestBuilder({
    claim_generator: `${input.systemId}/${input.versionFingerprint.slice(0, 12)}`,
    assertions: [
      {
        label: "c2pa.actions",
        data: {
          actions: [
            {
              action: mode === "generated" ? "c2pa.created" : "c2pa.edited",
              digitalSourceType,
              softwareAgent: input.modelId,
            },
          ],
        },
      },
      {
        label: "org.eu-ai-act.transparency",
        data: {
          article: "50(2)",
          ai_generated: true,
          manipulation_type: mode,
          system_id: input.systemId,
          model_id: input.modelId,
          version_fingerprint: input.versionFingerprint,
        },
      },
    ],
  });
}
```

## Production Notes
- Always pair **C2PA embedded metadata** with **visible disclosure labels** (Art. 50(4) for deepfakes) and **invisible watermarking** when platforms strip container metadata on re-upload.
- Never hardcode signing keys in the repository—sign via AWS KMS, Google Cloud KMS, Azure Key Vault, or a dedicated signing service.
