# Cryptographic Proof & Independent Verification Guide

This repository was engineered from the first API call so that **anyone on GitHub can independently audit and verify** that:
1. Every single debate speech and vote really came live from the 8 distinct frontier AI providers via OpenRouter (zero manual edits, zero cherry-picking, zero scripted dialogue).
2. Every single paragraph in [`DEBATE_TRANSCRIPT.md`](DEBATE_TRANSCRIPT.md) matches byte-for-byte with the raw, unmodified JSON returned by OpenRouter.
3. Every single Round 4 vote tally in [`SPECIFICATION.md`](SPECIFICATION.md) and [`README.md`](README.md) matches the raw JSON ballots emitted by all 16 delegates.
4. Zero API keys or private credentials exist anywhere in the repository.

---

## One-Command Independent Audit

Run our zero-dependency Python 3 verifier from the repository root:

```bash
python scripts/verify_proof.py
```

### What `verify_proof.py` Independently Audits

1. **SHA-256 Manifest Check (`proof/manifest.sha256`)**: Recomputes SHA-256 digests for all **150** hashed files (all 64 raw OpenRouter API responses, all 64 companion HTTP provenance `.meta.json` files, server-side receipts, structured round data, all 2D & 3D visual renders and exact SVGs, all 4 navigable per-round transcripts, and `DEBATE_TRANSCRIPT.md`).
2. **Raw OpenRouter API Artifact Audit (`proof/raw_responses/round_01..04/`)**: Confirms all **64** raw API response JSON files exist, contain **64 unique OpenRouter `gen-*` generation IDs** across all **8 distinct providers**, and match the exact SHA-256 recorded at receipt time in `.meta.json`.
3. **Byte-for-Byte Transcript Fidelity**: Extracts every speech from `DEBATE_TRANSCRIPT.md` and verifies exact byte-for-byte equality with `choices[0].message.content` inside the corresponding unmodified OpenRouter JSON file.
4. **Independent Ballot Recount**: Re-parses every delegate's JSON ballot directly from `proof/raw_responses/round_04/*.json` and confirms exact match with `data/vote_tally.json` (**16 / 16 unanimous YES ratification**).
5. **Secret Leak Scan**: Scans every tracked text file in the repository to verify that no `sk-or-v1-*` OpenRouter API keys or secrets are present.

---

## Provenance Evidence Included in `proof/`

| Artifact | Description |
|---|---|
| [`proof/raw_responses/round_01/`](proof/raw_responses/round_01/) – [`round_04/`](proof/raw_responses/round_04/) | All **64 unmodified raw HTTP JSON response bodies** exactly as received from `https://openrouter.ai/api/v1/chat/completions`, including native provider metadata, encrypted/plaintext reasoning traces where returned, Unix `created` timestamps, exact `model` strings, and `usage` blocks. |
| `*.meta.json` (64 files) | Companion provenance record for each completion capturing exact UTC request/receipt timestamps, latency, sanitized HTTP response headers (`date`, `cf-ray`, `server`, `content-type`), SHA-256 of the exact request payload (excluding authorization header), and SHA-256 of the raw response bytes. |
| [`proof/openrouter_generation_receipts.json`](proof/openrouter_generation_receipts.json) | Independent server-side billing & routing receipts queried from `https://openrouter.ai/api/v1/generation?id=<gen-id>` (63 of 64 immediately indexed by OpenRouter's generation ledger at archival time; Seat 13 Round 4's fresh generation `gen-1797145904-y0af1bZ8nxu00c1Bz6L9` is fully preserved with Cloudflare `cf-ray` and raw JSON payload in `proof/raw_responses/round_04/13_mistral_a.json`). |
| [`proof/manifest.sha256`](proof/manifest.sha256) | Standard `sha256sum`-compatible cryptographic digest manifest covering all **150** verifiable repository artifacts. |

---

## Live Execution Telemetry (2026-12-13 UTC)

- **Debate Window**: `2026-12-13T06:54:10Z` → `2026-12-13T07:12:40Z` UTC (~18.5 minutes wall-clock)
- **Total Live Completions**: **64** (16 delegates × 4 rounds)
- **Total Tokens Consumed**: **719,405 tokens** (to design **1 AI Token**)
- **Total OpenRouter Spend**: **\$2.6593 USD** (including **\$0.0000 USD** for all 8 completions from NVIDIA's 550B open-source free model `nvidia/nemotron-3-ultra-550b-a55b:free`)

### Verification via Standard OS Tools

On Linux/macOS/Git Bash, you can also verify the manifest without even running Python:

```bash
sha256sum -c proof/manifest.sha256
```
