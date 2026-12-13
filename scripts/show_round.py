import json
import sys
from pathlib import Path

r = int(sys.argv[1])
p = Path(__file__).resolve().parent.parent / "data" / f"round_{r:02d}.json"
d = json.loads(p.read_text(encoding="utf-8"))
out_md = Path(__file__).resolve().parent.parent / "data" / f"round_{r:02d}_readable.md"
lines = [f"# Round {r}: {d['title']}\n"]
for t in d["turns"]:
    lines.append(f"## Seat {t['seat']} — {t['delegate_name']} (`{t['requested_model']}`)\n")
    lines.append(t["content"].strip() + "\n")
out_md.write_text("\n".join(lines), encoding="utf-8")
print(f"Wrote {out_md} ({len(lines)} sections)")
