from pathlib import Path
import json, hashlib, sys, datetime
I = Path(__file__).resolve().parent
W = I.parent
P = W / 'badlands_routes'
C = W / 'root-reviewed/badlands_routes'
R = W.parent / 'Myanmar-Forever-v1.2.33'
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
th = lambda t: hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write = lambda n, value: (I / n).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
expected = {'edited.json', 'pronunciations.json', 'review-audit.json', 'annotation-exceptions.json', 'accepted-corrections.json'}
assert {p.name for p in C.iterdir() if p.is_file()} == expected
candidate_before = {n: sha(C / n) for n in sorted(expected)}
freeze = read(P / 'frozen-artifact-hashes.json')
frozen_before = {n: sha(P / n) for n in freeze['sha256']}
assert len(frozen_before) == 65 and frozen_before == freeze['sha256']
original_report = I / 'badlands_routes.json'
original_sha = 'cb65e5907077da1322aefda79ac7b30c08c9e01b9273eac3878abeeb457e13ab'
assert sha(original_report) == original_sha
prior = read(original_report)
assert prior['result'] == 'PASS' and all(not q['issues'] for q in prior['quests'])
assert prior['evidenceIssues'] == [] and prior['pronunciationOverrides'] == {}
for name, value in prior['reviewerArtifactSHA256ExceptThisReport'].items():
    assert sha(I / name) == value, ('Original independent artifact changed', name)
content_names = expected - {'accepted-corrections.json'}
for name in content_names:
    assert (C / name).read_bytes() == (P / name).read_bytes(), ('Changed field or documentary data requires full affected-field reread', name)
accepted = read(C / 'accepted-corrections.json')
assert accepted == {'result': 'Candidate copied or guarded corrections applied; review disposition recorded separately', 'changes': [], 'originalAuthorImmutable': True}
approved = read(W / 'approved-corrections.json')
assert approved['acceptedFields']['badlands_routes'] == []
assert approved['independentReportSHA256']['badlands_routes'] == original_sha
assert not any(x.get('partition') == 'badlands_routes' for x in approved.get('acceptedEvidenceCorrections', []))
assert not any(x.get('partition') == 'badlands_routes' for x in approved.get('additionalHolds', []))
# Run the real scoped validator without changing any validation logic or inputs.
# The candidate equals its already-frozen inputs byte for byte; candidate checks follow separately.
root_path = W / 'verify_workers.py'
root_src = root_path.read_text(encoding='utf8')
old = "(W/filename if len(groups)==3 else W/groups[0]/filename).write_text"
new = "(W/'independent-review'/'badlands_routes-review-final-raw.json').write_text"
assert root_src.count(old) == 1
saved = sys.argv[:]
sys.argv = [str(root_path), 'badlands_routes']
exec(compile(root_src.replace(old, new), str(root_path), 'exec'), {'__file__': str(root_path), '__name__': '__main__'})
sys.argv = saved
raw_receipt = read(I / 'badlands_routes-review-final-raw.json')
assert raw_receipt['result'] == 'PASS' and raw_receipt['sourcedFields'] == raw_receipt['enabledFields'] == 89
sys.path.insert(0, str(R / 'tools'))
import build_release as b
sys.path.insert(0, str(R / 'Myanmar_Forever_NorthshireTest/BuildSource'))
from linguistic_lint import lint
d = read(C / 'edited.json')
e = read(P / 'english-sources.json')
audit = {str(x['id']): x for x in read(C / 'review-audit.json')}
pn = read(C / 'pronunciations.json')
exceptions = read(C / 'annotation-exceptions.json')
assert not lint(d, pn, exceptions)
assert set(d) == set(e) == set(audit)
field_hashes = []
fields = ['title', 'detail', 'objective', 'progress', 'complete']
for q in d:
    b.validate_fields(q, d[q], e[q], audit[q], set())
    for f in fields:
        en, my = e[q]['english'][f], d[q][f]
        ev = audit[q]['fields'][f]
        assert ev['englishSHA256'] == th(en)
        for alias, value in ev.items():
            if alias.casefold() in {'editedsha256', 'finaleditedsha256', 'myanmarsha256', 'readfinaleditedsha256', 'readmyanmarsha256'}:
                assert value == th(my), (q, f, alias)
        assert (en is None) == (my is None)
        field_hashes.append({'id': int(q), 'field': f, 'englishSHA256': th(en), 'reviewedMyanmarSHA256': th(my), 'result': 'PASS; byte-identical to previously fully reread field'})
assert len(field_hashes) == 95 and len(d) == 19
assert sum(bool(t) for fs in d.values() for t in fs.values()) == 89
assert sum(t is None for fs in d.values() for t in fs.values()) == 6
candidate_after = {n: sha(C / n) for n in sorted(expected)}
frozen_after = {n: sha(P / n) for n in freeze['sha256']}
assert candidate_after == candidate_before
assert frozen_after == frozen_before
assert sha(original_report) == original_sha
assert all(line.rstrip() == line for line in Path(__file__).read_text(encoding='utf8').splitlines())
receipt = {
    'result': 'PASS', 'partition': 'badlands_routes', 'checkedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'candidateHashesBefore': candidate_before, 'candidateHashesAfter': candidate_after,
    'originalIndependentReportSHA256Before': original_sha, 'originalIndependentReportSHA256After': sha(original_report),
    'allOriginalIndependentArtifactsRemainUnchanged': True,
    'frozenBeforeSHA256': frozen_before, 'frozenAfterSHA256': frozen_after,
    'candidateContentFileEqualityToFrozenAuthor': {n: True for n in sorted(content_names)},
    'acceptedCorrectionOperations': 0, 'acceptedCorrectionManifestTruthful': True,
    'canonicalFieldHashes': field_hashes,
    'rootValidatorSHA256': sha(root_path), 'rootValidatorScope': 'badlands_routes',
    'rootValidatorReceipt': 'badlands_routes-review-final-raw.json', 'rootValidatorReceiptSHA256': sha(I / 'badlands_routes-review-final-raw.json'),
    'rootValidatorChange': 'Only terminal output path redirected; all original validation logic preserved',
    'candidateLinguisticLint': 'PASS', 'candidateValidateFields': 'PASS all 95 slots',
    'sourceMeaningControls': 'Original 76 author controls and 34 separately authored controls remain valid against byte-identical candidate fields; original receipts hash-checked unchanged. No redundant control rerun needed.',
    'rereadScope': 'All 95 slots were fully read in original independent review; no field differences exist, so no affected-field reread is necessary.',
    'sourceStatus': '89 available/enabled, six unavailable null slots including UA-only 739 Progress, zero new formal holds',
    'helperWhitespace': 'PASS before final helper hash', 'helperSHA256': sha(Path(__file__)),
    'pending': ['Native Myanmar proofreading', 'New pronunciation approval', 'Current live Forever verification', 'Controller hardware verification'],
    'claim': 'Final root-derived candidate is byte-identical to independently reviewed frozen content and evidence. Integrity and candidate canonical-hash/lint/field checks passed. Negative controls are simulations, not live verification.'
}
write('badlands_routes-correction-review.json', receipt)
final = read(I / 'badlands_routes-correction-review.json')
assert set(final['candidateHashesAfter']) == expected and len(final['candidateHashesAfter']) == 5
assert all(sha(C / n) == h for n, h in candidate_after.items())
assert all(sha(P / n) == h for n, h in frozen_after.items())
assert sha(original_report) == original_sha
print(json.dumps({'result': final['result'], 'reportSHA256': sha(I / 'badlands_routes-correction-review.json'), 'candidateHashesAfter': candidate_after, 'frozenFilesUnchanged': len(frozen_after), 'canonicalFieldSlots': len(field_hashes), 'acceptedCorrectionOperations': 0}))
