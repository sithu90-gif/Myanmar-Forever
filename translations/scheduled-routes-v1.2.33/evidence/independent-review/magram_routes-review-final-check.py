from pathlib import Path
import datetime, hashlib, json, runpy, sys
ROOT = Path.cwd()
W = ROOT / 'work/afternoon-2026-12-06'
P = W / 'magram_routes'
C = W / 'root-reviewed/magram_routes'
O = W / 'independent-review'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ts = lambda t: hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
expected = ['edited.json', 'pronunciations.json', 'review-audit.json', 'annotation-exceptions.json', 'accepted-corrections.json']
assert sorted(p.name for p in C.iterdir() if p.is_file()) == sorted(expected)
original_report_sha = '127c46fdfd545c9e47966e448e94a3713a96edd9c5c8a940fed8b9ff39397cb7'
original_manifest_sha = '5843031e407150c1f3225696b9b2bc8c0c2b1bb81d4bc9bff87b8c2819e16aab'
original_report = O / 'magram_routes.json'
original_manifest = O / 'magram_routes-review-artifact-hashes.json'
def original_review_check():
    assert sha(original_report) == original_report_sha
    assert sha(original_manifest) == original_manifest_sha
    inventory = rd(original_manifest)['sha256']
    assert len(inventory) == 6
    assert all(sha(O / n) == h for n, h in inventory.items())
    return dict(inventory)
frozen = rd(P / 'frozen-artifact-hashes.json')['sha256']
def frozen_check():
    actual = {n: sha(P / n) for n in frozen}
    assert actual == frozen and len(actual) == 62
    reg = rd(W / 'frozen-author-manifests.json')['partitions']['magram_routes']
    assert reg['sha256'] == actual and reg['manifestSHA256'] == sha(P / 'frozen-artifact-hashes.json')
    return actual
before_frozen = frozen_check()
before_original = original_review_check()
before_candidates = {n: sha(C / n) for n in expected}
for n in expected[:4]:
    assert (P / n).read_bytes() == (C / n).read_bytes(), ('Candidate changed', n)
accepted = rd(C / 'accepted-corrections.json')
assert accepted == {'result': 'Candidate copied or guarded corrections applied; review disposition recorded separately', 'changes': [], 'originalAuthorImmutable': True}
base = rd(original_report)
assert base['result'] == 'PASS' and base['issues'] == [] and base['evidenceIssues'] == []
english = rd(P / 'english-sources.json')
edited = rd(C / 'edited.json')
audit = {str(q['id']): q for q in rd(C / 'review-audit.json')}
provenance = rd(P / 'comparison-provenance.json')['fields']
held = {(str(h['id']), h['field']) for h in rd(P / 'held-fields.json')}
assert held == {('92743', 'detail'), ('92743', 'objective')}
fields = ['title', 'detail', 'objective', 'progress', 'complete']
assert set(english) == set(edited) == set(audit)
assert len(edited) == 13
hashes = []
for q, values in edited.items():
    assert set(values) == set(fields)
    for f in fields:
        en = english[q]['english'][f]
        my = values[f]
        a = audit[q]['fields'][f]
        assert a['englishSHA256'] == ts(en) == provenance[q][f]['englishSHA256']
        for key in ['myanmarSHA256', 'editedSHA256', 'finalEditedSHA256', 'readFinalEditedSHA256', 'readMyanmarSHA256']:
            assert a[key] == ts(my), (q, f, key)
        assert provenance[q][f]['editedSHA256'] == ts(my)
        assert a['sourceHTMLSHA256'] == english[q]['sourceHTMLSHA256'] == sha(P / (q + '-wowhead.html'))
        if en is None or (q, f) in held:
            assert my is None
        else:
            assert isinstance(my, str) and my
        hashes.append({'id': int(q), 'field': f, 'englishSHA256': ts(en), 'reviewedMyanmarSHA256': ts(my), 'state': 'enabled' if my else 'held' if en else 'unavailable'})
assert hashes == base['fieldHashes']
assert len(hashes) == 65
assert sum(x['state'] == 'enabled' for x in hashes) == 58
assert sum(x['state'] == 'held' for x in hashes) == 2
assert sum(x['state'] == 'unavailable' for x in hashes) == 5
# Execute all unchanged scoped root validator logic. Only its terminal report write is redirected.
target = W / 'verify_workers.py'
assert sha(target) == base['checks']['actualScopedRootValidator']['targetSHA256']
terminal = P / 'raw-source-proof-audit-magram_routes.json'
receipt = O / 'magram_routes-review-final-raw.json'
original_write = Path.write_text
writes = []
def redirected(path, data, *args, **kwargs):
    assert path.resolve() == terminal.resolve(), ('Unexpected write', path)
    writes.append(str(path))
    return original_write(receipt, data, *args, **kwargs)
Path.write_text = redirected
saved_args = sys.argv[:]
sys.argv = [str(target), 'magram_routes']
try:
    runpy.run_path(str(target), run_name='__main__')
finally:
    Path.write_text = original_write
    sys.argv = saved_args
assert writes == [str(terminal)]
raw = rd(receipt)
assert raw['result'] == 'PASS' and raw['sourcedFields'] == 60 and raw['enabledFields'] == 58
assert raw['partitions']['magram_routes']['questIDs'] == 13
assert len(raw['partitions']['magram_routes']['holds']) == 2
assert rd(C / 'pronunciations.json') == rd(P / 'pronunciations.json')
assert rd(C / 'annotation-exceptions.json') == rd(P / 'annotation-exceptions.json')
# No candidate text or guard bytes differ, so the actual previous linguistic reread and 63 source-bound controls remain applicable.
old_controls = rd(O / 'magram_routes-review-contracts.json')
assert old_controls['result'] == 'PASS' and len(old_controls['negativeCases']) == 63
assert base['checks']['contracts']['meaningfulBadControlsRejected'] == 63
for name in ['identity-contracts.json', 'semantic-contracts.json', 'check_contracts.py', 'english-sources.json', 'edited.json']:
    assert sha(P / name) == frozen[name]
helper = O / 'magram_routes-review-final-check.py'
assert not any(line.rstrip() != line for line in helper.read_text(encoding='utf-8').splitlines())
after_frozen = frozen_check()
after_original = original_review_check()
after_candidates = {n: sha(C / n) for n in expected}
assert before_frozen == after_frozen
assert before_original == after_original
assert before_candidates == after_candidates
review = {
    'result': 'PASS',
    'partition': 'magram_routes',
    'checkedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'questIDs': 13,
    'fieldSlots': 65,
    'sourcedFields': 60,
    'enabledFields': 58,
    'heldFields': 2,
    'unavailableFields': 5,
    'quests': [{'id': int(q), 'fieldsReviewed': fields, 'issues': []} for q in edited],
    'issues': [],
    'evidenceIssues': [],
    'candidateHashesAfter': after_candidates,
    'candidateHashesBefore': before_candidates,
    'candidateFilesComparedToFrozenAuthor': {n: {'byteEqual': True, 'candidateSHA256': after_candidates[n], 'authorSHA256': sha(P / n)} for n in expected[:4]},
    'acceptedCorrections': {'file': 'accepted-corrections.json', 'sha256': after_candidates['accepted-corrections.json'], 'changes': [], 'operations': 0, 'truthful': True, 'originalAuthorImmutable': True, 'reason': 'The accepted independent review has no text or documentary findings, and all four candidate data files are exact frozen-author copies.'},
    'fieldHashes': hashes,
    'canonicalHashAliases': 'PASS for all 65 slots: canonical English, edited/Myanmar/final/read audit hashes, provenance edited hashes and primary source-file hashes all matched current bytes, including null hashes.',
    'holdAndUnavailableGuards': {'result': 'PASS', 'held': [{'id': 92743, 'field': 'detail'}, {'id': 92743, 'field': 'objective'}], 'unavailableProgressIDs': [92841, 92893, 93072, 93188, 93196], 'allOtherSourcedFieldsEnabled': True, 'CrownSourceConflictDisposition': 'The two existing complete-field Crown21329 versus Helm254392 holds remain unchanged; no alias guessing, neutralization or unsupported enablement.'},
    'actualScopedRootValidator': {'result': 'PASS', 'target': str(target.relative_to(ROOT)), 'targetSHA256': sha(target), 'scope': 'magram_routes', 'method': 'Executed the unchanged real validator with runpy; only the terminal report write redirected to a unique reviewer-owned receipt; unexpected writes rejected. Its author input bytes are identical to the four derived candidate files.', 'receipt': receipt.name, 'receiptSHA256': sha(receipt), 'sourcedFields': 60, 'enabledFields': 58},
    'sourceControls': {'result': 'PASS', 'meaningfulBadControlsPreviouslyExecuted': 63, 'originalReceipt': 'magram_routes-review-contracts.json', 'originalReceiptSHA256': sha(O / 'magram_routes-review-contracts.json'), 'repeated': False, 'reason': 'Candidate text, annotations, audit and exceptions are byte-identical; all 62 frozen source/evidence/helper files, including the actual checked contract source and checker, are unchanged. No affected source or text requires a new reread or source-control change.'},
    'bilingualReadApplicability': {'originalReviewSHA256': original_report_sha, 'all65SlotsPreviouslyActuallyRead': True, 'byteIdenticalCandidate': True, 'affectedFields': [], 'newRereadRequired': False, 'claim': 'No repeated bilingual reread claimed. The actual previous full English/Myanmar review remains applicable to byte-identical candidate text.'},
    'frozenIntegrity': {'result': 'PASS', 'fileCount': 62, 'manifestSHA256': sha(P / 'frozen-artifact-hashes.json'), 'before': before_frozen, 'after': after_frozen},
    'originalIndependentReviewIntegrity': {'result': 'PASS', 'reportSHA256': original_report_sha, 'originalManifestSHA256': original_manifest_sha, 'before': before_original, 'after': after_original},
    'helper': {'file': helper.name, 'sha256': sha(helper), 'trailingWhitespace': False},
    'pending': {'nativeMyanmarProofreading': 'pending', 'newPronunciationApproval': '17 assisted proposals pending native pronunciation review', 'currentLiveForeverVerification': 'not tested for new fields; Crown source conflict requires source/live resolution', 'controllerHardwareVerification': 'not tested'},
    'authorCandidateProductStateMutations': 'None; only the unique reviewer helper, terminal validator receipt and this final report were written.'
}
final = O / 'magram_routes-correction-review.json'
final.write_text(json.dumps(review, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
assert original_review_check() == before_original
assert frozen_check() == before_frozen
assert {n: sha(C / n) for n in expected} == after_candidates
assert rd(final)['candidateHashesAfter'] == after_candidates
print(json.dumps({'result': 'PASS', 'finalReview': str(final), 'finalReviewSHA256': sha(final), 'candidateHashesAfter': after_candidates, 'frozenFiles': 62, 'slots': 65, 'corrections': 0}))
