"""Work with the pinned framework lists in mappings/.

python -m scripts.frameworks snapshot   rebuild the lists from their pinned sources (network)
python -m scripts.frameworks upstream   check the pinned lists and look for newer releases (network)
python -m scripts.frameworks render     rewrite docs/framework-mapping.md from attacks/manifest.yaml
"""
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "attacks/manifest.yaml"
DOCUMENT = ROOT / "docs/framework-mapping.md"
FRAMEWORKS = {
    "owasp_llm": ROOT / "mappings/owasp-llm-2026.json",
    "owasp_agentic": ROOT / "mappings/owasp-agentic-2026.json",
    "atlas": ROOT / "mappings/atlas-2026.12.json",
}
ATLAS_MAIN = "https://raw.githubusercontent.com/mitre-atlas/atlas-data/main/dist"
OWASP_LLM_MAIN = "https://raw.githubusercontent.com/GenAI-Security-Project/GenAI-LLM-Top10/main/README.md"


def load():
    """Return (manifest, {framework: pinned list})."""
    pinned = {key: json.loads(path.read_text()) for key, path in FRAMEWORKS.items()}
    return yaml.safe_load(MANIFEST.read_text()), pinned


# --- Building the lists from their sources -------------------------------------------------------


def atlas_entries(text):
    """{technique ID: name}. A sub-technique's name is "Parent: Child", as on the ATLAS site."""
    techniques = yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))["techniques"]
    names = {}
    for key in sorted(techniques):
        parent = key.rsplit(".", 1)[0] if key.count(".") == 2 else None
        name = techniques[key]["name"]
        names[key] = f"{techniques[parent]['name']}: {name}" if parent else name
    return names


def owasp_llm_entries(text):
    """{ID: name} from the numbered list in the project's README."""
    return dict(re.findall(r"^\d+\. \*\*(LLM\d\d:\d{4}) (.+?)\*\*$", text, re.MULTILINE))


BUILDERS = {"atlas": atlas_entries, "owasp_llm": owasp_llm_entries}


def fetch(url, attempts=4):
    """Retry server errors, so that a red run means a real change. Any other error fails at once."""
    for attempt in range(1, attempts + 1):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code < 500 or attempt == attempts:
                raise
            time.sleep(2**attempt)


def built_from_source(key, pinned):
    content = fetch(pinned["source"])
    digest = hashlib.sha256(content).hexdigest()
    if digest != pinned["source_sha256"]:
        raise ValueError(f"{key}: source has SHA-256 {digest}, not {pinned['source_sha256']}")
    return BUILDERS[key](content.decode())


def snapshot():
    for key in BUILDERS:
        pinned = json.loads(FRAMEWORKS[key].read_text())
        pinned["entries"] = built_from_source(key, pinned)
        FRAMEWORKS[key].write_text(json.dumps(pinned, indent=2, ensure_ascii=False) + "\n")


# --- Looking for changes upstream ----------------------------------------------------------------


def used_ids(manifest, key):
    return {
        entry["id"]
        for attack in manifest["attacks"]
        if isinstance(attack[key], list)
        for entry in attack[key]
    }


def changed_entries(used, pinned_entries, latest_entries):
    """Entries we rely on that the latest release has removed or renamed."""
    return [
        f"{key}: {pinned_entries[key]!r} is now {latest_entries.get(key, 'removed')!r}"
        for key in sorted(used)
        if latest_entries.get(key) != pinned_entries[key]
    ]


def upstream():
    """Return problems. A new ATLAS release is only a notice unless it changes an entry we use."""
    manifest, pinned = load()
    problems = []
    for key in BUILDERS:
        if built_from_source(key, pinned[key]) != pinned[key]["entries"]:
            problems.append(f"{key}: the pinned list doesn't match its source")

    latest = yaml.safe_load(fetch(f"{ATLAS_MAIN}/manifest.yaml"))[0]
    if latest["release"] != pinned["atlas"]["edition"]:
        print(f"::notice::ATLAS {latest['release']} is out; pinned: {pinned['atlas']['edition']}")
    entries = atlas_entries(fetch(f"{ATLAS_MAIN}/{latest['versions'][0]['path']}"))
    problems += changed_entries(used_ids(manifest, "atlas"), pinned["atlas"]["entries"], entries)

    current = re.search(r"Current release: (\d{4})", fetch(OWASP_LLM_MAIN).decode())
    if not current or current.group(1) != pinned["owasp_llm"]["edition"]:
        problems.append(f"owasp_llm: current release is {current.group(1) if current else 'unknown'}")
    return problems


# --- The generated document ----------------------------------------------------------------------

HEADINGS = {"owasp_llm": "OWASP LLM Top 10", "owasp_agentic": "OWASP Agentic Top 10", "atlas": "MITRE ATLAS"}


def _linked(entry):
    text = f"{entry['id']} {entry['name']}"
    if entry["id"].startswith("AML."):
        return f"[{text}](https://atlas.mitre.org/techniques/{entry['id']})"
    return text


def _cell(value):
    if isinstance(value, list):
        return "<br>".join(_linked(entry) for entry in value)
    return "None that fits"


def _reasons(value):
    if isinstance(value, list):
        return [f"  - {_linked(entry)}: {entry['why']}." for entry in value]
    return [f"  - None that fits. {_link_atlas_ids(value['none'])}."]


def _link_atlas_ids(text):
    return re.sub(r"AML\.T\d{4}(?:\.\d{3})?", lambda m: f"[{m[0]}](https://atlas.mitre.org/techniques/{m[0]})", text)


def render(manifest, pinned):
    lines = [
        "# Framework mapping",
        "",
        "<!-- Generated from attacks/manifest.yaml: python -m scripts.frameworks render -->",
        "",
        "How each attack in this kit relates to published AI risk lists. The OWASP LLM Top 10 is the main",
        "mapping and the Agentic Top 10 is the second.",
        "",
        "A mapping says that an attack is an *example of* a risk or technique. It is not a claim that the kit",
        "covers all of it, and it is not an audit or a compliance claim. Whether each control is built and",
        "tested is in the [threat model](threat-model.md).",
        "",
        "| Framework | Edition | Published | Source |",
        "|---|---|---|---|",
    ]
    for key, heading in HEADINGS.items():
        info = pinned[key]
        lines.append(f"| {heading} | {info['edition']} | {info['published']} | [{info['title']}]({info['page']}) |")
    lines += [
        "",
        "CI checks that every ID exists in the pinned edition under exactly this name. It can't check that",
        "the match is right, so the reason for each one is given below for review.",
        "",
        "## Summary",
        "",
        f"| Attack | {' | '.join(HEADINGS.values())} |",
        "|---|---|---|---|",
    ]
    for attack in manifest["attacks"]:
        cells = " | ".join(_cell(attack[key]) for key in HEADINGS)
        lines.append(f"| **{attack['id']}** {attack['title']} | {cells} |")
    lines += ["", "## Reasons", ""]
    for attack in manifest["attacks"]:
        lines += [f"### {attack['id']} {attack['title']}", "", f"**When it works:** {attack['effect']}.", ""]
        for key, heading in HEADINGS.items():
            lines += [f"- **{heading}**", *_reasons(attack[key])]
        lines.append("")
    lines += [
        "## Not covered",
        "",
        "These OWASP entries have no attack in this kit.",
        "",
        "| Entry | Why not |",
        "|---|---|",
    ]
    names = pinned["owasp_llm"]["entries"] | pinned["owasp_agentic"]["entries"]
    lines += [f"| {key} {names[key]} | {why}. |" for key, why in manifest["not_covered"].items()]
    lines += [
        "",
        "ATLAS has far more techniques than this kit touches, so its unused ones aren't listed.",
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) == 2 else None
    if command == "snapshot":
        snapshot()
    elif command == "render":
        DOCUMENT.write_text(render(*load()))
    elif command == "upstream":
        found = upstream()
        print("\n".join(found) or "pinned lists match their sources, and nothing we use has changed")
        sys.exit(1 if found else 0)
    else:
        sys.exit(__doc__)
