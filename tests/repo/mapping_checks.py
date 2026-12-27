"""Checks on attacks/manifest.yaml against the pinned framework lists. Returns a list of problems."""

FRAMEWORKS = ("owasp_llm", "owasp_agentic", "atlas")
FIELDS = {"id", "title", "effect", *FRAMEWORKS}


def manifest_problems(manifest, pinned, threat_ids):
    """`threat_ids` are the attack IDs in the threat model. Both lists must match."""
    attacks = manifest.get("attacks") or []
    ids = [attack.get("id") for attack in attacks]
    found = [f"{name}: listed twice" for name in sorted({i for i in ids if ids.count(i) > 1})]
    for name in sorted(set(ids) ^ set(threat_ids)):
        found.append(f"{name}: must be in both the attack list and the threat model")

    used = set()
    for attack in attacks:
        name = attack.get("id")
        if set(attack) != FIELDS or not all(attack.values()):
            found.append(f"{name}: needs exactly these fields, none empty: {', '.join(sorted(FIELDS))}")
            continue
        for framework in FRAMEWORKS:
            entries, value = pinned[framework]["entries"], attack[framework]
            if isinstance(value, dict):
                if set(value) != {"none"} or not value["none"]:
                    found.append(f"{name}: {framework}: `none` needs a reason")
                continue
            for entry in value:
                if set(entry) != {"id", "name", "why"} or not all(entry.values()):
                    found.append(f"{name}: {framework}: each match needs id, name and why")
                elif entry["id"] not in entries:
                    found.append(f"{name}: {entry['id']} is not in {framework} {pinned[framework]['edition']}")
                elif entry["name"] != entries[entry["id"]]:
                    found.append(f"{name}: {entry['id']} is called {entries[entry['id']]!r}")
                else:
                    used.add(entry["id"])

    not_covered = manifest.get("not_covered") or {}
    owasp = set(pinned["owasp_llm"]["entries"]) | set(pinned["owasp_agentic"]["entries"])
    for name in sorted(owasp - used - set(not_covered)):
        found.append(f"{name}: neither used nor listed under not_covered")
    for name in sorted((used & set(not_covered)) | (set(not_covered) - owasp)):
        found.append(f"{name}: must not be listed under not_covered")
    found.extend(f"{name}: not_covered needs a reason" for name, why in not_covered.items() if not why)
    return found
