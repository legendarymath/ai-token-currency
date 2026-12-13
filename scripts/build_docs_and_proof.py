#!/usr/bin/env python3
"""
Build the complete verbatim DEBATE_TRANSCRIPT.md + 4 cleanly navigable per-round
transcripts in transcripts/ directly from unmodified raw OpenRouter JSON responses,
and generate proof/manifest.sha256 for independent cryptographic verification.
"""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROOF_DIR = ROOT / "proof"
RAW_DIR = PROOF_DIR / "raw_responses"
ASSETS_DIR = ROOT / "assets"
TRANSCRIPTS_DIR = ROOT / "transcripts"

ROUND_FILES = {
    1: ("round_01_opening_visions.md", "../assets/iteration_1_round1_archetypes.jpg", "Iteration 1 — Four Divergent Round 1 Archetypes"),
    2: ("round_02_cross_examination.md", "../assets/iteration_2_round2_convergence.jpg", "Iteration 2 — Early Pierced-Square Coalition Prototype"),
    3: ("round_03_surgical_amendments.md", "../assets/iteration_3_round3_refinement.jpg", "Iteration 3 — 45° Diamond Pointer & Dark Tantalum Refinement"),
    4: ("round_04_ratification_ballot.md", "../assets/final_ai_token_ratified.jpg", "Final Ratified AI Token (◈) — 16–0 Unanimous Charter"),
}


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"[^a-z0-9\s-]", "", s)
    s = re.sub(r"\s+", "-", s.strip())
    return s


def build_transcripts() -> None:
    TRANSCRIPTS_DIR.mkdir(parents=True, exist_ok=True)

    full_lines = [
        "# ◈ The AI Token Constitutional Council — Complete Verbatim Debate Transcript",
        "",
        "> **100% Verbatim & Cryptographically Verifiable** — Every single speech below is extracted",
        "> byte-for-byte from the unmodified raw OpenRouter API JSON responses stored in",
        "> [`proof/raw_responses/`](proof/raw_responses/). Run `python scripts/verify_proof.py` to",
        "> verify zero tampering across all 64 turns.",
        "",
        "## Quick Navigation (Per-Round Readable Editions)",
        "- [**Round 1: Opening Visions** (16 Independent Proposals)](transcripts/round_01_opening_visions.md)",
        "- [**Round 2: Cross-Examination & Coalition Building** (Live Fact-Checks & Mergers)](transcripts/round_02_cross_examination.md)",
        "- [**Round 3: Prototype Critique & Surgical Amendments** (16/16 Convergence)](transcripts/round_03_surgical_amendments.md)",
        "- [**Round 4: Final Ratification Ballot & Closing Charter** (16–0 Unanimous Vote)](transcripts/round_04_ratification_ballot.md)",
        "",
        "---",
        "",
    ]

    total_prompt_tok = 0
    total_comp_tok = 0
    total_cost = 0.0

    for r in [1, 2, 3, 4]:
        rdata = json.loads((DATA_DIR / f"round_{r:02d}.json").read_text(encoding="utf-8"))
        fname, img_rel, img_cap = ROUND_FILES[r]

        # Build navigation bar for per-round file
        nav_parts = ["[← Back to README](../README.md)"]
        for r_idx in [1, 2, 3, 4]:
            rf_name = ROUND_FILES[r_idx][0]
            if r_idx == r:
                nav_parts.append(f"**Round {r_idx}**")
            else:
                nav_parts.append(f"[Round {r_idx}]({rf_name})")
        nav_parts.append("[Full Combined Transcript](../DEBATE_TRANSCRIPT.md)")
        nav_bar = " · ".join(nav_parts)

        round_lines = [
            f"# Round {r}: {rdata['title']}",
            "",
            nav_bar,
            "",
            f"![{img_cap}]({img_rel})",
            f"*{img_cap}*",
            "",
            f"- **Completed UTC**: `{rdata['completed_at_utc']}`",
            f"- **Active Delegates**: `{rdata['delegate_count']} / 16` across 8 distinct AI providers",
            f"- **Cryptographic Proof**: Every speech below matches byte-for-byte with [`proof/raw_responses/round_{r:02d}/`](../proof/raw_responses/round_{r:02d}/)",
            "",
            "## Jump to Any Delegate",
            "",
            "| Seat | Delegate | Provider | Model | Generation ID |",
            "|---|---|---|---|---|",
        ]

        for turn in rdata["turns"]:
            heading = f"Seat {turn['seat']} — {turn['delegate_name']} ({turn['provider_group']} / {turn['requested_model']})"
            anchor = slugify(heading)
            round_lines.append(
                f"| **{turn['seat']}** | [{turn['delegate_name']}](#{anchor}) | {turn['provider_group']} | `{turn['requested_model']}` | `{turn['openrouter_generation_id']}` |"
            )

        round_lines.extend(["", "---", ""])

        full_lines.append(f"## Round {r}: {rdata['title']}")
        full_lines.append("")
        full_lines.append(f"- **Completed UTC**: `{rdata['completed_at_utc']}`")
        full_lines.append(f"- **Standalone Readable Page**: [`transcripts/{fname}`](transcripts/{fname})")
        full_lines.append("")

        for turn in rdata["turns"]:
            raw_path = ROOT / turn["raw_response_file"]
            raw_json = json.loads(raw_path.read_text(encoding="utf-8"))
            exact_content = raw_json["choices"][0]["message"]["content"].strip()
            usage = raw_json.get("usage", {})
            pt = usage.get("prompt_tokens", 0) or 0
            ct = usage.get("completion_tokens", 0) or 0
            cost = usage.get("cost", 0.0) or 0.0
            total_prompt_tok += pt
            total_comp_tok += ct
            total_cost += float(cost)

            cf_ray = turn.get("http_headers", {}).get("cf-ray", "n/a")
            http_date = turn.get("http_headers", {}).get("date", "n/a")

            # Add to full transcript
            full_lines.append(
                f"### Round {r} · Seat {turn['seat']} — {turn['delegate_name']} "
                f"(`{turn['provider_group']}` / `{turn['requested_model']}`)"
            )
            full_lines.append("")
            full_lines.append(
                f"| Field | Value |\n"
                f"|---|---|\n"
                f"| **OpenRouter Generation ID** | `{turn['openrouter_generation_id']}` |\n"
                f"| **Routed Provider / Model** | `{turn.get('routed_provider')}` / `{turn.get('returned_model')}` |\n"
                f"| **Received UTC (HTTP Date)** | `{turn['received_at_utc']}` (`{http_date}`) |\n"
                f"| **Cloudflare Ray ID** | `{cf_ray}` |\n"
                f"| **Tokens (Prompt / Completion)** | `{pt:,}` / `{ct:,}` |\n"
                f"| **Raw Response Proof** | [`{turn['raw_response_file']}`]({turn['raw_response_file']}) (`sha256:{turn['raw_response_sha256'][:16]}...`) |"
            )
            full_lines.append("")
            full_lines.append(f"<!-- BEGIN VERBATIM SPEECH:R{r}_S{turn['seat']} -->")
            full_lines.append(exact_content)
            full_lines.append(f"<!-- END VERBATIM SPEECH:R{r}_S{turn['seat']} -->")
            full_lines.append("")
            full_lines.append("---")
            full_lines.append("")

            # Add to per-round readable file
            heading = f"Seat {turn['seat']} — {turn['delegate_name']} ({turn['provider_group']} / {turn['requested_model']})"
            round_lines.append(f"## {heading}")
            round_lines.append("")
            round_lines.append(
                f"<details>\n"
                f"<summary>Cryptographic Provenance · <code>{turn['openrouter_generation_id']}</code> · "
                f"<code>{pt:,}</code> in / <code>{ct:,}</code> out · <code>sha256:{turn['raw_response_sha256'][:12]}...</code></summary>\n\n"
                f"- **Routed Provider / Model**: `{turn.get('routed_provider')}` / `{turn.get('returned_model')}`\n"
                f"- **Received UTC**: `{turn['received_at_utc']}` (HTTP `Date`: `{http_date}`)\n"
                f"- **Cloudflare Ray ID**: `{cf_ray}`\n"
                f"- **Raw OpenRouter JSON**: [`{turn['raw_response_file']}`](../{turn['raw_response_file']})\n"
                f"- **Full Raw SHA-256**: `{turn['raw_response_sha256']}`\n"
                f"</details>"
            )
            round_lines.append("")
            round_lines.append(f"<!-- BEGIN VERBATIM SPEECH:R{r}_S{turn['seat']} -->")
            round_lines.append(exact_content)
            round_lines.append(f"<!-- END VERBATIM SPEECH:R{r}_S{turn['seat']} -->")
            round_lines.append("")
            round_lines.append("---")
            round_lines.append("")

        round_lines.append(nav_bar)
        round_lines.append("")
        (TRANSCRIPTS_DIR / fname).write_text("\n".join(round_lines), encoding="utf-8")
        print(f"Built readable round transcript -> transcripts/{fname}")

    full_lines.append("## Aggregate Provenance Statistics")
    full_lines.append("")
    full_lines.append(f"- **Total Live API Completions**: `64` (16 delegates × 4 rounds)")
    full_lines.append(f"- **Total Prompt Tokens**: `{total_prompt_tok:,}`")
    full_lines.append(f"- **Total Completion Tokens (including reasoning)**: `{total_comp_tok:,}`")
    full_lines.append(f"- **Total Combined Tokens**: `{total_prompt_tok + total_comp_tok:,}`")
    full_lines.append(f"- **Total Recorded OpenRouter Cost**: `${total_cost:.4f} USD`")
    full_lines.append("")

    out_path = ROOT / "DEBATE_TRANSCRIPT.md"
    out_path.write_text("\n".join(full_lines), encoding="utf-8")
    print(f"Built {out_path} ({total_prompt_tok + total_comp_tok:,} total tokens, ${total_cost:.4f} USD)")

    stats = {
        "total_api_calls": 64,
        "total_prompt_tokens": total_prompt_tok,
        "total_completion_tokens": total_comp_tok,
        "total_tokens": total_prompt_tok + total_comp_tok,
        "total_cost_usd": round(total_cost, 6),
    }
    (DATA_DIR / "debate_stats.json").write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")


def build_manifest() -> None:
    targets = []
    targets.extend(sorted(RAW_DIR.rglob("*.json")))
    if (PROOF_DIR / "openrouter_generation_receipts.json").exists():
        targets.append(PROOF_DIR / "openrouter_generation_receipts.json")
    for p in sorted(DATA_DIR.glob("round_0*.json")):
        targets.append(p)
    for name in ["vote_tally.json", "debate_stats.json", "round_02_chair_synthesis.md", "round_04_ballot.md"]:
        p = DATA_DIR / name
        if p.exists():
            targets.append(p)
    targets.extend(sorted(ASSETS_DIR.glob("*.*")))
    targets.extend(sorted(TRANSCRIPTS_DIR.glob("*.md")))
    targets.append(ROOT / "DEBATE_TRANSCRIPT.md")

    manifest_lines = []
    for t in targets:
        rel = str(t.relative_to(ROOT)).replace("\\", "/")
        manifest_lines.append(f"{sha256_file(t)}  {rel}")

    manifest_path = PROOF_DIR / "manifest.sha256"
    manifest_path.write_text("\n".join(manifest_lines) + "\n", encoding="utf-8")
    print(f"Built cryptographic manifest -> {manifest_path} ({len(manifest_lines)} files hashed)")


if __name__ == "__main__":
    build_transcripts()
    build_manifest()
