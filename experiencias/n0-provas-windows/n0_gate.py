"""Pure N0 evidence gate. Does not register, activate, execute or publish motors."""
import re
import unicodedata


def canonical_name(value):
    s = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def exact_collision(proposed, known):
    existing = {canonical_name(x) for x in known}
    return [p for p in proposed if canonical_name(p) in existing]


def evaluate(archives, scans, motors, approved_next_level=False):
    errors = []
    if len(archives) != 46 or len({a.get("id") for a in archives}) != 46:
        errors.append("expected 46 uniquely identified original archives")
    if any(not a.get("sha_verified") for a in archives):
        errors.append("archive integrity missing")
    if len(scans) != 46 or {s.get("id") for s in scans} != {a.get("id") for a in archives}:
        errors.append("native study coverage incomplete")
    if any(s.get("error") for s in scans):
        errors.append("native scan error")
    if len(motors) != 36 or len({m.get("slug") for m in motors}) != 36:
        errors.append("expected 36 N0 candidates")
    if any(m.get("active") for m in motors):
        errors.append("candidate automatically activated")
    if any(not m.get("registered_candidate") or not m.get("proof_complete") for m in motors):
        errors.append("candidate registration or local proof incomplete")
    rejected = [m.get("slug") for m in motors if not m.get("approved")]
    if rejected:
        errors.append("local proof not passed for every N0 candidate")
    return {"gate_passed": not errors, "blockers": errors, "rejected": rejected,
            "can_begin_level1": not errors and approved_next_level,
            "automatic_promotion": False}
