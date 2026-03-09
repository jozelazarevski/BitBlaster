import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from research_lab import RESEARCH_LAB
tags, tiers, slots_t, slots_f, missing = {}, {}, 0, 0, []
for n, d in RESEARCH_LAB.items():
    tags[d['tag']] = tags.get(d['tag'], 0) + 1
    tiers[d['tier']] = tiers.get(d['tier'], 0) + 1
    if d['slot']: slots_t += 1
    else: slots_f += 1
    if d['prereq'] and d['prereq'] not in RESEARCH_LAB:
        missing.append(f"{n} -> {d['prereq']}")
print(f"Total items: {len(RESEARCH_LAB)}")
print("By category:")
for t in sorted(tags): print(f"  {t}: {tags[t]}")
print("By tier:")
for t in sorted(tiers): print(f"  T{t}: {tiers[t]}")
print(f"Passive (no slot): {slots_f}, Requires slot: {slots_t}")
if missing:
    print(f"BROKEN PREREQS ({len(missing)}):")
    for m in missing: print(f"  {m}")
else:
    print("All prereqs valid!")
