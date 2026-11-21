"""Validate the knowledge base and build chunks.jsonl for retrieval.
Run: python build_chunks.py
Every chunk has an ID and source_ids, so the "Why this step?" button can show the exact chunk used."""
import csv, json, sys
from collections import defaultdict

sources = {r["source_id"]: r for r in csv.DictReader(open("sources_registry.csv", encoding="utf-8"))}
tracks = json.load(open("track_cards.json", encoding="utf-8"))
cats = json.load(open("skill_categories.json", encoding="utf-8"))
jds = json.load(open("job_descriptions.json", encoding="utf-8"))["job_descriptions"]
resources = list(csv.DictReader(open("resources.csv", encoding="utf-8")))
track_ids = {t["id"] for t in tracks["tracks"]}
errors, warnings = [], []

# 1. Validate links between files
for t in tracks["tracks"]:
    for s in t["source_ids"]:
        if s not in sources: errors.append(f"{t['id']}: unknown source {s}")
        elif sources[s]["reuse_decision"] == "do_not_use": errors.append(f"{t['id']}: uses non-redistributable source {s}")
for r in resources:
    if r["provider_source_id"] not in sources: errors.append(f"{r['resource_id']}: unknown source")
    for tr in r["tracks"].split("|"):
        if tr not in track_ids: errors.append(f"{r['resource_id']}: unknown track {tr}")
for j in jds:
    if j["track"] not in track_ids: errors.append(f"{j['id']}: unknown track")
for c in cats["categories"]:
    for tr in c["track_relevance"]:
        if tr not in track_ids: errors.append(f"{c['id']}: unknown track {tr}")

# 2. Build chunks
chunks = []
def add(cid, kind, track, text, src):
    chunks.append({"chunk_id": cid, "kind": kind, "track": track, "text": text, "source_ids": src})

disc = tracks["common_disclaimer"]
for t in tracks["tracks"]:
    i, s = t["id"], t["source_ids"]
    add(f"{i}-overview", "track_overview", i, f"{t['name_en']} ({t['name_ar']}). {t['summary_en']} | {t['summary_ar']}", s)
    add(f"{i}-daily", "track_daily_work", i, f"{t['name_en']} daily work: " + "; ".join(t["daily_work"]), s)
    add(f"{i}-requirements", "track_requirements", i, f"{t['name_en']} entry requirements: " + "; ".join(t["entry_requirements"]) + ". Tools: " + ", ".join(t["tools"]), s)
    add(f"{i}-stages", "track_stages", i, f"{t['name_en']} learning stages: " + " | ".join(t["learning_stages"]) + f" Rough estimate: {t['rough_estimate']}", s)
    fit = ", ".join(f"{k}={v}" for k, v in t["skill_category_fit"].items())
    add(f"{i}-fit", "track_fit", i, f"{t['name_en']} fits interests: " + "; ".join(t["fits_interests"]) + f". Skill category fit: {fit}. Workload: {t['workload_level']}. Cost: {t['cost_note']}", s)
    add(f"{i}-caveats", "track_caveats", i, f"{t['name_en']} caveats: " + "; ".join(t["caveats"]) + f" {disc}", s)

add("EVIDENCE-levels", "evidence_levels", None, "Evidence levels: " + " ".join(f"{k}: {v}" for k, v in cats["evidence_levels"].items()), ["S09"])
for c in cats["categories"]:
    rel = "; ".join(f"{k} ({v['relevance']}): {v['demand']}" for k, v in c["track_relevance"].items())
    add(f"{c['id']}-category", "skill_category", None,
        f"{c['name_en']} ({c['name_ar']}): {c['description']} Example phrases: {', '.join(c['example_phrases_en'])} | {', '.join(c['example_phrases_ar'])}. Relevant tracks: {rel}", ["S09"])
for j in jds:
    add(j["id"], "job_description_fictional", j["track"],
        f"FICTIONAL job description. {j['title']} at {j['company']}. {j['summary']} Must have: {', '.join(j['must_have'])}. Nice to have: {', '.join(j['nice_to_have'])}.", ["S10"])
for r in resources:
    add(r["resource_id"], "resource", r["tracks"],
        f"Resource: {r['title']} ({r['url']}). Tracks: {r['tracks']}. Level: {r['level']}. Language: {r['language']}. Cost: {r['cost_type']}. {r['cost_note']}", [r["provider_source_id"]])

with open("chunks.jsonl", "w", encoding="utf-8") as f:
    for c in chunks: f.write(json.dumps(c, ensure_ascii=False) + "\n")

# 3. Coverage checks against the personas
by_track = defaultdict(lambda: {"free": 0, "ar": 0, "total": 0, "jd": 0})
for r in resources:
    for tr in r["tracks"].split("|"):
        by_track[tr]["total"] += 1
        by_track[tr]["free"] += r["cost_type"].startswith("free")
        by_track[tr]["ar"] += r["language"] == "ar"
for j in jds: by_track[j["track"]]["jd"] += 1
for tr in sorted(track_ids):
    b = by_track[tr]
    if b["ar"] == 0: warnings.append(f"{tr}: no Arabic resource yet (Mariam is Arabic only)")
    if b["free"] == 0: warnings.append(f"{tr}: no free resource (Mariam budget is under 200 EGP/month)")
used = {x for c in chunks for x in c["source_ids"]}
for sid in sources:
    if sid not in used: warnings.append(f"{sid}: in registry but not used by any chunk")
for c in chunks:
    for x in c["source_ids"]:
        if x not in sources: errors.append(f"{c['chunk_id']}: unknown source {x}")
for tr in sorted(track_ids):
    if by_track[tr]["total"] == 0: errors.append(f"{tr}: no learning resource")
weak = [r["resource_id"] for r in resources if r.get("evidence_level") == "listing_page_only"]
if weak: warnings.append(f"{len(weak)} resources rely on listing-page evidence only ({', '.join(weak)}): team must open each and confirm cost, language, and quality")
unverified = sum(1 for s in sources.values() if s["content_reviewed_by_team"] == "NO")

print(f"Sources: {len(sources)} | Tracks: {len(track_ids)} | Categories: {len(cats['categories'])} | Resources: {len(resources)} | Fictional JDs: {len(jds)} | Chunks: {len(chunks)}")
print(f"Sources not yet reviewed by team: {unverified}")
print("track | resources | free | arabic | JDs")
for tr in sorted(track_ids): b = by_track[tr]; print(f"{tr:7}| {b['total']:9} | {b['free']:4} | {b['ar']:6} | {b['jd']}")
for w in warnings: print("WARNING:", w)
for e in errors: print("ERROR:", e)
sys.exit(1 if errors else 0)
