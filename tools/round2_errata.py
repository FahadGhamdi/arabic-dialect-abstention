#!/usr/bin/env python3
"""Render a curated passage register; never select by keywords.
Coverage is checked mechanically. Classifications are interpretive assessments,
not proof of historical dates or numerical accuracy. Original files unchanged.
"""
from pathlib import Path
import re, hashlib, json
R=Path(__file__).resolve().parents[1]
ap=R/'docs/CORRECTIONS_PASSAGE_ASSESSMENTS.json'
assess=json.loads(ap.read_text());passages=[];files={};coverage={}
sha=lambda b:hashlib.sha256(b).hexdigest()
for name in ['ANALYSIS_PLAN.md','PILOT_NOTES.md']:
    raw=(R/name).read_text();files[name]=sha((R/name).read_bytes())
    found=[];covered=set()
    for m in re.finditer(r'\S[\s\S]*?(?=\n\s*\n|\Z)',raw):
        excerpt=m.group().rstrip('\n');start=raw.count('\n',0,m.start())+1
        end=start+excerpt.count('\n');found.append(str(start))
        for j in range(start,end+1):
            if raw.splitlines()[j-1].strip():covered.add(j)
        a=assess[name][str(start)]
        passages.append(dict(file=name,first_line=start,last_line=end,**a,
            excerpt=excerpt,sha256=sha(excerpt.encode())))
    assert set(found)==set(assess[name]),name
    nonblank={i for i,s in enumerate(raw.splitlines(),1) if s.strip()}
    assert covered==nonblank,name
    coverage[name]={'passages':len(found),'nonblank_lines':len(nonblank),'covered_nonblank_lines':len(covered)}
records=[p for p in passages if p['classification'] in ['correction','amendment']]
header=['CORRECTIONS AND ERRATA REGISTER — 9 December 2026',
 'Scope: passage-by-passage assessment of the complete preserved ANALYSIS_PLAN.md and PILOT_NOTES.md. The correction/amendment register includes methodological, numerical, interpretive, provenance and presentation changes. A complete passage inventory follows, including specifications, status entries and superseded context; no passage is omitted because it lacks a search word.',
 'The linked assessments state current manuscript handling, not independent confirmation that historical events occurred as logged. Corrections are grouped at passage level; one passage can contain multiple changes, and overlapping historical records are retained. Original statements may be superseded; their inclusion is not endorsement. Line ranges refer to the unchanged originals.',
 'The coverage test establishes that every nonblank line belongs to an assessed passage. It does not prove infallible classification, completeness of unrecorded history, or accuracy of every historical claim. Scope is restricted to these two files, not unrelated documents or later changes. No human audit is implied.',
 'Hashes establish identity, not creation time. The December 4 provenance audit and preceding delivered response disclosed the November 8 author erratum; the earlier phrase final archive check refers to preparation of that revision, not a later discovery.',
 'Full-file SHA256:']+[k+': '+v for k,v in files.items()]
header+=['Assessment-file SHA256: '+sha(ap.read_bytes()),f'Assessed passages: {len(passages)}; correction/amendment passages: {len(records)}.','', 'CORRECTION / AMENDMENT REGISTER']
for i,p in enumerate(records,1):
    header+=['',f"Record {i}: {p['file']}, lines {p['first_line']}–{p['last_line']} [{p['classification']}]",'Assessment/current handling: '+p['assessment'],p['excerpt'],'Excerpt SHA256: '+p['sha256']]
header+=['','COMPLETE PASSAGE INVENTORY']
for p in passages:
    header+=[f"{p['file']}:{p['first_line']}–{p['last_line']} | {p['classification']} | {p['assessment']} | SHA256 {p['sha256']}"]
(R/'docs/CORRECTIONS_ERRATA_INDEX.txt').write_text('\n'.join(header)+'\n')
(R/'docs/CORRECTIONS_ERRATA_INDEX.json').write_text(json.dumps({'scope':'Full passage inventory of two named preserved logs; curated correction/amendment register. No independent historical certification.','full_file_hashes':files,'assessment_sha256':sha(ap.read_bytes()),'coverage':coverage,'records':records,'all_passages':passages},indent=2,ensure_ascii=False)+'\n')
print(json.dumps({'assessed_passages':len(passages),'correction_amendment_passages':len(records),'coverage':coverage},indent=2))
