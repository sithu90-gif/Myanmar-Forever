from pathlib import Path
import copy, datetime, hashlib, json, re, runpy, sys
ROOT = Path.cwd()
W = ROOT / 'work/afternoon-2026-12-06'
P = W / 'magram_routes'
O = W / 'independent-review'
R = ROOT / 'work/Myanmar-Forever-v1.2.33'
rd = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
ts = lambda t: hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
wr = lambda n, v: (O / n).write_text(json.dumps(v, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
manifest = rd(P / 'frozen-artifact-hashes.json')
frozen = manifest['sha256']
def check_frozen():
    actual = {n: sha(P / n) for n in frozen}
    assert actual == frozen
    reg = rd(W / 'frozen-author-manifests.json')['partitions']['magram_routes']
    assert reg['sha256'] == frozen and reg['manifestSHA256'] == sha(P / 'frozen-artifact-hashes.json')
    return actual
before = check_frozen()
O.mkdir(exist_ok=True)
# Execute the real validators without changing any validation or author-owned bytes.
def redirected_run(target, arguments, expected, receipt):
    original = Path.write_text
    writes = []
    def redirected(path, data, *args, **kwargs):
        assert path.resolve() == expected.resolve(), ('Unexpected write', path)
        writes.append(str(path))
        return original(receipt, data, *args, **kwargs)
    Path.write_text = redirected
    saved = sys.argv[:]
    sys.argv = [str(target)] + arguments
    try:
        runpy.run_path(str(target), run_name='__main__')
    finally:
        Path.write_text = original
        sys.argv = saved
    assert writes == [str(expected)]
    return {'target': str(target.relative_to(ROOT)), 'targetSHA256': sha(target), 'arguments': arguments, 'terminalWrite': str(expected.relative_to(ROOT)), 'receipt': str(receipt.relative_to(ROOT)), 'receiptSHA256': sha(receipt), 'method': 'Actual file executed unchanged with runpy; only terminal Path.write_text redirected; unexpected writes rejected.'}
root_call = redirected_run(W / 'verify_workers.py', ['magram_routes'], P / 'raw-source-proof-audit-magram_routes.json', O / 'magram_routes-review-raw.json')
contracts_call = redirected_run(P / 'check_contracts.py', [], P / 'contract-negative-cases.json', O / 'magram_routes-review-contracts.json')
rawreport = rd(O / 'magram_routes-review-raw.json')
contractreport = rd(O / 'magram_routes-review-contracts.json')
assert rawreport['sourcedFields'] == 60 and rawreport['enabledFields'] == 58
assert len(contractreport['negativeCases']) == 63
sys.path.insert(0, str(R / 'tools'))
from fetch_quest_sources import parse_wowhead, clean
sys.path.insert(0, str(R / 'Myanmar_Forever_NorthshireTest/BuildSource'))
from linguistic_lint import lint, occurrences
sel = rd(W / 'selection.json')
rows = sel['groups']['magram_routes']
english = rd(P / 'english-sources.json')
edited = rd(P / 'edited.json')
bounds = rd(P / 'source-boundaries.json')
rootmeta = rd(W / 'current-primary-own-id-metadata.json')['records']
installed = rd(W / 'installed-records.json')
metadata = rd(W / 'metadata.json')
metadataref = rd(W / 'metadata-reference.json')
assert sha(W / 'installed-records.json') == metadataref['decodedInstalledRecordsSHA256']
assert len(installed) == metadataref['questCount'] == 6098
assert installed == metadata
maintained = rd(W / 'maintained-pronunciations.json')
pn = rd(P / 'pronunciations.json')
exceptions = rd(P / 'annotation-exceptions.json')
assert not lint(edited, pn, exceptions)
audits = {str(r['id']): r for r in rd(P / 'review-audit.json')}
prov = rd(P / 'comparison-provenance.json')
fields = prov['fields']
assert set(english) == set(edited) == set(audits) == {str(r['id']) for r in rows}
primary_records = []
fieldhashes = []
matched_annotations = []
dec = json.JSONDecoder()
for row in rows:
    q = str(row['id'])
    path = P / (q + '-wowhead.html')
    raw = path.read_text(encoding='utf-8')
    primary = parse_wowhead(raw)
    assert primary == english[q]['english']
    assert sha(path) == english[q]['sourceHTMLSHA256'] == english[q]['sourceSHA256']
    own = [dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\[' + q + r'\],\s*', raw)]
    gather = []
    for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*', raw):
        table = dec.raw_decode(raw[m.end():])[0]
        if q in table:
            gather.append(table[q])
    assert own and all(o == own[0] for o in own)
    assert gather and all(g == gather[0] for g in gather)
    assert own[0]['id'] == int(q) and own[0]['name'] == primary['title']
    assert own[0] == bounds[q]['ownQuest'] == rootmeta[q]['ownQuest']
    assert gather[0] == bounds[q]['ownGatherer'] == rootmeta[q]['ownGatherer']
    assert row['metadata'] == installed[q]['S'] == bounds[q]['installedSummary'] == rootmeta[q]['installedSummary']
    assert row['installedRecord'] == installed[q] == bounds[q]['installedRecord']
    assert row['uaVariants'] == bounds[q]['uaVariants']
    assert rootmeta[q]['UAEnglishTitles'] == sorted({v['en'] for v in row['uaVariants']})
    assert primary['title'].casefold() in {v['en'].casefold() for v in row['uaVariants']}
    assert own[0].get('envChange', {}).get('status') != 'removed'
    assert not re.search(r'<NYI>|REUSE ME|\bUnused\b', primary['title'], re.I)
    stripped = re.sub(r'<script\b[^>]*>.*?</script>', '', raw, flags=re.S | re.I)
    patterns = {'objective': r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>\s*(.*?)(?:<table|<ul|<h2|<div class="pad")', 'detail': r'<h2[^>]*>Description</h2>(.*?)(?:<h2|<div class="pad")'}
    patterns.update({f: r'<div id="lknlksndgg-' + h.lower() + r'"[^>]*>(.*?)</div>' for f, h in [('progress', 'Progress'), ('complete', 'Completion')]})
    fragments = {}
    for f, pattern in patterns.items():
        m = re.search(pattern, stripped, re.S)
        fragment = m[1] if m else ''
        if f in ['progress', 'complete'] and not fragment:
            heading = 'Progress' if f == 'progress' else 'Completion'
            for hm in re.finditer(r'<h2\b[^>]*>(.*?)</h2>', stripped, re.S | re.I):
                if clean(hm[1]) == heading:
                    fragment = re.split(r'<(?:table|ul|h2|div)\b', stripped[hm.end():], maxsplit=1, flags=re.I)[0]
                    break
        links = [{'type': t, 'id': int(i), 'label': clean(label)} for t, i, label in re.findall(r'<a[^>]+href="[^"]*?/(item|npc|object|spell|faction|zone|quest)(?:%3D|=)(\d+)[^"]*"[^>]*>(.*?)</a>', fragment, re.S)]
        assert (clean(fragment) or None) == primary[f]
        assert bounds[q]['fieldLinkedIdentities'][f] == {'fragmentSHA256': ts(fragment), 'links': links}
        fragments[f] = {'fragmentSHA256': ts(fragment), 'links': links, 'available': primary[f] is not None}
    tables = [clean(m[0]) for m in re.finditer(r'<table\b.*?</table>', raw, re.S)]
    assert tables == bounds[q]['allTableLabels']
    provided = installed[q]['S'].get('11')
    provided_tables = []
    if provided:
        for m in re.finditer(r'<table\b.*?</table>', raw, re.S):
            if re.search(r'/item(?:%3D|=)' + str(provided) + r'(?:[/?"#]|\b)', m[0]):
                provided_tables.append(clean(m[0]))
        assert provided_tables
    for f in ['title', 'detail', 'objective', 'progress', 'complete']:
        en = primary[f]
        my = edited[q][f]
        a = audits[q]['fields'][f]
        assert a['englishSHA256'] == ts(en)
        for key in ['myanmarSHA256', 'editedSHA256', 'finalEditedSHA256', 'readFinalEditedSHA256', 'readMyanmarSHA256']:
            assert a[key] == ts(my), (q, f, key)
        assert a['sourceHTMLSHA256'] == sha(path)
        assert fields[q][f]['englishSHA256'] == ts(en)
        assert fields[q][f]['editedSHA256'] == ts(my)
        if my:
            assert my.count('\n') == en.count('\n') and my.count('\n\n') == en.count('\n\n')
            assert my.count('<') == en.count('<') and my.count('>') == en.count('>')
            assert sorted(re.findall(r'<(?:name|race|class|gender|level)>', en)) == sorted(re.findall(r'<(?:name|race|class|gender|level)>', my))
            for o in occurrences(my):
                if o['annotation'] and o['term'] in maintained:
                    assert o['annotation'] == maintained[o['term']]
                    matched_annotations.append({'id': int(q), 'field': f, 'term': o['term'], 'phonetic': o['annotation']})
        fieldhashes.append({'id': int(q), 'field': f, 'englishSHA256': ts(en), 'reviewedMyanmarSHA256': ts(my), 'state': 'enabled' if my else 'held' if en else 'unavailable'})
    primary_records.append({'id': int(q), 'sourceHTMLSHA256': sha(path), 'ownQuest': own[0], 'ownGatherer': gather[0], 'installedSummary': installed[q]['S'], 'providedS11': provided, 'providedPrimaryTables': provided_tables, 'actualTables': [t for t in tables if not t.startswith('Series') and t not in ['Quick Facts', 'Screenshots', 'Videos']], 'fieldBoundaries': fragments, 'UAVariantCount': len(row['uaVariants']), 'UAFieldStates': [{f: v.get(f) is not None for f in ['title', 'detail', 'objective', 'progress', 'complete']} for v in row['uaVariants']]})
# Independent request/response/index accounting supplements the unchanged root validator.
pairs = set()
raw_batches = []
for batch in prov['batchFiles']:
    reqpath, respath, ixpath = [P / batch[k] for k in ['requestFile', 'responseFile', 'indexFile']]
    for path, k in [(reqpath, 'requestSHA256'), (respath, 'responseSHA256'), (ixpath, 'indexSHA256')]:
        assert sha(path) == batch[k]
    req, response, indexes = rd(reqpath), rd(respath), rd(ixpath)
    assert not response.get('isError')
    payload = response['structuredContent']
    mirrored = [json.loads(c['text']) for c in response['content'] if c.get('type') == 'text' and c['text'].startswith('{')]
    assert mirrored == [payload]
    texts = payload['translations'][0]['translations']
    assert req['targetLangs'] == ['MY'] and payload['translations'][0]['targetLang'] == 'MY'
    assert len(req['text']) == len(indexes) == len(texts) == batch['textCount']
    assert sum(map(len, req['text'])) == batch['textCharacters'] < 5000
    for i, (en, identity, actual) in enumerate(zip(req['text'], indexes, texts)):
        q, f = str(identity['id']), identity['field']
        assert identity['text'] == en == english[q]['english'][f]
        m = fields[q][f]
        assert m['rawDeepLRequestFile'] == reqpath.name and m['rawDeepLResponseFile'] == respath.name and m['rawDeepLIndexFile'] == ixpath.name
        assert m['requestIndex'] == m['responseIndex'] == i and m['responseTargetIndex'] == 0
        assert m['englishSHA256'] == ts(en) and m['rawDeepLSHA256'] == ts(actual['text'])
        assert actual['detectedSourceLanguage'] == 'EN'
        assert (q, f) not in pairs
        pairs.add((q, f))
    raw_batches.append({'request': reqpath.name, 'requestSHA256': sha(reqpath), 'response': respath.name, 'responseSHA256': sha(respath), 'index': ixpath.name, 'indexSHA256': sha(ixpath), 'fields': len(texts), 'characters': sum(map(len, req['text'])), 'ignoredParameters': payload.get('ignoredParameters', [])})
assert len(pairs) == 60
holds = rd(P / 'held-fields.json')
assert {(h['id'], h['field']) for h in holds} == {(92743, 'detail'), (92743, 'objective')}
for h in holds:
    q, f = str(h['id']), h['field']
    assert edited[q][f] is None and h['sourceEnglish'] == english[q]['english'][f]
    assert sha(P / h['sourceHTMLFile']) == h['sourceHTMLSHA256']
    m = h['rawprovenance']
    assert m['englishSHA256'] == ts(h['sourceEnglish']) and m['rawDeepLSHA256'] == ts(h['rawDeepLProposal'])
    assert rd(P / m['rawDeepLResponseFile'])['structuredContent']['translations'][0]['translations'][m['responseIndex']]['text'] == h['rawDeepLProposal']
    assert all(sha(P / n) == hashvalue for n, hashvalue in h['additionalPrimaryEvidence'].items())
for c in rd(P / 'identity-contracts.json')['contracts']:
    q, f = str(c['id']), c['field']
    assert c['englishSHA256'] == ts(english[q]['english'][f]) and c['myanmarSHA256'] == ts(edited[q][f])
    assert all(term.casefold() in english[q]['english'][f].casefold() for term in c['englishTerms'])
after = check_frozen()
assert before == after
report = {'result': 'PASS', 'checkedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'frozenManifestSHA256': sha(P / 'frozen-artifact-hashes.json'), 'frozenFilesBefore': before, 'frozenFilesAfter': after, 'actualRootValidator': root_call, 'actualContractValidator': contracts_call, 'actualRootSourcedFields': 60, 'actualRootEnabledFields': 58, 'actualContractRejectedControls': 63, 'questCount': 13, 'fieldSlots': 65, 'fieldHashes': fieldhashes, 'primaryRecords': primary_records, 'rawBatches': raw_batches, 'rawInputsAccountedExactlyOnce': len(pairs), 'heldProposalsVerified': 2, 'unavailableSlotsVerified': len([f for f in fieldhashes if f['state'] == 'unavailable']), 'maintainedAnnotationsVerified': matched_annotations, 'checks': 'Real root lint/validate_fields; canonical field/hash aliases; exact own-ID raw primary and type5 Gatherer; installed decoded metadata; all field fragments and linked identities and actual objective/provided tables; original raw response mirror/index/hash/cardinality/accounting; frozen integrity before and after.', 'claim': 'Machine/source evidence supplements actual independent full English/Myanmar reread; native Myanmar, new pronunciation, current live-client and controller verification remain pending.'}
wr('magram_routes-review-integrity.json', report)
print(json.dumps({'result': 'PASS', 'frozenFiles': len(frozen), 'slots': len(fieldhashes), 'rawInputs': len(pairs), 'negativeControls': len(contractreport['negativeCases'])}))
