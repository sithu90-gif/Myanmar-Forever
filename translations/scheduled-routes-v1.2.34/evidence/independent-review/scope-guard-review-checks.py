from pathlib import Path
import ast
import copy
import datetime
import hashlib
import json
import re
import subprocess
import sys

W = Path(__file__).resolve().parents[1]
R = W.parent / 'Myanmar-Forever-v1.2.34'
B = W.parent / 'Myanmar-Forever-v1.2.33'
D = W / 'independent-review'
sys.path.insert(0, str(R / 'tools'))
import build_release as builder
from fetch_quest_sources import parse_wowhead
from lupa.lua51 import LuaRuntime, LuaError


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_sha(value):
    return hashlib.sha256(value.encode('utf8')).hexdigest()


def git_bytes(path):
    return subprocess.run(['git', 'show', 'HEAD:' + path], cwd=R,
                          capture_output=True, check=True).stdout


def literals(source, name):
    nodes = [node for node in ast.walk(ast.parse(source))
             if isinstance(node, ast.Assign)
             and any(isinstance(target, ast.Name) and target.id == name
                     for target in node.targets)]
    assert len(nodes) == 1, (name, len(nodes))
    return ast.literal_eval(nodes[0].value)


code_paths = ['tools/build_release.py', 'tools/test_build_release.py']
fix = read(W / 'scope-guard-fix.json')
code_before = {path: sha(R / path) for path in code_paths}
assert code_before == fix['afterCodeSHA256']
source = (R / code_paths[0]).read_text(encoding='utf8')
tests = (R / code_paths[1]).read_text(encoding='utf8')
old_source = git_bytes(code_paths[0]).decode('utf8').replace('\r\n', '\n')
old_tests = git_bytes(code_paths[1]).decode('utf8').replace('\r\n', '\n')
old_routes = literals(old_source, 'reviewed_routes')
new_routes = literals(source, 'reviewed_routes')
assert new_routes == old_routes | {
    '2500': 'Badlands Reagent Run', '2501': 'Badlands Reagent Run II'}
assert literals(source, 'excluded') == literals(old_source, 'excluded')
assert literals(source, 'reviewed_forge_hashes') == literals(old_source, 'reviewed_forge_hashes')
block_start = source.index('        # Later Alliance reagent routes require')
block_end = source.index('        excluded=', block_start)
reconstructed = source[:block_start] + source[block_end:]
reconstructed = reconstructed.replace(
    "'86776':'Ingredients for the Forge','2500':'Badlands Reagent Run','2501':'Badlands Reagent Run II'}",
    "'86776':'Ingredients for the Forge'}")
assert reconstructed == old_source, 'Unexpected semantic builder edit'
new_test = next(node for node in ast.walk(ast.parse(tests))
                if isinstance(node, ast.FunctionDef) and node.name ==
                'test_reviewed_alliance_reagents_require_exact_fields_and_keep_other_exclusions')
test_lines = tests.splitlines(keepends=True)
test_reconstructed = ''.join(test_lines[:new_test.lineno - 1] + test_lines[new_test.end_lineno:])
assert ast.dump(ast.parse(test_reconstructed), include_attributes=False) == ast.dump(
    ast.parse(old_tests), include_attributes=False), 'Unexpected semantic test edit'
assert len([node for node in ast.walk(ast.parse(tests))
            if isinstance(node, ast.FunctionDef) and node.name.startswith('test_')]) == 24

frozen = read(W / 'frozen-author-manifests.json')
protected = {}
for group, record in frozen['partitions'].items():
    manifest = W / group / 'frozen-artifact-hashes.json'
    assert sha(manifest) == record['manifestSHA256']
    protected[manifest] = sha(manifest)
    for name, expected in record['sha256'].items():
        path = W / group / name
        assert sha(path) == expected, (group, name)
        protected[path] = expected
    correction = read(D / (group + '-correction-review.json'))
    assert correction['result'] == 'PASS'
    for name, expected in correction['candidateHashesAfter'].items():
        path = W / 'root-reviewed' / group / name
        assert sha(path) == expected, (group, name)
        protected[path] = expected

initial_review = read(D / 'badlands_routes.json')
final_review = read(D / 'badlands_routes-correction-review.json')
assert initial_review['result'] == final_review['result'] == 'PASS'
assert sha(D / 'badlands_routes.json') == final_review['originalIndependentReviewSHA256']
for path in [D / 'badlands_routes.json', D / 'badlands_routes-correction-review.json']:
    protected[path] = sha(path)
for name, expected in final_review['finalEvidenceSHA256'].items():
    assert sha(D / name) == expected, name
    protected[D / name] = expected

pack = read(R / 'translations/scheduled-routes-v1.2.34/pack.json')
sources = read(W / 'badlands_routes/english-sources.json')
integrated_sources = read(R / 'translations/scheduled-routes-v1.2.34/english-sources.json')
audit = {str(row['id']): row for row in read(W / 'root-reviewed/badlands_routes/review-audit.json')}
integrated_audit = {str(row['id']): row for row in read(R / 'translations/scheduled-routes-v1.2.34/review-audit.json')}
candidate = read(W / 'root-reviewed/badlands_routes/edited.json')
original = read(W / 'badlands_routes/edited.json')
reviewed_fields = {str(row['id']): row['fieldReview'] for row in initial_review['quests']}
proof = {(str(row['id']), row['field']): row for row in final_review['fieldProof']}
metadata = read(W / 'current-primary-own-id-metadata.json')['records']
selection = read(W / 'selection.json')
selection_records = {str(row['id']): row for row in selection['groups']['badlands_routes']}
assert selection['reviewGroups']['badlands_routes'][0] == [2258, 2202, 2203, 2500, 17, 2501]
expected_hashes = literals(source, 'reviewed_reagent_hashes')
assert expected_hashes == fix['reviewedFieldSHA256']
field_proofs = []
for qid, expected in expected_hashes.items():
    assert set(expected) == builder.FIELDS
    assert candidate[qid] == original[qid] == pack['drafts'][qid]
    assert integrated_sources[qid]['english'] == sources[qid]['english']
    record = sources[qid]
    raw_path = W / 'badlands_routes' / (qid + '-wowhead.html')
    assert sha(raw_path) == record['sourceSHA256'] == record['sourceHTMLSHA256']
    parsed = parse_wowhead(raw_path.read_bytes().decode('utf8'))
    assert parsed == record['english'], qid
    own = metadata[qid]
    assert own['sourceHTMLSHA256'] == sha(raw_path)
    assert own['ownQuest']['id'] == int(qid)
    assert own['ownQuest']['name'] == own['ownGatherer']['name_enus'] == new_routes[qid]
    assert own['ownQuest']['side'] == own['ownGatherer']['_side'] == 1
    assert own['primaryTitle'] == record['english']['title'] == new_routes[qid]
    assert set(own['availableFields']) == builder.FIELDS
    assert selection_records[qid]['metadata']['1'] == new_routes[qid]
    for field, expected_hash in expected.items():
        english = record['english'][field]
        text = candidate[qid][field]
        assert english and text
        assert text_sha(text) == expected_hash == reviewed_fields[qid][field]['reviewedMyanmarSHA256']
        assert text_sha(english) == reviewed_fields[qid][field]['englishSHA256']
        assert proof[(qid, field)]['candidateMyanmarSHA256'] == expected_hash
        assert proof[(qid, field)]['englishSHA256'] == text_sha(english)
        for evidence in (audit[qid]['fields'][field], integrated_audit[qid]['fields'][field]):
            assert evidence['myanmarSHA256'] == expected_hash
            assert evidence['englishSHA256'] == text_sha(english)
        field_proofs.append({'id': int(qid), 'field': field,
                             'englishSHA256': text_sha(english), 'myanmarSHA256': expected_hash})
    builder.validate_fields(qid, candidate[qid], record, audit[qid], set())

base_names = subprocess.run(['git', 'ls-files', '-z', '--', 'Myanmar_Forever_NorthshireTest'],
                            cwd=B, capture_output=True, check=True).stdout.decode().split('\0')
base_names = [name for name in base_names if name]
for name in base_names:
    assert (R / name).read_bytes() == (B / name).read_bytes(), name
    protected[R / name] = sha(R / name)
assert len(base_names) == read(W / 'build-input-freeze.json')['BASEFilesPreserved'] == 176
base_snapshot = R / 'Myanmar_Forever_NorthshireTest/BuildSource/tests.lua'
assert sha(base_snapshot) == fix['originalStarterSnapshotSHA256']
for name, expected in read(W / 'build-input-freeze.json')['sourceSHA256'].items():
    assert sha(R / name) == expected, name
    protected[R / name] = expected

previous_validation_path = W.parent / 'afternoon-2026-12-06/build-v1.2.33/validation.json'
previous_validation = read(previous_validation_path)
assert previous_validation['result'] == 'PASS' and len(previous_validation['luaRegressionGroups']) == 83
prior_lua = (B / 'tools/release_tests.lua').read_text(encoding='utf8')
current_lua = (R / 'tools/release_tests.lua').read_text(encoding='utf8')
new_suite = (W / 'release-v1.2.34-tests.lua').read_text(encoding='utf8')
assert current_lua == prior_lua + new_suite
assert new_suite.count("print('PASS:") == 2
routing = read(W / 'new-routing-test-source.json')
assert text_sha(prior_lua) == routing['priorNormalizedSHA256']
assert sha(R / 'tools/release_tests.lua') == routing['newSourceSHA256']
assert text_sha(new_suite) == routing['newSuiteSHA256']

snapshot_text = base_snapshot.read_text(encoding='utf8')
old_exclusions = literals(source, 'excluded')
probe = "for _,id in ipairs({" + ','.join(map(str, old_exclusions)) + "}) do\n  assert(not A.quests[id],'Out-of-scope/placeholder quest released')\nend"
assert snapshot_text.count(probe) == 1
all_drafts = {qid: copy.deepcopy(pack['drafts'][qid]) for qid in ('2500', '2501')}
changed = builder.reviewed_hold_test_source(probe, all_drafts)
remaining = [qid for qid in old_exclusions if str(qid) not in all_drafts]
assert changed.startswith("for _,id in ipairs({" + ','.join(map(str, remaining)) + "}) do")
assert builder.reviewed_hold_test_source(probe, {}) == probe
negative_controls = []


def reject_adapter(label, test_source, drafts):
    try:
        builder.reviewed_hold_test_source(test_source, drafts)
    except AssertionError:
        negative_controls.append(label)
    else:
        raise AssertionError('Accepted negative: ' + label)


for qid in all_drafts:
    for field in builder.FIELDS:
        altered = copy.deepcopy(all_drafts)
        altered[qid][field] += ' unreviewed'
        reject_adapter(qid + '/' + field + '/altered', probe, altered)
        for mutation in ('null', 'deleted'):
            missing = copy.deepcopy(all_drafts)
            if mutation == 'null':
                missing[qid][field] = None
            else:
                del missing[qid][field]
            reject_adapter(qid + '/' + field + '/' + mutation, probe, missing)
    reject_adapter(qid + '/title-only', probe, {qid: {'title': all_drafts[qid]['title']}})
reject_adapter('changed-historical-anchor', probe.replace('placeholder', 'changed'), all_drafts)
reject_adapter('duplicate-historical-anchor', probe + '\n' + probe, all_drafts)


def run_probe(identities, placeholder=None):
    lua = LuaRuntime(register_eval=False, register_builtins=False)
    lua.execute('A={quests={}}')
    for qid, title in identities.items():
        lua.execute('A.quests[' + str(qid) + ']={en=' + json.dumps(title) + '}')
    if placeholder is not None:
        lua.execute('A.quests[' + str(placeholder) + "]={en='Unreviewed placeholder'}")
    lua.execute(changed)


identities = {qid: new_routes[qid] for qid in all_drafts}
run_probe(identities)
for qid in all_drafts:
    wrong = dict(identities)
    wrong[qid] = 'Wrong same-title identity'
    try:
        run_probe(wrong)
    except LuaError:
        negative_controls.append(qid + '/wrong-English-title')
    else:
        raise AssertionError('Wrong title accepted')
for placeholder in remaining:
    try:
        run_probe(identities, placeholder)
    except LuaError:
        negative_controls.append(str(placeholder) + '/remaining-exclusion')
    else:
        raise AssertionError('Historical exclusion removed: ' + str(placeholder))

log_path = D / 'scope-guard-review-python-tests.log'
log = log_path.read_text(encoding='utf8')
assert 'Ran 24 tests' in log and log.rstrip().endswith('OK')
assert 'test_reviewed_alliance_reagents_require_exact_fields_and_keep_other_exclusions' in log
assert 'test_reviewed_forever_forge_requires_exact_reviewed_fields_and_identity' in log
assert {path: sha(R / path) for path in code_paths} == code_before
assert all(sha(path) == expected for path, expected in protected.items())
assert not subprocess.run(['git', 'diff', '--check', '--', *code_paths], cwd=R,
                          capture_output=True, check=True).stdout

report = {
    'result': 'PASS',
    'reviewer': 'Fresh independent code reviewer for the narrow 2500/2501 build-scope fix',
    'checkedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'scope': 'Build assertion adapter and one regression test only; no translation edits or publication.',
    'findings': [],
    'codeSHA256': code_before,
    'sourceReview': {
        'semanticDiff': 'Only two route identities and ten exact field SHA-256 guards added; one regression method added.',
        'rawCodeNewlines': 'Both Python files are LF; existing semantic code matches HEAD after removing only this narrow change.',
        'forgeGuardUnchanged': True,
        'historicalExcludedIDsUnchanged': old_exclusions,
        'remainingExclusionsWithOnlyReagentRoutes': remaining,
        'allOtherCodeUnchanged': True,
        'generatedBuildCopyOnly': 'build() rejects output inside BASE/translations, copies BASE into fresh output, and adapts only addon/BuildSource/tests.lua.',
        'noBroadBypass': True,
        'fieldProof': field_proofs,
        'currentOwnIDMetadata': {qid: {'name': metadata[qid]['ownQuest']['name'], 'side': 1,
                                     'htmlSHA256': metadata[qid]['sourceHTMLSHA256'],
                                     'availableFields': metadata[qid]['availableFields']} for qid in all_drafts},
        'chainGroup': selection['reviewGroups']['badlands_routes'][0],
        'sourceCaveat': '2501 UA Both metadata differs from current own-ID Alliance side1; current English Ghak/Thelsamar dialogue controls.'
    },
    'tests': {
        'actualCommand': 'python -B -X utf8 -m unittest discover -s tools -p test_build_release.py -v',
        'actualResult': '24 tests PASS, including all ReviewedRouteExclusionTests and the new regression.',
        'logFile': log_path.name,
        'logSHA256': sha(log_path),
        'additionalNegativeControlsRejected': negative_controls,
        'additionalNegativeControlCount': len(negative_controls),
        'unmodifiedSnapshotSHA256': sha(base_snapshot)
    },
    'preservation': {
        'BASEFilesByteIdenticalToPreviousWorktree': len(base_names),
        'originalStarterSnapshotUnchanged': True,
        'allFrozenAuthorFilesVerified': sum(len(row['sha256']) for row in frozen['partitions'].values()),
        'allCandidateFilesVerified': 15,
        'protectedFilesUnchangedDuringReview': len(protected),
        'integratedBuildInputHashesUnchanged': True,
        'all83PriorLuaGroupsSourcePrefixPreserved': True,
        'twoNewLuaGroupsAppended': True,
        'plannedLuaGroupCount': 85,
        'priorValidationSHA256': sha(previous_validation_path),
        'r2FullBuildStatus': 'Not executed by this reviewer; root must run and validate the fresh r2 build before publishing.'
    },
    'evidenceSHA256': {
        'scope-guard-fix.json': sha(W / 'scope-guard-fix.json'),
        'selection.json': sha(W / 'selection.json'),
        'frozen-author-manifests.json': sha(W / 'frozen-author-manifests.json'),
        'badlands_routes/frozen-artifact-hashes.json': sha(W / 'badlands_routes/frozen-artifact-hashes.json'),
        'independent-review/badlands_routes.json': sha(D / 'badlands_routes.json'),
        'independent-review/badlands_routes-correction-review.json': sha(D / 'badlands_routes-correction-review.json'),
        'current-primary-own-id-metadata.json': sha(W / 'current-primary-own-id-metadata.json'),
        'upstream-reference.json': sha(W / 'upstream-reference.json'),
        'pre-publication-api-pins.json': sha(W / 'pre-publication-api-pins.json'),
        'build-input-freeze.json': sha(W / 'build-input-freeze.json'),
        'new-routing-test-source.json': sha(W / 'new-routing-test-source.json'),
        'helper': sha(Path(__file__))
    },
    'upstreamPinsReviewed': read(W / 'upstream-reference.json'),
    'claimLimit': 'Independent code/evidence review and listed automated controls; no native proofreading, live client verification, or completed r2 release claim.'
}
output = D / 'scope-guard-review.json'
output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
print(json.dumps({'result': report['result'], 'report': str(output), 'reportSHA256': sha(output),
                  'negativeControls': len(negative_controls), 'protectedFiles': len(protected)}))
