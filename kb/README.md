# HireMind Career Shift Coach: Knowledge Base v0.4 (DRAFT)

## Files
| File | What it holds |
|---|---|
| sources_registry.csv | 13 entries: 11 external sources (one per track at least) + 2 internal team-written sources |
| track_cards.json | 8 team-written track cards (EN + AR names and summaries) |
| skill_categories.json | 5 skill categories and 3 evidence levels |
| resources.csv | 24 learning resources, free to access (limits noted), 8 in Arabic (every track has at least one) |
| job_descriptions.json | 24 fictional entry-level job descriptions (3 per track) |
| chunks.jsonl | 102 retrieval chunks, each with chunk_id and source_ids |
| build_chunks.py | Validates links between files, builds chunks, prints coverage |

## License check results (done 2026-10-24)
| ID | Source | What was found | Decision |
|---|---|---|---|
| S01 | O*NET | CC BY 4.0, confirmed on official license pages | Summarize with attribution |
| S02 | OWASP Top 10 | CC BY-SA 4.0, confirmed on the official project page | Summarize with attribution (ShareAlike) |
| S03 | freeCodeCamp | Unclear: sources disagree on the curriculum license | Link only |
| S04 | Kaggle Learn | Free access confirmed by secondary sources; reuse terms not confirmed | Link only |
| S05 | Microsoft Learn | Terms of Use apply; some content has separate licenses | Link only |
| S06 | ISTQB syllabus | Copyright ISTQB; syllabus PDF is public | Link only, summarize with attribution |
| S07 | Linux Journey | CC BY-SA 4.0 per the maintainer's blog, not the LICENSE file | Link only until the LICENSE file is checked |
| S08 | Figma Help | Starter plan free with limits; help content not open licensed | Link only |
| S11 | Edraak (Arabic) | Free per official pages; Terms of Service apply; no reuse license found | Link only |
| S12 | Maarf (Arabic platform) | Platform pages say courses are free; no reuse license; quality varies by instructor | Link only; review each course |
| S13 | Coddy.tech (Arabic page) | Free per Coddy's own page; terms not read | Link only |

"Link only" means the knowledge base contains our own summaries and the link. It does not contain copied text from that source.

## Attribution line to show in the app (About screen)
"This tool includes information from O*NET OnLine by the U.S. Department of Labor, Employment and Training Administration (USDOL/ETA), used under the CC BY 4.0 license. O*NET® is a trademark of USDOL/ETA. HireMind has modified all or some of this information. USDOL/ETA has not approved, endorsed, or tested these modifications."

## Data Source Description (paste into Week_3.docx, section 3)

**What it is.** The chatbot answers from a small, team-built knowledge base, not from free-form generation. It has four parts: (1) a Sources Registry of 13 entries (11 external sources and 2 team-written ones), each with link, cost, license finding, and reuse decision; (2) eight Track Cards (Frontend, Backend, Data Analysis, Data Science/AI-ML, QA/Testing, Cybersecurity, DevOps/Cloud, UI/UX) written by the team; (3) a Skill Categories list with five categories and three evidence levels (demonstrated, partially demonstrated, not yet evidenced); (4) 24 free-to-access learning resources, at least one in Arabic for every track, and 24 fictional job descriptions (three per track). The content is split into 102 chunks, and each chunk has an ID and source IDs so the "Why this step?" button can show the exact chunk used.

**Size.** About 102 chunks, 8 track cards, 5 skill categories, 24 learning resources, 24 fictional job descriptions, and 11 external sources.

**License and permission.** We checked each external source. O*NET (CC BY 4.0) and the OWASP Top 10 (CC BY-SA 4.0) are used with attribution. The other nine sources (freeCodeCamp, Kaggle Learn, Microsoft Learn, ISTQB, Linux Journey, Figma Help, Edraak, Maarf, and Coddy.tech) are used as links only, because their reuse terms are unclear or restrictive; no text is copied from them. Track cards and job descriptions are written by the team, and job descriptions are fictional. No real personal data is used.

**Why it fits the track.** Every recommendation must link to the user's words, a track requirement, and a known source. A small, fixed, dated source set makes that link checkable, supports the "unverified" label, and avoids invented roadmaps.

## What the team MUST do before this counts as grounded
1. Open each source and confirm what is written in the registry. Registry column content_reviewed_by_team is "NO" for all 11 external sources.
2. Read the O*NET occupation pages for the titles in each card. The occupation codes were written from memory and must be checked.
3. Fill last_reviewed. The bot should mark any item with an empty last_reviewed as "unverified".
4. Check the LICENSE file in the Linux Journey repository and the Kaggle terms page, then update reuse_decision if needed.
5. Open every resource with evidence_level = listing_page_only (R18 to R24, the Arabic ones for Data Analysis, QA, UI/UX, and DevOps). For each one, confirm that it is free, that it is in Arabic, that it is still available, and that the content is good. We saw only listing pages, not the course content. Maarf hosts courses by independent instructors, so quality varies. Remove any resource that fails the check.
6. Add price_egp_checked for the resources the personas might use.
7. Treat the "rough_estimate" lines as team estimates, not promises.
