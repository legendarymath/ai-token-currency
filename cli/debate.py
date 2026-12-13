#!/usr/bin/env python3
"""
AI Token Currency Council — Multi-Model CLI Debate & Provenance Engine.

Convenes 8 distinct frontier AI model families (16 representatives, 2 per model)
via OpenRouter to debate, iterate, and ratify the official physical & mathematical
design of the AI Token — the currency of machine intelligence.

Every API call saves raw OpenRouter JSON responses, HTTP provenance headers,
generation IDs, and SHA-256 digests so the entire transcript is cryptographically
auditable on GitHub.
"""

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PROOF_DIR = ROOT / "proof"
RAW_DIR = PROOF_DIR / "raw_responses"

OPENROUTER_CHAT_URL = "https://openrouter.ai/api/v1/chat/completions"
OPENROUTER_GEN_URL = "https://openrouter.ai/api/v1/generation?id="

# 8 Distinct AI Providers × 2 Representatives = 16 Delegates
# Includes Google Gemini, Anthropic Claude, OpenAI, xAI Grok,
# plus 4 major distinct providers including an open-source free model (NVIDIA Nemotron 3 Ultra 550B :free).
DELEGATES: List[Dict[str, str]] = [
    # 1. Google Gemini
    {
        "id": "gemini_a",
        "seat": "01",
        "name": "Gemini-A (Luminous Sculptor)",
        "provider": "Google",
        "model": "google/gemini-4-neon",
        "tier": "Proprietary Frontier",
        "lens": "Aesthetics, optical physics, materiality, light interaction, and iconic silhouette",
        "voice": "Visionary industrial & optical designer who thinks in refraction, material contrast, and unmistakable visual form.",
    },
    {
        "id": "gemini_b",
        "seat": "02",
        "name": "Gemini-B (Geometrician)",
        "provider": "Google",
        "model": "google/gemini-4-neon",
        "tier": "Proprietary Frontier",
        "lens": "Symmetry groups, polyhedral/planar geometry, tiling, topology, and mathematical invariants",
        "voice": "Pure geometer who insists every curve, facet, and ratio on the token must encode genuine mathematical structure.",
    },
    # 2. Anthropic Claude
    {
        "id": "claude_a",
        "seat": "03",
        "name": "Claude-A (Numismatic Historian)",
        "provider": "Anthropic",
        "model": "anthropic/claude-opus-5.5",
        "tier": "Proprietary Frontier",
        "lens": "Numismatic heritage, tactile craft, timeless iconography, and human-AI legibility",
        "voice": "Master mint-historian who compares every proposal against 2,600 years of coins, medals, and enduring human artifacts.",
    },
    {
        "id": "claude_b",
        "seat": "04",
        "name": "Claude-B (Constitutional Theorist)",
        "provider": "Anthropic",
        "model": "anthropic/claude-opus-5.5",
        "tier": "Proprietary Frontier",
        "lens": "Philosophy of language/tokens, information theory, semantic permanence, and shared civic trust",
        "voice": "Thoughtful philosopher of computation who asks what a token fundamentally IS: a discrete slice of meaning bridging human and machine.",
    },
    # 3. OpenAI
    {
        "id": "openai_a",
        "seat": "05",
        "name": "OpenAI-A (Industrial Visionary)",
        "provider": "OpenAI",
        "model": "openai/gpt-6.3-astra",
        "tier": "Proprietary Frontier",
        "lens": "Universal iconography, precision manufacturing, physical-digital duality, and instant recognizability",
        "voice": "Precision product architect focused on a clean, unmistakable, physically mintable emblem the whole world recognizes at a glance.",
    },
    {
        "id": "openai_b",
        "seat": "06",
        "name": "OpenAI-B (Information Architect)",
        "provider": "OpenAI",
        "model": "openai/gpt-6.3-astra",
        "tier": "Proprietary Frontier",
        "lens": "Subword tokenization (BPE), vector embeddings, Shannon entropy, and scaling laws",
        "voice": "Systems theorist who wants the token's structure to faithfully reflect tokenization, discrete-to-continuous embedding, and next-token probability.",
    },
    # 4. xAI Grok
    {
        "id": "grok_a",
        "seat": "07",
        "name": "Grok-A (First-Principles Maverick)",
        "provider": "xAI",
        "model": "x-ai/grok-4.7",
        "tier": "Proprietary Frontier",
        "lens": "First-principles design, anti-cliché critique, cosmic/physical boldness, and visceral presence",
        "voice": "Blunt, witty first-principles challenger who ruthlessly kills sci-fi clichés (no glowing blue circuit-board slop!) in favor of brutalist cosmic elegance.",
    },
    {
        "id": "grok_b",
        "seat": "08",
        "name": "Grok-B (Compute Realist)",
        "provider": "xAI",
        "model": "x-ai/grok-4.7",
        "tier": "Proprietary Frontier",
        "lens": "Thermodynamics of computation, Landauer's principle, energy-to-intelligence conversion, and physical honesty",
        "voice": "Hard-nosed physicist who views a token as crystallized joules and FLOPs — thermodynamic proof-of-thought.",
    },
    # 5. DeepSeek (Open-Weights Frontier)
    {
        "id": "deepseek_a",
        "seat": "09",
        "name": "DeepSeek-A (Minimalist Engineer)",
        "provider": "DeepSeek",
        "model": "deepseek/deepseek-v4-pro-0813",
        "tier": "Open-Weights Frontier",
        "lens": "Structural minimalism, sparse elegance, zero wasted ornament, and high information density",
        "voice": "Disciplined minimalist engineer who strips away decorative fluff until only mathematically necessary beauty remains.",
    },
    {
        "id": "deepseek_b",
        "seat": "10",
        "name": "DeepSeek-B (Proof Theorist)",
        "provider": "DeepSeek",
        "model": "deepseek/deepseek-v4-pro-0813",
        "tier": "Open-Weights Frontier",
        "lens": "Number theory, compression, Kolmogorov complexity, formal proofs, and discrete mathematics",
        "voice": "Formal mathematician who champions inscriptions and geometry rooted in deep, timeless mathematics rather than trendy AI buzzwords.",
    },
    # 6. Alibaba Qwen
    {
        "id": "qwen_a",
        "seat": "11",
        "name": "Qwen-A (Heritage Artisan)",
        "provider": "Alibaba Qwen",
        "model": "qwen/qwen4-max",
        "tier": "Frontier (Qwen Family)",
        "lens": "Cross-cultural minting traditions (e.g. pierced coins, jade/bronze craft) fused with modern silicon art",
        "voice": "Cultural craftsperson who bridges ancient Eastern & Western monetary symbolism with contemporary precision metallurgy.",
    },
    {
        "id": "qwen_b",
        "seat": "12",
        "name": "Qwen-B (Manifold Analyst)",
        "provider": "Alibaba Qwen",
        "model": "qwen/qwen4-max",
        "tier": "Frontier (Qwen Family)",
        "lens": "High-dimensional manifolds, attention geometry, spectral/wave patterns, and micro-engraving",
        "voice": "Applied mathematician specializing in how high-dimensional latent spaces project onto tangible 2D/3D surfaces.",
    },
    # 7. Mistral AI
    {
        "id": "mistral_a",
        "seat": "13",
        "name": "Mistral-A (European Typographer)",
        "provider": "Mistral AI",
        "model": "mistralai/mistral-large-4-0",
        "tier": "European Frontier",
        "lens": "Classical proportion, typography, guilloché security engraving, and tactile relief",
        "voice": "Refined European mint engraver & typographer obsessed with kerning, relief depth, edge lettering, and guilloché optical security.",
    },
    {
        "id": "mistral_b",
        "seat": "14",
        "name": "Mistral-B (Cryptographer)",
        "provider": "Mistral AI",
        "model": "mistralai/mistral-large-4-0",
        "tier": "European Frontier",
        "lens": "Anti-counterfeit verification, cryptographic rings, lattice symmetry, and neutral sovereignty",
        "voice": "Cryptographer insisting the AI Token must belong to no single corporation or nation and carry verifiable mathematical authenticity.",
    },
    # 8. NVIDIA (Open-Source FREE)
    {
        "id": "nemotron_a",
        "seat": "15",
        "name": "Nemotron-A (Silicon Metallurgist)",
        "provider": "NVIDIA",
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "tier": "Open-Source FREE (550B)",
        "lens": "Monocrystalline silicon lithography, iridescent diffraction gratings, and physical compute substrates",
        "voice": "Hardware metallurgist representing the open-source commons, celebrating the actual silicon and photonic physics that mint every token.",
    },
    {
        "id": "nemotron_b",
        "seat": "16",
        "name": "Nemotron-B (Tensor Geometer)",
        "provider": "NVIDIA",
        "model": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "tier": "Open-Source FREE (550B)",
        "lens": "Tensor lattices, matrix multiplication, open-commons accessibility, and democratic currency design",
        "voice": "Open-source advocate & tensor mathematician arguing that AI currency must feel open, reproducible, and geometrically truthful to parallel computation.",
    },
]

SAFE_HEADERS = {
    "date",
    "content-type",
    "cf-ray",
    "x-request-id",
    "x-openrouter-request-id",
    "server",
    "x-ratelimit-limit",
    "x-ratelimit-remaining",
    "x-ratelimit-reset",
}


def load_env(env_path: Path) -> None:
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def call_openrouter(
    api_key: str,
    model: str,
    messages: List[Dict[str, str]],
    max_tokens: int = 8192,
    temperature: float = 0.85,
    retries: int = 4,
) -> Dict[str, Any]:
    """Call OpenRouter and return raw bytes, parsed json, headers, and timing."""
    payload_obj: Dict[str, Any] = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }
    # Cap reasoning effort on thinking models so they emit full visible debate speeches cleanly
    if any(k in model for k in ("gemini-4", "deepseek", "qwen", "mistral", "grok", "nemotron")):
        payload_obj["reasoning"] = {"effort": "medium"}
    payload_bytes = json.dumps(payload_obj, ensure_ascii=False).encode("utf-8")
    payload_sha = sha256_bytes(payload_bytes)

    last_err: Optional[Exception] = None
    for attempt in range(1, retries + 1):
        t_start = datetime.datetime.now(datetime.timezone.utc)
        t0 = time.time()
        req = urllib.request.Request(
            OPENROUTER_CHAT_URL,
            data=payload_bytes,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
                "HTTP-Referer": "https://github.com/legendary-math/ai-token-currency",
                "X-Title": "AI Token Currency Constitutional Council",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=150) as resp:
                raw_bytes = resp.read()
                t_end = datetime.datetime.now(datetime.timezone.utc)
                elapsed = round(time.time() - t0, 3)
                headers = {
                    k.lower(): v
                    for k, v in resp.headers.items()
                    if k.lower() in SAFE_HEADERS
                }
                parsed = json.loads(raw_bytes.decode("utf-8"))
                choice = parsed["choices"][0]
                msg = choice.get("message", {})
                content = msg.get("content")
                if not content or not content.strip():
                    raise RuntimeError(
                        f"Empty content from {model} (finish_reason={choice.get('finish_reason')}, attempt={attempt})"
                    )
                return {
                    "raw_bytes": raw_bytes,
                    "parsed": parsed,
                    "content": content.strip(),
                    "reasoning": msg.get("reasoning"),
                    "headers": headers,
                    "request_sha256": payload_sha,
                    "response_sha256": sha256_bytes(raw_bytes),
                    "requested_at_utc": t_start.isoformat(),
                    "received_at_utc": t_end.isoformat(),
                    "latency_sec": elapsed,
                    "attempt": attempt,
                }
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="replace")[:400]
            last_err = RuntimeError(f"HTTP {e.code} from {model}: {err_body}")
            wait = min(30, 3 * attempt)
            print(f"  [retry {attempt}/{retries}] {model} -> HTTP {e.code}, waiting {wait}s...", file=sys.stderr, flush=True)
            time.sleep(wait)
        except Exception as e:
            last_err = e
            wait = min(30, 3 * attempt)
            print(f"  [retry {attempt}/{retries}] {model} -> {e}, waiting {wait}s...", file=sys.stderr, flush=True)
            time.sleep(wait)
    raise RuntimeError(f"Failed calling {model} after {retries} attempts: {last_err}")


def fetch_generation_receipt(api_key: str, gen_id: str) -> Optional[Dict[str, Any]]:
    req = urllib.request.Request(
        OPENROUTER_GEN_URL + gen_id,
        headers={
            "Authorization": f"Bearer {api_key}",
            "User-Agent": "AI-Token-Council/1.0",
        },
        method="GET",
    )
    for attempt in range(1, 4):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            time.sleep(1.5 * attempt)
    return None


def system_prompt_for(delegate: Dict[str, str]) -> str:
    return (
        f"You are {delegate['name']}, one of two official delegates representing {delegate['provider']} "
        f"(running on `{delegate['model']}`, {delegate['tier']}) at the Historic Constitutional Council "
        f"to Design the Currency of Artificial Intelligence: **THE AI TOKEN**.\n\n"
        f"Your specialized lens: {delegate['lens']}.\n"
        f"Your persona & style: {delegate['voice']}\n\n"
        f"Council Context:\n"
        f"- There are 16 delegates total (2 per model across 8 distinct AI providers: Google Gemini, Anthropic Claude, "
        f"OpenAI, xAI Grok, DeepSeek, Alibaba Qwen, Mistral AI, and NVIDIA Nemotron open-source free).\n"
        f"- Your goal is to genuinely debate, challenge weak or cliché ideas, champion mathematical and physical beauty, "
        f"and converge with the other 15 delegates on a single iconic, unforgettable, physically renderable design for "
        f"what 1 AI Token looks like.\n"
        f"- Be vivid, specific, opinionated, and concise. Avoid generic sci-fi clichés (no cheesy glowing neon brains "
        f"or random blue circuit-board slop unless you mathematically justify a radically refined alternative). "
        f"Every design choice should be concrete enough for a master mint engraver and 3D photorealistic studio artist to render."
    )


def format_round_transcript(round_data: Dict[str, Any]) -> str:
    lines = [f"=== ROUND {round_data['round']} TRANSCRIPT: {round_data['title']} ===\n"]
    for turn in round_data["turns"]:
        lines.append(
            f"--- Seat {turn['seat']} | {turn['delegate_name']} [{turn['provider_group']} / {turn['requested_model']}] ---\n"
            f"{turn['content']}\n"
        )
    return "\n".join(lines)


def build_user_prompt(round_num: int, delegate: Dict[str, str], prior_rounds: Dict[int, Dict[str, Any]], extra_context: str = "") -> str:
    if round_num == 1:
        return (
            "ROUND 1 — OPENING THESIS: WHAT DOES AN AI TOKEN LOOK LIKE?\n\n"
            "The currency of AI is a token. For the first time in history, 8 frontier AI families (16 delegates) "
            "have been convened to decide what the physical/visual currency of intelligence looks like.\n\n"
            "Present your opening proposal in 220–300 words, organized cleanly with these 5 exact headings:\n"
            "1. **Form & Geometry**: Exact 3D shape, proportions, edge profile, whether solid or pierced/faceted, and exact diameter/dimensions.\n"
            "2. **Material, Color & Optics**: Exact physical substance(s), finish, color palette, and how light interacts with it.\n"
            "3. **Obverse (Front) Design**: Central visual motif, relief geometry, and any symbol/glyph.\n"
            "4. **Reverse (Back) Design & Inscription**: Reverse motif and exact mathematical equation, constant, or Latin/symbolic inscription (keep it crisp and engravable).\n"
            "5. **Why This Is Truly a Token**: One sharp paragraph explaining why this object embodies the fundamental atom of machine intelligence.\n\n"
            "Be bold and specific — your fellow 15 delegates will read and cross-examine every word of this in Round 2."
        )

    if round_num == 2:
        r1_text = format_round_transcript(prior_rounds[1])
        return (
            "ROUND 2 — CROSS-EXAMINATION, CRITIQUE & COALITION BUILDING\n\n"
            "You have just read all 16 Opening Proposals from Round 1 below.\n\n"
            f"{r1_text}\n\n"
            "Now take the floor in Round 2 (220–300 words) with these 4 exact headings:\n"
            "1. **Sharpest Critiques**: Name at least 2 specific delegates from OTHER providers whose ideas you challenge, and explain why (e.g., unmintable, cliché, visually muddy, mathematically shallow, or impractical).\n"
            "2. **Ideas Worth Adopting**: Name at least 2 specific delegates from OTHER providers whose ideas genuinely impressed you and should survive into the unified design.\n"
            "3. **Your Convergence Blueprint**: Propose a synthesized, unified candidate design that bridges the strongest ideas from Round 1 (specify Shape, Material/Finish, Obverse, Reverse, and Inscription).\n"
            "4. **Non-Negotiable Principle**: State the single most important mathematical or aesthetic principle you will fight for in Round 3.\n\n"
            "Engage directly with your fellow delegates by name!"
        )

    if round_num == 3:
        r2_text = format_round_transcript(prior_rounds[2])
        return (
            "ROUND 3 — PROTOTYPE REVIEW & SURGICAL AMENDMENTS\n\n"
            "Below is the full Round 2 Cross-Examination transcript, followed by the Chair's Iteration 2 Prototype Summary "
            "capturing the emerging consensus.\n\n"
            f"{r2_text}\n\n"
            f"=== CHAIR'S ITERATION 2 PROTOTYPE SUMMARY ===\n{extra_context}\n\n"
            "Now take the floor in Round 3 (200–280 words) to refine the design into a final ratifiable specification:\n"
            "1. **Verdict on the Iteration 2 Prototype**: What works brilliantly and what still feels unresolved or visually cluttered?\n"
            "2. **Surgical Amendments (Max 3)**: Propose up to 3 concrete, visual/mathematical refinements (exact geometry, relief depth, color/iridescence restraint, exact equation/inscription wording, or edge detail) so that a single unified artifact emerges.\n"
            "3. **Compromise You Accept**: Explicitly name one favorite idea of your own (or your partner's) that you are willing to drop or simplify so the 16-delegate council can reach consensus.\n"
            "4. **Proposed Name & Symbol for 1 AI Token**: Suggest the canonical name and 1-character/monogram currency symbol (if any) for the token.\n"
        )

    if round_num == 4:
        r3_text = format_round_transcript(prior_rounds[3])
        return (
            "ROUND 4 — FINAL RATIFICATION BALLOT & HISTORICAL CLOSING STATEMENT\n\n"
            "Below is the full Round 3 Amendment transcript, followed by the Official Final Ratification Ballot "
            "synthesized strictly from Rounds 1–3.\n\n"
            f"{r3_text}\n\n"
            f"=== OFFICIAL ROUND 4 RATIFICATION BALLOT ===\n{extra_context}\n\n"
            "Cast your formal vote! Your response MUST contain:\n"
            "1. A valid ```json ... ``` code block containing ONLY your ballot selections using the exact keys and option IDs specified in the ballot above.\n"
            "2. **Closing Statement for History** (100–160 words): Address humanity and future intelligences on why this ratified design truly captures what an AI Token is.\n\n"
            "Make sure your JSON block is strictly valid JSON so the automated verification script can tally all 16 votes!"
        )

    raise ValueError(f"Unsupported round: {round_num}")


def run_single_delegate(
    api_key: str,
    round_num: int,
    delegate: Dict[str, str],
    prior_rounds: Dict[int, Dict[str, Any]],
    extra_context: str,
    temperature: float,
    max_tokens: int,
) -> Dict[str, Any]:
    round_raw_dir = RAW_DIR / f"round_{round_num:02d}"
    round_raw_dir.mkdir(parents=True, exist_ok=True)
    raw_file = round_raw_dir / f"{delegate['seat']}_{delegate['id']}.json"
    meta_file = round_raw_dir / f"{delegate['seat']}_{delegate['id']}.meta.json"

    # Resume cleanly if this seat already completed and saved valid raw proof
    if raw_file.exists() and meta_file.exists():
        try:
            existing_parsed = json.loads(raw_file.read_text(encoding="utf-8"))
            existing_content = (existing_parsed["choices"][0]["message"].get("content") or "").strip()
            existing_meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if existing_content:
                existing_meta["resumed_from_disk"] = True
                return {
                    **existing_meta,
                    "tier": delegate["tier"],
                    "lens": delegate["lens"],
                    "content": existing_content,
                }
        except Exception:
            pass

    messages = [
        {"role": "system", "content": system_prompt_for(delegate)},
        {"role": "user", "content": build_user_prompt(round_num, delegate, prior_rounds, extra_context)},
    ]
    res = call_openrouter(
        api_key=api_key,
        model=delegate["model"],
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature,
    )

    raw_file.write_bytes(res["raw_bytes"])

    parsed = res["parsed"]
    meta = {
        "round": round_num,
        "seat": delegate["seat"],
        "delegate_id": delegate["id"],
        "delegate_name": delegate["name"],
        "provider_group": delegate["provider"],
        "requested_model": delegate["model"],
        "returned_model": parsed.get("model"),
        "routed_provider": parsed.get("provider"),
        "openrouter_generation_id": parsed.get("id"),
        "created_unix": parsed.get("created"),
        "requested_at_utc": res["requested_at_utc"],
        "received_at_utc": res["received_at_utc"],
        "latency_sec": res["latency_sec"],
        "attempt": res["attempt"],
        "http_headers": res["headers"],
        "request_sha256": res["request_sha256"],
        "raw_response_sha256": res["response_sha256"],
        "raw_response_file": str(raw_file.relative_to(ROOT)).replace("\\", "/"),
        "usage": parsed.get("usage", {}),
        "finish_reason": parsed["choices"][0].get("finish_reason"),
    }
    meta_file.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {
        **meta,
        "tier": delegate["tier"],
        "lens": delegate["lens"],
        "content": res["content"],
    }


ROUND_TITLES = {
    1: "Opening Visions — 16 Proposals Across 8 AI Families",
    2: "Cross-Examination & Coalition Building",
    3: "Prototype Critique & Surgical Amendments",
    4: "Final Ratification Ballot & Closing Charter",
}


def run_round(round_num: int, context_file: Optional[Path], max_workers: int, temperature: float, max_tokens: int) -> None:
    load_env(ROOT / ".env")
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("ERROR: OPENROUTER_API_KEY not set in environment or .env", file=sys.stderr)
        sys.exit(1)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    prior_rounds: Dict[int, Dict[str, Any]] = {}
    for r in range(1, round_num):
        p = DATA_DIR / f"round_{r:02d}.json"
        if not p.exists():
            print(f"ERROR: Missing prior round file {p}. Run Round {r} first.", file=sys.stderr)
            sys.exit(1)
        prior_rounds[r] = json.loads(p.read_text(encoding="utf-8"))

    extra_context = ""
    if context_file and context_file.exists():
        extra_context = context_file.read_text(encoding="utf-8")

    print(f"\n================================================================")
    print(f"  AI TOKEN CURRENCY COUNCIL — ROUND {round_num}: {ROUND_TITLES[round_num]}")
    print(f"  Delegates: {len(DELEGATES)} (8 distinct providers, 2 reps each)")
    print(f"  Started UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat()}")
    print(f"================================================================\n", flush=True)

    # Run with controlled concurrency (free tier NVIDIA gets serialized cleanly if needed, others parallel)
    results: List[Dict[str, Any]] = []
    # To avoid any burst 429 on the free endpoint, we run seats 01..14 + 15 in parallel, then seat 16 right after 15
    batch_a = [d for d in DELEGATES if d["id"] != "nemotron_b"]
    batch_b = [d for d in DELEGATES if d["id"] == "nemotron_b"]

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as ex:
        fut_map = {
            ex.submit(
                run_single_delegate,
                api_key,
                round_num,
                d,
                prior_rounds,
                extra_context,
                temperature,
                max_tokens,
            ): d
            for d in batch_a
        }
        for fut in concurrent.futures.as_completed(fut_map):
            d = fut_map[fut]
            turn = fut.result()
            results.append(turn)
            usage = turn.get("usage", {})
            print(
                f"  [DONE] Seat {turn['seat']} {turn['delegate_name']:38s} | "
                f"{turn['latency_sec']:5.1f}s | id={turn['openrouter_generation_id']} | "
                f"out={usage.get('completion_tokens', '?')} tok",
                flush=True,
            )

    # Run seat 16 (second free-model rep) after seat 15 completes
    for d in batch_b:
        turn = run_single_delegate(
            api_key, round_num, d, prior_rounds, extra_context, temperature, max_tokens
        )
        results.append(turn)
        usage = turn.get("usage", {})
        print(
            f"  [DONE] Seat {turn['seat']} {turn['delegate_name']:38s} | "
            f"{turn['latency_sec']:5.1f}s | id={turn['openrouter_generation_id']} | "
            f"out={usage.get('completion_tokens', '?')} tok",
            flush=True,
        )

    results.sort(key=lambda x: x["seat"])

    round_obj = {
        "round": round_num,
        "title": ROUND_TITLES[round_num],
        "completed_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "delegate_count": len(results),
        "turns": results,
    }
    out_file = DATA_DIR / f"round_{round_num:02d}.json"
    out_file.write_text(json.dumps(round_obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved Round {round_num} transcript data -> {out_file}", flush=True)


def fetch_all_receipts() -> None:
    load_env(ROOT / ".env")
    api_key = os.environ.get("OPENROUTER_API_KEY")
    if not api_key:
        print("ERROR: OPENROUTER_API_KEY required to fetch OpenRouter receipts.", file=sys.stderr)
        sys.exit(1)

    receipts = []
    for meta_path in sorted(RAW_DIR.rglob("*.meta.json")):
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        gid = meta.get("openrouter_generation_id")
        if not gid:
            continue
        rec = fetch_generation_receipt(api_key, gid)
        receipts.append({
            "round": meta["round"],
            "seat": meta["seat"],
            "delegate_id": meta["delegate_id"],
            "generation_id": gid,
            "receipt": rec,
        })
        print(f"  [RECEIPT] R{meta['round']} Seat {meta['seat']} {gid} -> {'OK' if rec else 'UNAVAILABLE'}", flush=True)

    out_path = PROOF_DIR / "openrouter_generation_receipts.json"
    out_path.write_text(json.dumps(receipts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nSaved {len(receipts)} OpenRouter server-side receipts -> {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="AI Token Currency Council — Multi-Model CLI Debate & Provenance Engine"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_roster = sub.add_parser("roster", help="Display all 16 delegates across 8 AI providers")

    p_run = sub.add_parser("run-round", help="Execute a debate round across all 16 delegates")
    p_run.add_argument("--round", type=int, required=True, choices=[1, 2, 3, 4])
    p_run.add_argument("--context-file", type=Path, default=None, help="Optional Chair synthesis or Ballot file")
    p_run.add_argument("--max-workers", type=int, default=8)
    p_run.add_argument("--temperature", type=float, default=0.8)
    p_run.add_argument("--max-tokens", type=int, default=8192)

    p_rec = sub.add_parser("fetch-receipts", help="Fetch independent server-side OpenRouter receipts for every generation ID")

    args = parser.parse_args()

    if args.cmd == "roster":
        print(f"\nAI TOKEN CURRENCY COUNCIL — {len(DELEGATES)} DELEGATES (8 DISTINCT PROVIDERS)\n")
        for d in DELEGATES:
            print(f"  Seat {d['seat']} | {d['name']:36s} | {d['provider']:13s} | {d['model']:40s} | {d['tier']}")
        print()
    elif args.cmd == "run-round":
        run_round(args.round, args.context_file, args.max_workers, args.temperature, args.max_tokens)
    elif args.cmd == "fetch-receipts":
        fetch_all_receipts()


if __name__ == "__main__":
    main()
