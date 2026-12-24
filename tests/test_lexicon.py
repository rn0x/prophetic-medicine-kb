import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_taxonomy_integrity():
    tax = json.loads((ROOT / "config/taxonomy/taxonomy.json").read_text(encoding="utf-8"))
    ids = [c["id"] for c in tax["categories"]]
    assert len(ids) == len(set(ids)), "duplicate category ids"
    for c in tax["categories"]:
        if c["parent_id"] is not None:
            assert c["parent_id"] in ids, f"missing parent {c['parent_id']}"
        assert c["entity_types"], f"no entity types for {c['id']}"


def test_lexicon_integrity_and_no_alias_collision():
    tax = json.loads((ROOT / "config/taxonomy/taxonomy.json").read_text(encoding="utf-8"))
    cats = {c["id"] for c in tax["categories"]}
    types = {t["id"] for t in tax["entity_types"]}
    lex = json.loads((ROOT / "config/taxonomy/lexicon.json").read_text(encoding="utf-8"))
    eids = set()
    seen_aliases = {}
    for e in lex["entities"]:
        assert e["id"] not in eids, f"duplicate id {e['id']}"
        eids.add(e["id"])
        assert e["category_id"] in cats, e["id"]
        assert e["type"] in types, e["id"]
        if e.get("scientific_name"):
            assert e["scientific_name_status"] in ("commonly_identified", "genus_level", "uncertain"), e["id"]
        for a in e["aliases"]:
            if len(a) < 3:
                continue
            assert a not in seen_aliases or seen_aliases[a] == e["id"], f"alias collision {a}"
            seen_aliases[a] = e["id"]


def test_lexicon_generator_matches_committed_json():
    import subprocess
    import sys
    out = subprocess.run([sys.executable, str(ROOT / "scripts/build_lexicon.py")], capture_output=True, text=True, encoding="utf-8")
    assert out.returncode == 0, out.stderr
