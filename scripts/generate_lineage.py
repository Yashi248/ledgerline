"""Generate docs/lineage.md from the dbt manifest plus the metadata catalog.

Validates that every catalog mart exists as a dbt model node, so the lineage
doc cannot silently drift from the built DAG.
"""
import json
import os
import re

ROOT = os.path.join(os.path.dirname(__file__), "..")
manifest = json.load(open(os.path.join(ROOT, "target", "manifest.json")))
nodes = {n["name"]: n for n in manifest["nodes"].values()
         if n["resource_type"] in ("model", "seed")}
sources = {s["name"]: s for s in manifest["sources"].values()}

catalog = open(os.path.join(ROOT, "metadata", "catalog.yml")).read()
marts_in_catalog = sorted(set(re.findall(r"mart: (\w+)", catalog)))
missing = [m for m in marts_in_catalog if m not in nodes]
assert not missing, f"catalog marts missing from manifest: {missing}"

lines = ["# Lineage", "",
         "Model-level lineage from the dbt manifest, then column-level",
         "lineage for certified mart columns from metadata/catalog.yml.", "",
         "## Model DAG", ""]
for name in sorted(nodes):
    deps = [d.split(".")[-1] for d in nodes[name].get("depends_on", {}).get("nodes", [])]
    lines.append(f"- `{name}` depends on: {', '.join(deps) if deps else 'nothing (seed)'}")
for name in sorted(sources):
    lines.append(f"- source `raw.{name}`")
lines += ["", "## Column-level lineage (certified columns)", ""]
current = {}
for raw in catalog.splitlines():
    m = re.match(r"\s*- mart: (\w+)", raw)
    if m:
        current = {"mart": m.group(1)}
        continue
    m = re.match(r"\s+(column|definition|sources|transformation): (.+)", raw)
    if m and current:
        current[m.group(1)] = m.group(2)
        if m.group(1) == "transformation":
            lines.append(f"- `{current['mart']}.{current['column']}`: "
                         f"{current['definition']} Sources: {current['sources']}. "
                         f"Transformation: {current['transformation']}.")
os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
open(os.path.join(ROOT, "docs", "lineage.md"), "w").write("\n".join(lines) + "\n")
print(f"lineage written: {len(nodes)} models/seeds, {len(marts_in_catalog)} catalog marts validated")
