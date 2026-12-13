#!/usr/bin/env python3
"""Parse and mathematically tally the official Round 4 ratification ballots."""

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R4_PATH = ROOT / "data" / "round_04.json"
OUT_PATH = ROOT / "data" / "vote_tally.json"

KEYS = [
    "aperture_orientation",
    "material_and_accent",
    "obverse_field",
    "reverse_motif",
    "inscription_and_edge",
    "canonical_symbol_and_name",
    "ratify_unified_charter",
]

data = json.loads(R4_PATH.read_text(encoding="utf-8"))

ballots = []
tallies = {k: Counter() for k in KEYS}
by_option = {k: defaultdict(list) for k in KEYS}

for turn in data["turns"]:
    content = turn["content"]
    m = re.search(r"```json\s*(\{.*?\})\s*```", content, re.DOTALL)
    if not m:
        m = re.search(r"(\{[^{}]*\"ratify_unified_charter\"[^{}]*\})", content, re.DOTALL)
    parsed_vote = None
    if m:
        try:
            parsed_vote = json.loads(m.group(1))
        except Exception as e:
            print(f"[WARN] Seat {turn['seat']} {turn['delegate_name']} JSON parse error: {e}")
    else:
        print(f"[WARN] Seat {turn['seat']} {turn['delegate_name']} NO JSON BLOCK FOUND! finish_reason={turn.get('finish_reason')}")

    ballots.append({
        "seat": turn["seat"],
        "delegate_id": turn["delegate_id"],
        "delegate_name": turn["delegate_name"],
        "provider": turn["provider_group"],
        "model": turn["requested_model"],
        "openrouter_generation_id": turn["openrouter_generation_id"],
        "finish_reason": turn.get("finish_reason"),
        "vote": parsed_vote,
    })
    if parsed_vote:
        for k in KEYS:
            val = parsed_vote.get(k)
            if val is not None:
                tallies[k][val] += 1
                by_option[k][val].append(turn["delegate_name"])

summary = {
    "total_delegates": len(data["turns"]),
    "valid_ballots": sum(1 for b in ballots if b["vote"] is not None),
    "winners": {},
    "tallies": {},
    "ballots": ballots,
}

print("\n=== OFFICIAL ROUND 4 RATIFICATION TALLY ===\n")
for k in KEYS:
    ordered = tallies[k].most_common()
    winner, count = ordered[0] if ordered else (None, 0)
    summary["winners"][k] = {"winner": winner, "votes": count, "out_of": summary["valid_ballots"]}
    summary["tallies"][k] = [
        {"option": opt, "votes": cnt, "delegates": by_option[k][opt]}
        for opt, cnt in ordered
    ]
    print(f"[{k}] -> WINNER: {winner} ({count}/{summary['valid_ballots']})")
    for opt, cnt in ordered:
        print(f"    {opt:32s}: {cnt:2d}  ({', '.join(by_option[k][opt])})")
    print()

OUT_PATH.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
print(f"Saved tally -> {OUT_PATH}")
