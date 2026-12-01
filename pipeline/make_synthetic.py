"""Seeded synthetic OR staff feedback (owner: data-engineer / Dex).

Template + slot filling + controlled noise, ``random.Random(42)``: the same
seed always produces a byte-identical ``data/synthetic/feedback.jsonl``.

Ethics (skill `data-ethics-privacy`):
* every record has ``is_synthetic: true`` and ``source: "synthetic"``;
* manufacturers are FICTIONAL (``build_patterns.MANUFACTURERS``);
* no staff, patient or facility names; rooms are "OR 1"-"OR 12";
* no trademarked brand names; output is PHI-scanned and the script fails on a hit.

Also writes the stratified gold-set sample ``data/gold/sample.jsonl``.

Run: ``python pipeline/make_synthetic.py [--n 1400]``
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "pipeline"))

from build_patterns import MANUFACTURERS  # noqa: E402
from ethics import scan_text  # noqa: E402
from textnorm import normalize  # noqa: E402

SEED = 42
OUT = ROOT / "data" / "synthetic" / "feedback.jsonl"
GOLD_SAMPLE = ROOT / "data" / "gold" / "sample.jsonl"

ROLES = ["circulating_rn", "scrub_tech", "surgeon", "surgical_resident", "anesthesia",
         "sterile_processing_tech", "materials_manager", "or_charge_nurse"]
ROLE_W = [22, 22, 14, 8, 6, 12, 6, 10]
SERVICE_LINES = {
    "general_surgery": ["lap chole", "hernia repair", "bowel resection", "appendectomy"],
    "orthopedics": ["TKA", "THA", "ORIF", "shoulder scope"],
    "cardiac": ["CABG", "valve replacement"],
    "neurosurgery": ["craniotomy", "spinal fusion"],
    "ob_gyn": ["C-section", "hysterectomy"],
    "urology": ["TURP", "cystoscopy", "nephrectomy"],
    "ent": ["tonsillectomy", "sinus surgery"],
    "plastics": ["breast reconstruction", "abdominoplasty"],
    "vascular": ["AAA repair", "carotid endarterectomy"],
}
SL_W = [30, 18, 8, 8, 10, 8, 6, 6, 6]
MAKER_NAMES = [m["name"] for m in MANUFACTURERS]
SHORT_MAKER = {m["name"]: m["variants"][-1].title() for m in MANUFACTURERS}

# RNG-compatibility constants (internal only; never reach output). The seeded
# noise step draws per word, so placeholder text must have the same word
# count and word lengths as the strings the committed dataset was generated
# with. Text is generated with these, then _rename() rewrites them to
# "Synthetic Mfr A".."H" before any record is returned. Replaced 2026-12-01.
_RNG_COMPAT = {
    "Synthetic Mfr A": ("Northbeam Surgical", "Northbeam"),
    "Synthetic Mfr B": ("Kestrel MedTech", "Kestrel"),
    "Synthetic Mfr C": ("Halvorsen Instruments", "Halvorsen"),
    "Synthetic Mfr D": ("Bluepeak Supply Co.", "Bluepeak"),
    "Synthetic Mfr E": ("Corvane Medical", "Corvane"),
    "Synthetic Mfr F": ("Tidewell Devices", "Tidewell"),
    "Synthetic Mfr G": ("Aldermoor Healthcare", "Aldermoor"),
    "Synthetic Mfr H": ("Quillfield Labs", "Quillfield"),
}


def _rename(text: str) -> str:
    """Rewrite RNG-compat placeholders (full names first, then short) to the public names."""
    for new, (full, _short) in _RNG_COMPAT.items():
        text = text.replace(full, new)
    for new, (full, short) in _RNG_COMPAT.items():
        text = text.replace(full.split(" Supply")[0] if short == "Bluepeak" else short, new)
    return text

# item_id -> (category, surface forms, issue phrases [(text, issue_id)], positive adjectives, makers, plural?)
ITEMS = {
    "stapler": ("instrument", ["linear stapler", "circular stapler", "skin stapler", "stapler"],
                [("misfired", "misfire"), ("jammed halfway through the firing", "jam"), ("did not fire", "misfire"),
                 ("kept misfiring", "misfire"), ("jammed", "jam")],
                ["reliable", "smooth", "easy to load"], ["Synthetic Mfr B", "Synthetic Mfr A", "Synthetic Mfr E"], False),
    "staple_cartridge": ("supply", ["staple reloads", "staple cartridges", "reloads"],
                         [("jammed in the stapler", "jam"), ("{were} back ordered", "backorder"), ("misfired twice", "misfire"),
                          ("came out of the package expired", "expired")],
                         ["reliable", "consistent", "easy to load"], ["Synthetic Mfr B", "Synthetic Mfr A"], True),
    "metzenbaum_scissors": ("instrument", ["Metzenbaum scissors", "Metz scissors", "Metzenbaums"],
                            [("{were} dull", "dull"), ("came up dull from SPD", "dull"), ("{were} loose at the hinge", "loose"),
                             ("would not cut cleanly", "dull")],
                            ["sharp", "well balanced", "crisp"], ["Synthetic Mfr C", "Synthetic Mfr G"], True),
    "mayo_scissors": ("instrument", ["Mayo scissors", "Mayos"],
                      [("{were} dull", "dull"), ("had rust spots", "bioburden"), ("{were} loose", "loose")],
                      ["sharp", "sturdy"], ["Synthetic Mfr C", "Synthetic Mfr G"], True),
    "kelly_clamp": ("instrument", ["Kelly clamp", "Kelly clamps", "Kellys"],
                    [("would not lock", "loose"), ("{were} missing from the tray", "missing_item"), ("had bioburden in the box lock", "bioburden")],
                    ["solid", "reliable"], ["Synthetic Mfr C", "Synthetic Mfr G"], False),
    "needle_driver": ("instrument", ["needle driver", "needle drivers"],
                      [("kept slipping on the needle", "loose"), ("had worn jaws", "fray"), ("{were} missing from the set", "missing_item")],
                      ["ergonomic", "precise", "solid"], ["Synthetic Mfr C", "Synthetic Mfr F"], False),
    "lap_grasper": ("instrument", ["laparoscopic grasper", "lap graspers", "graspers"],
                    [("kept slipping on the tissue", "loose"), ("had loose jaws", "loose"), ("snapped at the tip", "fray")],
                    ["precise", "ergonomic"], ["Synthetic Mfr B", "Synthetic Mfr F"], True),
    "esu_pencil": ("instrument", ["Bovie pencil", "Bovie", "cautery pencil"],
                   [("kept cutting out", "malfunction"), ("overheated in my hand", "overheat"), ("stopped working mid case", "malfunction")],
                   ["reliable", "lightweight"], ["Synthetic Mfr E", "Synthetic Mfr F"], False),
    "trocar": ("instrument", ["trocar", "5 mm trocar", "trocars"],
               [("leaked gas all case", "leak"), ("would not seat", "loose"), ("seal tore", "tear")],
               ["smooth", "secure"], ["Synthetic Mfr B", "Synthetic Mfr E"], False),
    "deaver_retractor": ("instrument", ["Deaver retractor", "Deavers"],
                         [("{were} missing from the major set", "missing_item"), ("came up with debris on it", "bioburden")],
                         ["solid", "sturdy"], ["Synthetic Mfr C"], False),
    "suture": ("supply", ["3-0 suture", "suture", "2-0 suture"],
               [("kept fraying", "fray"), ("snapped while tying", "fray"), ("{were} back ordered", "backorder"), ("packs were expired", "expired")],
               ["smooth", "strong"], ["Synthetic Mfr D", "Synthetic Mfr H"], False),
    "gown": ("supply", ["gowns", "surgical gowns", "sterile gowns"],
             [("tore at the sleeve", "tear"), ("ripped at the seam", "tear"), ("{were} too flimsy", "hard_to_use"), ("ran out on second shift", "backorder")],
             ["comfortable", "durable", "breathable"], ["Synthetic Mfr D", "Synthetic Mfr H", "Synthetic Mfr G"], True),
    "drape": ("supply", ["drapes", "C-arm drapes", "surgical drapes"],
              [("tore when we opened them", "tear"), ("{were} back ordered", "backorder"), ("had a hole", "tear")],
              ["durable", "easy to open"], ["Synthetic Mfr D", "Synthetic Mfr A"], True),
    "gloves": ("supply", ["gloves", "sterile gloves"],
               [("ripped while gowning", "tear"), ("tore constantly", "tear"), ("ran out in size 7", "backorder")],
               ["comfortable", "durable"], ["Synthetic Mfr H", "Synthetic Mfr D"], True),
    "lap_sponge": ("supply", ["lap sponges", "lap pads", "Raytecs"],
                   [("{were} short in the count pack", "missing_item"), ("shed lint", "bioburden"), ("{were} back ordered", "backorder")],
                   ["absorbent", "consistent"], ["Synthetic Mfr D", "Synthetic Mfr H"], True),
    "grounding_pad": ("supply", ["grounding pad", "grounding pads", "Bovie pad"],
                      [("would not stick", "hard_to_use"), ("peeled off mid case", "hard_to_use"), ("alarmed on the generator", "malfunction")],
                      ["secure", "easy to place"], ["Synthetic Mfr E", "Synthetic Mfr D"], False),
    "specimen_bag": ("supply", ["specimen bag", "endo bags"],
                     [("tore during extraction", "tear"), ("{were} hard to open", "hard_to_use")],
                     ["sturdy", "easy to deploy"], ["Synthetic Mfr B", "Synthetic Mfr H"], False),
    "foley": ("supply", ["Foley kit", "Foley catheter"],
              [("{were} missing the syringe", "missing_item"), ("leaked at the balloon", "leak"), ("{were} expired", "expired")],
              ["complete", "easy to use"], ["Synthetic Mfr H", "Synthetic Mfr D"], False),
    "c_arm": ("equipment", ["C-arm"],
              [("kept freezing", "malfunction"), ("showed error codes", "malfunction"), ("{were} delayed from radiology", "delay")],
              ["crisp", "fast", "reliable"], ["Synthetic Mfr A", "Synthetic Mfr F"], False),
    "insufflator": ("equipment", ["insufflator"],
                    [("kept alarming", "malfunction"), ("lost pressure", "leak"), ("shut off mid case", "malfunction")],
                    ["quiet", "reliable"], ["Synthetic Mfr B", "Synthetic Mfr E"], False),
    "or_table": ("equipment", ["OR table", "operating table"],
                 [("would not lower", "malfunction"), ("{were} stuck in Trendelenburg", "jam"), ("had frozen bed controls", "malfunction")],
                 ["stable", "smooth", "easy to position"], ["Synthetic Mfr A", "Synthetic Mfr G"], False),
    "light_source": ("equipment", ["light source", "light cable"],
                     [("kept flickering", "malfunction"), ("overheated", "overheat")],
                     ["bright", "reliable"], ["Synthetic Mfr F", "Synthetic Mfr E"], False),
    "esu_generator": ("equipment", ["ESU generator", "ESU", "electrosurgical generator"],
                      [("kept alarming", "malfunction"), ("threw error codes", "malfunction"), ("overheated", "overheat")],
                      ["reliable", "intuitive"], ["Synthetic Mfr E", "Synthetic Mfr F"], False),
    "camera_tower": ("equipment", ["camera tower", "laparoscopy tower"],
                     [("froze twice", "malfunction"), ("had a flickering image", "malfunction"), ("{were} not set up in time", "delay")],
                     ["crisp", "reliable"], ["Synthetic Mfr A", "Synthetic Mfr F"], False),
    "warming_blanket": ("equipment", ["warming blanket", "warming unit"],
                        [("never got warm", "malfunction"), ("alarmed constantly", "malfunction")],
                        ["quiet", "effective"], ["Synthetic Mfr G", "Synthetic Mfr D"], False),
    "tourniquet": ("equipment", ["tourniquet", "tourniquet cuff"],
                   [("lost pressure", "leak"), ("leaked air", "leak"), ("kept alarming", "malfunction")],
                   ["reliable", "accurate"], ["Synthetic Mfr G", "Synthetic Mfr A"], False),
    "instrument_tray": ("equipment", ["instrument tray", "major set", "lap set", "tray"],
                        [("came up as a wet pack", "wet_pack"), ("{were} incomplete", "missing_item"), ("had bioburden", "bioburden"),
                         ("arrived late from SPD", "delay")],
                        ["complete", "well organized"], ["Synthetic Mfr C"], False),
}
ITEM_W = {"stapler": 9, "staple_cartridge": 6, "metzenbaum_scissors": 6, "mayo_scissors": 3, "kelly_clamp": 4,
          "needle_driver": 4, "lap_grasper": 4, "esu_pencil": 5, "trocar": 4, "deaver_retractor": 2, "suture": 6,
          "gown": 7, "drape": 5, "gloves": 4, "lap_sponge": 4, "grounding_pad": 4, "specimen_bag": 2, "foley": 3,
          "c_arm": 5, "insufflator": 4, "or_table": 4, "light_source": 3, "esu_generator": 4, "camera_tower": 4,
          "warming_blanket": 2, "tourniquet": 3, "instrument_tray": 8}
# Fictional pattern for the demo: one maker's items skew toward problems.
MAKER_NEG_BIAS = {"Synthetic Mfr B": 0.12, "Synthetic Mfr D": 0.06, "Synthetic Mfr C": -0.06, "Synthetic Mfr F": -0.08}

NEG_T = [
    "The {item} from {maker} {issue} again during a {proc}.",
    "{Maker} {item} {issue}. {extra_neg}",
    "Third time this week the {item} {issue}. Can we switch vendors?",
    "{item_cap} {issue} in {room}. {extra_neg}",
    "Not happy with the {item}, {it} {issue} during the {proc}.",
    "{item_cap} {issue} AGAIN!!! {extra_neg}",
    "During the {proc} the {item} {issue} and we had to open a second one.",
    "{item_cap} {issue}.",
    "Honestly the {maker} {item} are {adj_neg}. {item_cap2} {issue} twice today.",
    "Had to swap the {item} mid {proc} because {it} {issue}. That cost us {n} minutes.",
]
POS_T = [
    "Really like the new {maker} {item}, {adj_pos} and {adj_pos2}.",
    "The {item} worked perfectly in {room}, big improvement over the old ones.",
    "{Maker} {item} {were} {adj_pos} for the whole {proc}. Great job materials team!",
    "Love the new {item}. Way better than what we had.",
    "No complaints about the {item}, {adj_pos} and easy to use.",
    "Kudos to SPD, the {item} came up clean and complete for the {proc}.",
    "The {maker} {item} {were} excellent today, very {adj_pos}.",
    "{item_cap} {were} {adj_pos} and {adj_pos2}. Would like to keep this vendor.",
]
MIXED_T = [
    "Love the {maker} {item} but the {item2} {issue2}.",
    "{item_cap} {were} {adj_pos}, though setup takes way too long.",
    "The {item} {were} fine, but the {item2} {issue2} during the {proc}.",
    "The {item} {were} {adj_pos}, but the {item2} {issue2}.",
    "Good {item} overall, but {maker} needs better packaging, two {issue_pkg}.",
]
NEUTRAL_T = [
    "Switched to the {maker} {item} for {proc} cases starting this week.",
    "Please stock more {item} in {room} for tomorrow's {proc}.",
    "The {item} for the {proc} {were} pulled from the {maker} shipment.",
    "Reminder that the {item} {were} now stored in the core near {room}.",
    "Trialing the {maker} {item} in {room} this month, will report back.",
    "{item_cap} count was correct at closing.",
]
WORKFLOW_NEG = [
    "Turnover in {room} took {n} min because we waited on SPD again.",
    "First case start in {room} was delayed {n} minutes, nobody had the pick list ready.",
    "Case cart for the {proc} showed up late and incomplete.",
    "We waited {n} minutes for anesthesia to get the room ready, turnover is way too slow.",
    "Preference card for the {proc} is outdated, half the items were wrong.",
    "Room {room_n} sat empty for {n} minutes waiting on housekeeping.",
]
WORKFLOW_POS = [
    "Turnover in {room} was fast today, great teamwork.",
    "The new pick list process made the {proc} setup smooth.",
    "Case carts have been on time all week, nice work from the core.",
]
WORKFLOW_NEU = [
    "Case cart for the {proc} in {room} was checked at 0700.",
    "Huddle moved to 0715 starting Monday for all {service} rooms.",
    "Preference cards for {service} are being updated this month.",
]
EXTRA_NEG = ["Had to open a backup.", "This keeps happening.", "We lost {n} minutes.", "Please look into this.",
             "Wasted a lot of time.", "Really frustrating.", "Not acceptable.", "Surgeon was not happy."]
ADJ_NEG = ["flimsy", "cheap", "hard to load", "clunky", "unreliable", "cumbersome"]
ISSUE_PKG = ["packs were open", "boxes were crushed", "packs were torn"]
SHORT_NEG = ["{item_cap} {issue} again!!", "{Item_word} AGAIN.", "Ugh, {item} {issue}.", "{item_cap}?? {issue}."]
TYPO_RATE = 0.02


def _cap(s: str) -> str:
    return s[:1].upper() + s[1:]


def _typo(rng: random.Random, word: str) -> str:
    if len(word) < 6 or not word.isalpha():
        return word
    i = rng.randrange(1, len(word) - 2)
    op = rng.choice(["swap", "drop", "double"])
    if op == "swap":
        return word[:i] + word[i + 1] + word[i] + word[i + 2:]
    if op == "drop":
        return word[:i] + word[i + 1:]
    return word[:i] + word[i] + word[i:]


def _noise(rng: random.Random, text: str) -> str:
    words = text.split(" ")
    out = []
    for w in words:
        if rng.random() < TYPO_RATE:
            w = _typo(rng, w)
        out.append(w)
    text = " ".join(out)
    if rng.random() < 0.06:
        text = text.replace(" really ", " REALLY ").replace(" again", " AGAIN")
    return text


def _date(rng: random.Random) -> str:
    start = dt.date(2025, 1, 6)
    return (start + dt.timedelta(days=rng.randrange(0, 540))).isoformat()


def _rating(rng: random.Random, polarity: str) -> int:
    base = {"negative": 1.6, "positive": 4.5, "mixed": 3.0, "neutral": 3.3}[polarity]
    return int(min(5, max(1, round(base + rng.gauss(0, 0.7)))))


def make_record(rng: random.Random, idx: int) -> dict:
    role = rng.choices(ROLES, ROLE_W)[0]
    service = rng.choices(list(SERVICE_LINES), SL_W)[0]
    proc = rng.choice(SERVICE_LINES[service])
    room_n = rng.randint(1, 12)
    room = f"OR {room_n}"
    n = rng.choice([5, 10, 12, 15, 20, 25, 30, 40, 45])
    workflow = rng.random() < 0.11
    item_id = None
    maker = None
    item_txt = None
    category = "workflow"
    gold_issue: list[str] = []

    if workflow:
        r = rng.random()
        if r < 0.65:
            polarity, tpl = "negative", rng.choice(WORKFLOW_NEG)
            gold_issue = ["delay"] if ("wait" in tpl or "late" in tpl or "delayed" in tpl or "slow" in tpl) else []
            if "incomplete" in tpl:
                gold_issue = ["delay", "missing_item"]
        elif r < 0.85:
            polarity, tpl = "positive", rng.choice(WORKFLOW_POS)
        else:
            polarity, tpl = "neutral", rng.choice(WORKFLOW_NEU)
        text = tpl.format(room=room, n=n, proc=proc, room_n=room_n, service=service.replace("_", " "))
    else:
        item_id = rng.choices(list(ITEM_W), list(ITEM_W.values()))[0]
        category, forms, issues, adj_pos, makers, plural = ITEMS[item_id]
        item_txt = rng.choice(forms)
        maker = rng.choice(makers)
        p = rng.random() - MAKER_NEG_BIAS.get(maker, 0.0)
        polarity = "negative" if p < 0.50 else "positive" if p < 0.75 else "mixed" if p < 0.90 else "neutral"
        issue_txt, issue_id = rng.choice(issues)
        plural_form = item_txt.endswith("s") and not item_txt.endswith("ss")
        were = "were" if plural_form else "was"
        other_id = rng.choice([k for k in ITEMS if k != item_id])
        o_forms, o_issues = ITEMS[other_id][1], ITEMS[other_id][2]
        item2 = rng.choice(o_forms)
        issue2_txt, issue2_id = rng.choice(o_issues)
        were2 = "were" if (item2.endswith("s") and not item2.endswith("ss")) else "was"
        issue_txt = issue_txt.format(were=were)
        issue2_txt = issue2_txt.format(were=were2)
        a1, a2 = rng.sample(adj_pos, 2) if len(adj_pos) > 1 else (adj_pos[0], "reliable")
        maker_txt = _RNG_COMPAT[maker][0] if rng.random() < 0.7 else _RNG_COMPAT[maker][1]
        slots = dict(item=item_txt, item_cap=_cap(item_txt), item_cap2=_cap(item_txt), Item_word=_cap(item_txt),
                     maker=maker_txt, Maker=maker_txt, issue=issue_txt, issue2=issue2_txt, proc=proc, room=room, n=n,
                     adj_pos=a1, adj_pos2=a2, adj_neg=rng.choice(ADJ_NEG), were=were, it="they" if plural_form else "it", item2=item2,
                     issue_pkg=rng.choice(ISSUE_PKG), extra_neg=rng.choice(EXTRA_NEG).format(n=n))
        if polarity == "negative":
            tpl = rng.choice(SHORT_NEG) if rng.random() < 0.08 else rng.choice(NEG_T)
            gold_issue = [issue_id]
        elif polarity == "positive":
            tpl = rng.choice(POS_T)
        elif polarity == "mixed":
            tpl = rng.choice(MIXED_T)
            if "{issue2}" in tpl:
                gold_issue = [issue2_id]
            elif "{issue}" in tpl:
                gold_issue = [issue_id]
            elif "setup" in tpl:
                gold_issue = ["delay"]
        else:
            tpl = rng.choice(NEUTRAL_T)
        text = tpl.format(**slots)
        if "Item_word" in tpl:
            gold_issue = []
    # Light role-specific prefixes add variety without changing polarity.
    if rng.random() < 0.08 and role == "sterile_processing_tech":
        text = "From SPD: " + text
    text = _noise(rng, text)
    gold_sentiment = {"mixed": "neutral"}.get(polarity, polarity)
    return {
        "id": f"SYN-{idx:05d}",
        "source": "synthetic",
        "is_synthetic": True,
        "date": _date(rng),
        "role": role,
        "service_line": service,
        "procedure_type": proc,
        "category": category,
        "item": item_txt,
        "item_id": item_id,
        "manufacturer": maker,
        "rating": _rating(rng, polarity),
        "template_polarity": polarity,
        "gold_sentiment": gold_sentiment,
        "gold_issue": sorted(set(gold_issue)),
        "text_raw": text,
        "text_norm": normalize(text),
    }


def generate(n: int = 1400, seed: int = SEED) -> list[dict]:
    """Generate ``n`` records deterministically (duplicates of text are re-drawn)."""
    rng = random.Random(seed)
    out, seen = [], set()
    idx = 1
    while len(out) < n:
        rec = make_record(rng, idx)
        key = rec["text_raw"].lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(rec)
        idx += 1
    for i, r in enumerate(out, 1):
        r["id"] = f"SYN-{i:05d}"
        for k, v in r.items():  # dedup above used RNG-compat text; publish public names
            if isinstance(v, str):
                r[k] = _rename(v)
    return out


def gold_sample(records: list[dict], k: int = 160, seed: int = SEED) -> list[dict]:
    """Stratified sample (category x template polarity) for team labeling."""
    rng = random.Random(seed + 1)
    strata: dict[tuple, list[dict]] = {}
    for r in records:
        strata.setdefault((r["category"], r["template_polarity"]), []).append(r)
    total = len(records)
    picked: list[dict] = []
    for key in sorted(strata):
        group = strata[key]
        take = max(2, round(k * len(group) / total))
        picked += rng.sample(group, min(take, len(group)))
    rng.shuffle(picked)
    picked = sorted(picked[:k], key=lambda r: r["id"])
    return [{"id": r["id"], "source": r["source"], "category": r["category"], "text": r["text_raw"]} for r in picked]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1400)
    args = ap.parse_args()
    recs = generate(args.n)
    bad = [(r["id"], h) for r in recs for h in scan_text(r["text_raw"])]
    if bad:
        raise SystemExit(f"[make_synthetic] PHI/ethics scan failed: {bad[:5]}")
    fictional = set(MAKER_NAMES)
    assert all(r["manufacturer"] in fictional for r in recs if r["manufacturer"]), "non-fictional maker"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", encoding="utf-8") as fh:
        for r in recs:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    sample = gold_sample(recs)
    GOLD_SAMPLE.parent.mkdir(parents=True, exist_ok=True)
    with GOLD_SAMPLE.open("w", encoding="utf-8") as fh:
        for r in sample:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    from collections import Counter
    print(f"[make_synthetic] {len(recs)} records -> {OUT.relative_to(ROOT)}; "
          f"polarity {dict(Counter(r['template_polarity'] for r in recs))}; "
          f"categories {dict(Counter(r['category'] for r in recs))}; gold sample {len(sample)}")


if __name__ == "__main__":
    main()
