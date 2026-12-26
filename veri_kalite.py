"""Read-only source audit and fail-closed rating boundary. No facility data is published."""
import argparse
import collections
import hashlib
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASELINE = ROOT / "veri-kalite-taban.json"


def puan_sayi(value):
    """Finite 0..5, including real zero; reject bool, malformed and missing values."""
    if isinstance(value, bool) or not isinstance(value, (str, int, float)):
        return None
    if isinstance(value, str):
        value = value.strip()
        if not re.fullmatch(r"[+-]?[0-9]+(?:[.,][0-9]+)?", value):
            return None
        value = value.replace(",", ".")
    try:
        number = float(value)
    except (ValueError, OverflowError):
        return None
    return number if math.isfinite(number) and 0 <= number <= 5 else None


def kayit_puani(row):
    return None if row.get("u") else puan_sayi(row.get("p"))


def puanli_kayit(row):
    """Copy for derived output; retain source row unchanged and never invent a score."""
    out = dict(row)
    number = kayit_puani(row)
    if number is None:
        invalid = row.get("puan_durumu") == "gecersiz" or (row.get("p") not in (None, "") and puan_sayi(row.get("p")) is None)
        out.update(p="", u=1, puan_durumu="gecersiz" if invalid else "bilinmiyor")
        out.pop("s", None)
    elif not isinstance(out.get("p"), str):
        out["p"] = str(number)
    return out


def canonical(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)


def malformed_rating_digest(value):
    """Private evidence of exact JSON value and type, including non-finite numbers."""
    evidence = json.dumps([type(value).__name__, value], ensure_ascii=False,
                          sort_keys=True, separators=(",", ":"), allow_nan=True)
    return hashlib.sha256(evidence.encode("utf-8")).hexdigest()


def inspect_files(directory):
    """Report unresolved identity/label conflicts; inspect no external source."""
    issues, source_hashes = [], {}
    memberships = collections.defaultdict(set)
    groups = collections.Counter()
    district_counts = collections.Counter()
    rated = collections.Counter()
    docs = sorted(Path(directory).glob("*.json"), key=lambda p: p.name)
    if not docs:
        raise ValueError("No province JSON files")
    for path in docs:
        raw = path.read_bytes()
        doc = json.loads(raw)
        source_hashes[path.name] = hashlib.sha256(raw).hexdigest()
        province = doc["il"]
        pool, member = {}, collections.defaultdict(set)
        def add(kind, **fields):
            issues.append(dict(kind=kind, source=path.name, province=province, **fields))
        for collection in ("ek", "I"):
            for index, row in enumerate(doc.get(collection, [])):
                identity = row.get("id")
                ref = dict(collection=collection, index=index, identity=identity)
                value = row.get("p")
                if value is not None and value != "" and puan_sayi(value) is None:
                    rated["invalid"] += 1
                    add("invalid_rating", **ref, rating_value_sha256=malformed_rating_digest(value))
                elif row.get("u") or value is None or value == "":
                    rated["unknown"] += 1
                else:
                    rated["valid"] += 1
                if not isinstance(identity, str) or not identity:
                    add("missing_identity", **ref)
                    continue
                if identity in pool:
                    add("duplicate_pool_identity", **ref, previous=pool[identity][1], record_district=row.get("c"), previous_district=pool[identity][0].get("c"))
                pool[identity] = (row, ref)
                if collection == "I":
                    memberships[identity].add((province, path.name))
        for guide, meta in sorted(doc.get("rehberler", {}).items()):
            if meta.get("tur") != "ilce":
                continue
            expected = meta.get("ilce")
            seen = set()
            for position, identity in enumerate(meta.get("ids", [])):
                district_counts[(province, guide, "memberships")] += 1
                if identity in seen:
                    add("duplicate_guide_membership", guide=guide, identity=identity, position=position)
                seen.add(identity)
                if identity not in pool:
                    add("missing_guide_identity", guide=guide, identity=identity, position=position)
                    continue
                row, ref = pool[identity]
                actual = row.get("c")
                if actual != expected:
                    add("district_conflict", guide=guide, position=position, guide_district=expected, record_district=actual, **ref)
                    district_counts[(province, guide, "conflicts")] += 1
                member[identity].add(guide)
        for identity, guides in sorted(member.items()):
            if len(guides) > 1:
                add("multiple_district_guides", identity=identity, guides=sorted(guides))
    for identity, sources in sorted(memberships.items()):
        if len({p for p, _ in sources}) > 1:
            issues.append(dict(kind="multiple_provinces", identity=identity, sources=sorted(sources)))
    # Order includes precise references; hash changes on changed unresolved identities,
    # not merely on a count change. Individual records stay in local output only.
    issues.sort(key=canonical)
    for issue in issues:
        groups[issue["kind"]] += 1
    digest = hashlib.sha256(canonical(issues).encode("utf-8")).hexdigest()
    district_summary = []
    for (province, guide, kind), count in sorted(district_counts.items()):
        if kind == "conflicts":
            district_summary.append(dict(province=province, guide=guide, conflicts=count, memberships=district_counts[(province, guide, "memberships")]))
    summary = dict(schema=1, provinces=len(docs), issue_counts=dict(sorted(groups.items())), district_conflicts=district_summary, rating_counts=dict(sorted(rated.items())), unresolved_sha256=digest)
    return summary, issues, source_hashes


def baseline_key(summary):
    return {k: summary[k] for k in ("schema", "provinces", "issue_counts", "district_conflicts", "unresolved_sha256")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=ROOT / "data" / "iller")
    parser.add_argument("--check", action="store_true", help="Fail if known unresolved issue references changed")
    parser.add_argument("--local-review", type=Path, help="New file outside repository; internal refs, no names/contact/coordinates")
    args = parser.parse_args()
    summary, issues, hashes = inspect_files(args.data_dir)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    if args.local_review:
        target = args.local_review.resolve()
        if target.is_relative_to(ROOT) or target.exists() or not target.parent.is_dir():
            parser.error("Review must be a new file outside the repository in an existing folder")
        with target.open("x", encoding="utf-8") as file:
            json.dump(dict(summary=summary, source_sha256=hashes, issues=issues), file, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False)
            file.write("\n")
    if args.check:
        expected = json.loads(BASELINE.read_text(encoding="utf-8"))
        if baseline_key(summary) != expected:
            parser.exit(1, "Unresolved data issues differ from the known baseline; review explicitly before deployment.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
