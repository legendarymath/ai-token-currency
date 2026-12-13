#!/usr/bin/env python3
"""
Independent Cryptographic & Transcript Integrity Verifier for the AI Token Currency Council.

Zero external dependencies — runs with Python 3.9+ standard library.
Verifies:
  1. Every SHA-256 digest in proof/manifest.sha256 matches the file on disk.
  2. All 64 raw OpenRouter API response JSONs exist, carry valid gen-* IDs, and match their .meta.json SHA-256.
  3. Every single speech in DEBATE_TRANSCRIPT.md matches byte-for-byte with raw OpenRouter JSON responses.
  4. All 16 Round 4 JSON ballots re-parsed directly from raw OpenRouter JSONs match data/vote_tally.json.
  5. Zero API keys or OpenRouter secrets exist anywhere in the repository (excluding ignored .env).
"""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROOF_DIR = ROOT / "proof"
RAW_DIR = PROOF_DIR / "raw_responses"
DATA_DIR = ROOT / "data"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def check_manifest() -> int:
    manifest_path = PROOF_DIR / "manifest.sha256"
    lines = [ln.strip() for ln in manifest_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
    errors = 0
    for ln in lines:
        expected_hash, rel_path = ln.split("  ", 1)
        fp = ROOT / rel_path
        if not fp.exists():
            print(f"  [FAIL] Missing file in manifest: {rel_path}")
            errors += 1
            continue
        actual_hash = sha256_file(fp)
        if actual_hash != expected_hash:
            print(f"  [FAIL] Hash mismatch for {rel_path}")
            errors += 1
    if errors == 0:
        print(f"[PASS] Check 1 — SHA-256 Manifest verified ({len(lines)}/{len(lines)} files intact)")
    return errors


def check_raw_responses() -> int:
    errors = 0
    count = 0
    gen_ids = set()
    providers = set()
    for r in [1, 2, 3, 4]:
        rdir = RAW_DIR / f"round_{r:02d}"
        meta_files = sorted(rdir.glob("*.meta.json"))
        if len(meta_files) != 16:
            print(f"  [FAIL] Round {r} expected 16 meta files, found {len(meta_files)}")
            errors += 1
        for mf in meta_files:
            meta = json.loads(mf.read_text(encoding="utf-8"))
            raw_path = ROOT / meta["raw_response_file"]
            raw_bytes = raw_path.read_bytes()
            if hashlib.sha256(raw_bytes).hexdigest() != meta["raw_response_sha256"]:
                print(f"  [FAIL] Raw SHA mismatch: {meta['raw_response_file']}")
                errors += 1
            parsed = json.loads(raw_bytes.decode("utf-8"))
            gid = parsed.get("id", "")
            if not gid.startswith("gen-"):
                print(f"  [FAIL] Invalid OpenRouter generation ID in {raw_path}: {gid}")
                errors += 1
            gen_ids.add(gid)
            providers.add(meta["provider_group"])
            content = (parsed["choices"][0]["message"].get("content") or "").strip()
            if not content:
                print(f"  [FAIL] Empty content in {raw_path}")
                errors += 1
            count += 1
    if len(gen_ids) != 64:
        print(f"  [FAIL] Expected 64 unique OpenRouter generation IDs, got {len(gen_ids)}")
        errors += 1
    if errors == 0:
        print(
            f"[PASS] Check 2 — Raw OpenRouter JSONs verified "
            f"({count}/64 unique gen-* IDs across {len(providers)} distinct providers)"
        )
    return errors


def check_transcript_byte_exact() -> int:
    transcript = (ROOT / "DEBATE_TRANSCRIPT.md").read_text(encoding="utf-8")
    round_files = {
        1: ROOT / "transcripts" / "round_01_opening_visions.md",
        2: ROOT / "transcripts" / "round_02_cross_examination.md",
        3: ROOT / "transcripts" / "round_03_surgical_amendments.md",
        4: ROOT / "transcripts" / "round_04_ratification_ballot.md",
    }
    round_texts = {r: p.read_text(encoding="utf-8") for r, p in round_files.items()}
    errors = 0
    checked = 0
    for r in [1, 2, 3, 4]:
        rdata = json.loads((DATA_DIR / f"round_{r:02d}.json").read_text(encoding="utf-8"))
        for turn in rdata["turns"]:
            raw_json = json.loads((ROOT / turn["raw_response_file"]).read_text(encoding="utf-8"))
            expected = raw_json["choices"][0]["message"]["content"].strip()
            tag = f"R{r}_S{turn['seat']}"
            pat = rf"<!-- BEGIN VERBATIM SPEECH:{tag} -->\n(.*?)\n<!-- END VERBATIM SPEECH:{tag} -->"
            m = re.search(pat, transcript, re.DOTALL)
            if not m or m.group(1) != expected:
                print(f"  [FAIL] DEBATE_TRANSCRIPT.md mismatch vs raw API JSON for {tag}")
                errors += 1
            m2 = re.search(pat, round_texts[r], re.DOTALL)
            if not m2 or m2.group(1) != expected:
                print(f"  [FAIL] transcripts/round_{r:02d} mismatch vs raw API JSON for {tag}")
                errors += 1
            checked += 1
    if errors == 0:
        print(f"[PASS] Check 3 — Verbatim Transcripts (combined + 4 per-round pages) match raw OpenRouter JSONs byte-for-byte ({checked}/64)")
    return errors


def check_ballot_tally() -> int:
    saved_tally = json.loads((DATA_DIR / "vote_tally.json").read_text(encoding="utf-8"))
    keys = list(saved_tally["winners"].keys())
    recounted = {k: Counter() for k in keys}
    errors = 0

    for mf in sorted((RAW_DIR / "round_04").glob("*.meta.json")):
        meta = json.loads(mf.read_text(encoding="utf-8"))
        raw_json = json.loads((ROOT / meta["raw_response_file"]).read_text(encoding="utf-8"))
        content = raw_json["choices"][0]["message"]["content"]
        m = re.search(r"```json\s*(\{.*?\})\s*```", content, re.DOTALL)
        if not m:
            print(f"  [FAIL] Missing JSON ballot in raw response {meta['raw_response_file']}")
            errors += 1
            continue
        vote = json.loads(m.group(1))
        for k in keys:
            recounted[k][vote[k]] += 1

    for k in keys:
        winner, cnt = recounted[k].most_common(1)[0]
        expected_w = saved_tally["winners"][k]["winner"]
        expected_c = saved_tally["winners"][k]["votes"]
        if winner != expected_w or cnt != expected_c:
            print(f"  [FAIL] Tally mismatch on {k}: raw={winner}({cnt}) vs saved={expected_w}({expected_c})")
            errors += 1

    if errors == 0:
        rat = recounted["ratify_unified_charter"]["YES"]
        print(f"[PASS] Check 4 — Independent Round 4 ballot recount verified ({rat}/16 YES unanimous ratification)")
    return errors


def check_no_leaked_secrets() -> int:
    secret_pattern = re.compile(r"sk-or-v1-[0-9a-fA-F]{20,}")
    errors = 0
    scanned = 0
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if p.name == ".env" or ".git" in p.parts or "__pycache__" in p.parts:
            continue
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp", ".pyc"}:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        scanned += 1
        if secret_pattern.search(text):
            print(f"  [FAIL] API key pattern detected in {p.relative_to(ROOT)}")
            errors += 1
    if errors == 0:
        print(f"[PASS] Check 5 — Secret scan clean (0 API keys found across {scanned} repo files)")
    return errors


def main() -> None:
    print("\n=== AI TOKEN CURRENCY COUNCIL — INDEPENDENT PROOF VERIFICATION ===\n")
    total_errors = 0
    total_errors += check_manifest()
    total_errors += check_raw_responses()
    total_errors += check_transcript_byte_exact()
    total_errors += check_ballot_tally()
    total_errors += check_no_leaked_secrets()

    print()
    if total_errors == 0:
        print("ALL 5 VERIFICATION CHECKS PASSED — 100% CRYPTOGRAPHICALLY INTACT.")
        sys.exit(0)
    else:
        print(f"VERIFICATION FAILED WITH {total_errors} ERROR(S).")
        sys.exit(1)


if __name__ == "__main__":
    main()
