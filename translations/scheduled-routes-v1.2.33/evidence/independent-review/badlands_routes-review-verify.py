from pathlib import Path
import json, hashlib, sys, re, copy, datetime
I = Path(__file__).resolve().parent
W = I.parent
P = W / 'badlands_routes'
R = W.parent / 'Myanmar-Forever-v1.2.33'
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
th = lambda t: hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write = lambda name, value: (I / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
freeze = read(P / 'frozen-artifact-hashes.json')
before = {n: sha(P / n) for n in freeze['sha256']}
assert before == freeze['sha256'] and len(before) == 65
registered = read(W / 'frozen-author-manifests.json')['partitions']['badlands_routes']
assert registered['manifestSHA256'] == sha(P / 'frozen-artifact-hashes.json')
assert registered['sha256'] == before
root_path = W / 'verify_workers.py'
root_src = root_path.read_text(encoding='utf8')
old = "(W/filename if len(groups)==3 else W/groups[0]/filename).write_text"
new = "(W/'independent-review'/'badlands_routes-review-raw.json').write_text"
assert root_src.count(old) == 1
saved_argv = sys.argv[:]
sys.argv = [str(root_path), 'badlands_routes']
exec(compile(root_src.replace(old, new), str(root_path), 'exec'), {'__file__': str(root_path), '__name__': '__main__'})
sys.argv = saved_argv
# The complete frozen author control suite is rerun with its terminal write only redirected.
author_path = P / 'author_verify.py'
author_src = author_path.read_text(encoding='utf8')
old = '(P/"author-check-receipt.json").write_text'
new = '(W/"independent-review/badlands_routes-review-authorchecks.json").write_text'
assert author_src.count(old) == 1
exec(compile(author_src.replace(old, new), str(author_path), 'exec'), {'__file__': str(author_path), '__name__': '__main__'})
sys.path.insert(0, str(R / 'tools'))
import build_release as b
from fetch_quest_sources import parse_wowhead, clean
sys.path.insert(0, str(R / 'Myanmar_Forever_NorthshireTest/BuildSource'))
from linguistic_lint import lint, occurrences
selection = read(W / 'selection.json')
e = read(P / 'english-sources.json')
d = read(P / 'edited.json')
bound = read(P / 'source-boundaries.json')
installed = read(W / 'installed-records.json')
metadata = read(W / 'metadata.json')
current = read(W / 'current-primary-own-id-metadata.json')['records']
audit = {str(x['id']): x for x in read(P / 'review-audit.json')}
prov = read(P / 'comparison-provenance.json')
core = read(W / 'maintained-pronunciations.json')
pn = read(P / 'pronunciations.json')
assert len(core) == 5964
assert not lint(d, pn, read(P / 'annotation-exceptions.json'))
assert set(e) == set(d) == set(audit) == {str(x['id']) for x in selection['groups']['badlands_routes']}
fields = ['title', 'detail', 'objective', 'progress', 'complete']
rows = {str(x['id']): x for x in selection['groups']['badlands_routes']}
metadata_rows = []
field_rows = []
seen = set()
input_counts = {}
raw_evidence = []
dec = json.JSONDecoder()
for q in e:
    html_path = P / (q + '-wowhead.html')
    html = html_path.read_text(encoding='utf8')
    own = [dec.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\[' + q + r'\],\s*', html)]
    gather = []
    for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*', html):
        table = dec.raw_decode(html[m.end():])[0]
        if q in table:
            gather.append(table[q])
    assert own and all(x == own[0] for x in own)
    assert gather and all(x == gather[0] for x in gather)
    assert own[0]['id'] == int(q)
    assert own[0] == bound[q]['ownQuest'] == current[q]['ownQuest']
    assert gather == bound[q]['ownGathererRecords']
    assert gather[0] == current[q]['ownGatherer']
    assert own[0]['name'] == gather[0]['name_enus'] == e[q]['en'] == e[q]['english']['title']
    assert own[0]['side'] == gather[0]['_side']
    assert gather[0]['reqclass'] == 0 and gather[0]['reqrace'] == 0
    assert own[0]['reqlevel'] == installed[q]['S']['4']
    assert own[0]['level'] == installed[q]['S']['5']
    assert installed[q] == metadata[q] == rows[q]['installedRecord'] == bound[q]['installedRecord']
    assert rows[q]['metadata'] == installed[q]['S'] == current[q]['installedSummary']
    assert bound[q]['uaVariants'] == rows[q]['uaVariants']
    assert current[q]['UAEnglishTitles'] == sorted({v['en'] for v in rows[q]['uaVariants']})
    assert all(v['en'].casefold() == e[q]['en'].casefold() for v in rows[q]['uaVariants'])
    assert not re.search(r'<NYI>|REUSE ME|\bUnused\b', e[q]['en'], re.I)
    assert parse_wowhead(html) == e[q]['english']
    assert sha(html_path) == e[q]['sourceSHA256'] == e[q]['sourceHTMLSHA256'] == bound[q]['sourceHTMLSHA256'] == current[q]['sourceHTMLSHA256']
    body = html[html.index('<h1 class="heading-size-1"'):]
    body = re.split(r'<h2[^>]*>(?:Gains|Related)</h2>|See if you', body, maxsplit=1)[0]
    body = re.sub(r'<script\b[^>]*>.*?</script>', '', body, flags=re.S)
    links = [{'kind': k, 'id': int(i), 'text': clean(t)} for k, i, t in re.findall(r'<a[^>]*href="/forever/(item|npc|object|spell)=(\d+)[^"]*"[^>]*>(.*?)</a>', body, re.S)]
    assert clean(body) == bound[q]['sourceBody'] and links == bound[q]['linkedIdentities']
    metadata_rows.append({'id': int(q), 'sourceHTMLSHA256': sha(html_path), 'ownID': own[0]['id'], 'side': own[0]['side'], 'reqclass': gather[0]['reqclass'], 'reqrace': gather[0]['reqrace'], 'requiredLevel': own[0]['reqlevel'], 'questLevel': own[0]['level'], 'installedS11': installed[q]['S'].get('11'), 'aliases': current[q]['UAEnglishTitles'], 'ownExactIDAndInstalledMatch': True})
    for f in fields:
        en = e[q]['english'][f]
        my = d[q][f]
        a = audit[q]['fields'][f]
        pr = prov['fields'][q][f]
        assert a['englishSHA256'] == pr['englishSHA256'] == th(en)
        for alias in ['editedSHA256', 'finalEditedSHA256', 'myanmarSHA256']:
            assert a[alias] == th(my), (q, f, alias)
        assert pr['editedSHA256'] == th(my)
        boundary = bound[q]['boundary'][f]
        assert boundary['present'] == bool(en)
        assert boundary['paragraphs'] == (len(en.split('\n\n')) if en else 0)
        assert boundary['markers'] == re.findall(r'<[^>]+>', en or '')
        if en is None:
            assert my is None and a['rawDeepLSHA256'] is None and pr['rawDeepLSHA256'] is None
        else:
            assert len(en.split('\n\n')) == len(my.split('\n\n'))
            assert len(re.findall(r'<[^>]+>', en)) == len(re.findall(r'<[^>]+>', my))
            assert re.findall(r'<(?:name|class|race)>', en) == re.findall(r'<(?:name|class|race)>', my)
            req = read(P / pr['rawDeepLRequestFile'])
            res = read(P / pr['rawDeepLResponseFile'])
            ix = read(P / pr['rawDeepLIndexFile'])
            ri, oi, ti = pr['requestIndex'], pr['responseIndex'], pr['responseTargetIndex']
            sc = res['structuredContent']
            assert req['text'][ri] == en and ix[ri]['text'] == en
            assert ix[ri]['id'] == int(q) and ix[ri]['field'] == f and ix[ri]['englishSHA256'] == th(en)
            assert req['targetLangs'] == ['MY'] and 'sourceLang' not in req and 'source_lang' not in req
            raw = sc['translations'][ti]['translations'][oi]
            assert raw['detectedSourceLanguage'] == 'EN'
            assert th(raw['text']) == pr['rawDeepLSHA256'] == a['rawDeepLSHA256']
            assert len(sc['translations'][ti]['translations']) == len(req['text']) == len(ix)
            pair = (pr['rawDeepLRequestFile'], ri)
            assert pair not in seen
            seen.add(pair)
            input_counts[pr['rawDeepLRequestFile']] = len(req['text'])
        field_rows.append({'id': int(q), 'field': f, 'englishSHA256': th(en), 'reviewedMyanmarSHA256': th(my), 'paragraphCount': boundary['paragraphs'], 'markers': boundary['markers'], 'result': 'PASS'})
        for occurrence in occurrences(my or ''):
            if occurrence['annotation']:
                term, annotation = occurrence['term'], occurrence['annotation']
                assert pn[term] == annotation
                if term in core:
                    assert core[term] == annotation
for batch in prov['batchFiles']:
    req = read(P / batch['requestFile'])
    res = read(P / batch['responseFile'])
    for key in ['request', 'response', 'index']:
        assert sha(P / batch[key + 'File']) == batch[key + 'SHA256']
    json_payloads = []
    for content in res['content']:
        if content['type'] == 'text' and content['text'].startswith('{'):
            json_payloads.append(json.loads(content['text']))
    assert len(json_payloads) == 1 and json_payloads[0] == res['structuredContent']
    assert sum(map(len, req['text'])) < 5000 and len(req['text']) <= 50
    raw_evidence.append(dict(batch, inputs=len(req['text']), characters=sum(map(len, req['text'])), contentAndStructuredOutputEqual=True))
assert len(seen) == sum(input_counts.values()) == 89
assert len(list(P.glob('deepl-*-request.json'))) == 4
assert len(field_rows) == 95 and sum(x['englishSHA256'] is None for x in field_rows) == 6
# Validate alias evidence against literal exact primary infobox identities.
for alias in read(P / 'npc-alias-evidence.json')['aliases']:
    html_path = P / (str(alias['sourceQuestID']) + '-wowhead.html')
    html = html_path.read_text(encoding='utf8').replace('\\/', '/')
    assert alias['sourceHTMLSHA256'] == sha(html_path)
    assert alias['infoboxIdentity'] in html
    assert ('npc=' + str(alias['npcID']) + '/') in alias['infoboxIdentity']
    assert (']' + alias['fullEnglish'] + '[/url]') in alias['infoboxIdentity']
# Every selected task contract's canonical English terms are tested against its actual source field.
for contract in read(P / 'identity-contracts.json')['contracts']:
    q, f = str(contract['id']), contract['field']
    assert contract['englishSHA256'] == th(e[q]['english'][f])
    assert all(term.casefold() in e[q]['english'][f].casefold() for term in contract['englishTerms'])
    assert all(term.casefold() in d[q][f].casefold() for term in contract['terms'])
for key, value in read(P / 'semantic-contracts.json')['englishSHA256'].items():
    q, f = key.split('.')
    assert value == th(e[q]['english'][f])
# Independent controls target meaning/bindings; these operate solely on temporary in-memory copies.
def check_meaning(v):
    for q, fs in e.items():
        for f, en in fs['english'].items():
            if en is None:
                assert v[q][f] is None
    assert 'Buzzard Wings (ဘဇတ်ဒ် ဝင်းဇ်) 4' in v['703']['objective']
    assert 'Stonevault Bonesnappers (စတုန်းဗော့လ်တ် ဘုန်းစနက်ပါဇ်) 12' in v['739']['objective']
    assert 'Scrap Metal (စကရက်ပ် မက်တယ်လ်) 7' in v['733']['objective']
    assert 'Unstudied Artifacts (အန်စတဒီးဒ် အာတီဖက်တ်စ်) 8 ခု' in v['97617']['objective']
    assert "Explorers' League Mining Helmet (အိတ်စ်ပလိုရာစ် လိဂ် မိုင်းနင်း ဟဲလ်မက်တ်) တစ်လုံး" in v['97617']['objective']
    assert 'Pristine Mattock (ပရစ်စတင်း မဲတော့ခ်) တစ်ချောင်း' in v['97617']['objective']
    assert 'လုံခြုံတယ်' in v['97617']['detail'] and 'ယူသွားခံထားရတာလည်း မဟုတ်ဘူး' in v['97617']['detail'] and 'နှစ်ခုလုံး' in v['97617']['detail']
    assert 'အနောက်ဘက်မှ လာသည်' in v['739']['detail']
    assert 'အနောက်တောင်ဘက် Badlands' in v['738']['detail'] and 'တောင်ဘက်အကျဆုံး' in v['738']['detail']
    assert 'အနောက်ဘက်' in v['733']['detail'] and 'Dustbelch Grotto' in v['733']['detail']
    assert 'အရှေ့ဘက်ကို သွားပြီး' in v['97663']['detail']
    assert 'Camp Cagg (ကဲမ့်ပ် ကက်ဂ်) ရဲ့ အရှေ့မြောက်ဘက်' in v['78830']['detail']
    assert 'အရှင်လတ်လတ် မျှားစာလိုမယ်' in v['78830']['detail']
    assert 'မျှားစာကို တခြားနေရာမှာ ရှာရမယ်' in v['78830']['detail']
    assert 'ရှိချင်ရှိမယ်' in v['78830']['detail']
    assert 'သူ့ကို မတားရင်' in v['722']['detail']
    assert 'ငွေတတ်နိုင်ပြီ' in v['97663']['complete']
    assert 'နှစ်ဦး' in v['732']['complete'] and 'အမြွှာ Blacklash' in v['732']['complete']
    assert 'ပုံဖော်ထားပုံရသည်' in v['78823']['detail'] and 'ကြောက်ရွံ့မှုနှင့် အံ့ဩရိုသေမှု' in v['78823']['detail'] and 'ပိုသိနိုင်ဖွယ်ရှိသည်' in v['78823']['detail']
    assert 'စက်အမှတ် #19' in v['708']['detail']
    for q, f in [('734', 'detail'), ('734', 'complete'), ('777', 'objective')]:
        assert 'Cog #5 (ကော့ဂ် နံပါတ်ငါး)' in v[q][f]
    for q, f in [('734', 'detail'), ('777', 'progress')]:
        assert 'ချုပ်နှောင်ကွင်း' in v[q][f] and 'ခြေချင်း' not in v[q][f]
    t = v['97663']['objective']
    stages = ['တွေကို သတ်ပြီး', 'ကို ရယူပါ။', 'အဲဒီပစ္စည်းတွေကို သုံးပြီး', 'ပွတ်ကူးယူပါ။', 'ထံ ပြန်သွားပါ။']
    positions = [t.index(x) for x in stages]
    assert positions == sorted(positions)
check_meaning(d)
negative = []
def reject(label, q, f, old, new):
    assert old in d[q][f]
    candidate = copy.deepcopy(d)
    candidate[q][f] = candidate[q][f].replace(old, new, 1)
    assert candidate[q][f] != d[q][f]
    try:
        check_meaning(candidate)
    except (AssertionError, ValueError, TypeError):
        negative.append({'case': label, 'id': int(q), 'field': f, 'originalSHA256': th(d[q][f]), 'mutatedSHA256': th(candidate[q][f]), 'result': 'rejected'})
        return
    raise AssertionError('Independent semantic bad control accepted: ' + label)
cases = [
    ('Same-digit-multiset count target swap', '97617', 'objective', '8 ခု', 'တစ်ခု'),
    ('One helmet becomes eight', '97617', 'objective', 'တစ်လုံး', '8 လုံး'),
    ('One mattock becomes two', '97617', 'objective', 'တစ်ချောင်း', 'နှစ်ချောင်း'),
    ('Reverse not-picked-clean', '97617', 'detail', 'ယူသွားခံထားရတာလည်း မဟုတ်ဘူး', 'ယူသွားခံထားရတာလည်း ဟုတ်တယ်'),
    ('Replace both requirements with either', '97617', 'detail', 'နှစ်ခုလုံး', 'တစ်ခုခု'),
    ('Twelve Bonesnappers becomes thirteen', '739', 'objective', '12', '13'),
    ('Four wings becomes five', '703', 'objective', '4 ခု', '5 ခု'),
    ('Seven Scrap Metal becomes six', '733', 'objective', '7 ခု', '6 ခု'),
    ('Change Engine identifier', '708', 'detail', '#19', '#91'),
    ('Change Cog identifier', '777', 'objective', '#5', '#6'),
    ('Add unsupported leg-only shackles', '734', 'detail', 'ချုပ်နှောင်ကွင်း', 'ခြေချင်း'),
    ('Reverse west-origin tracks', '739', 'detail', 'အနောက်ဘက်မှ လာသည်', 'အနောက်ဘက်သို့ သွားသည်'),
    ('Reverse southwest Badlands', '738', 'detail', 'အနောက်တောင်ဘက် Badlands', 'အရှေ့မြောက်ဘက် Badlands'),
    ('Reverse southmost dig', '738', 'detail', 'တောင်ဘက်အကျဆုံး', 'မြောက်ဘက်အကျဆုံး'),
    ('Reverse Dustbelch direction', '733', 'detail', 'အနောက်ဘက်', 'အရှေ့ဘက်'),
    ('Reverse pack search east', '97663', 'detail', 'အရှေ့ဘက်ကို သွားပြီး', 'အနောက်ဘက်ကို သွားပြီး'),
    ('Reverse Cagg northeast', '78830', 'detail', 'အရှေ့မြောက်ဘက်', 'အနောက်တောင်ဘက်'),
    ('Dead bait replaces live', '78830', 'detail', 'အရှင်လတ်လတ် မျှားစာလိုမယ်', 'သေနေသော မျှားစာလိုမယ်'),
    ('Find bait locally rather than elsewhere', '78830', 'detail', 'မျှားစာကို တခြားနေရာမှာ ရှာရမယ်', 'မျှားစာကို ဒီနေရာမှာ ရှာရမယ်'),
    ('Remove nest uncertainty', '78830', 'detail', 'ရှိချင်ရှိမယ်', 'ရှိတယ်'),
    ('Invert Magregan conditional', '722', 'detail', 'သူ့ကို မတားရင်', 'သူ့ကို တားရင်'),
    ('Remove hut affordability', '97663', 'complete', 'ငွေတတ်နိုင်ပြီ', 'အခမဲ့ဖြစ်ပြီ'),
    ('Replace twins with one', '732', 'complete', 'နှစ်ဦး', 'တစ်ဦး'),
    ('Remove drawing uncertainty', '78823', 'detail', 'ပုံဖော်ထားပုံရသည်', 'ပုံဖော်ထားသည်'),
    ('Remove awe while retaining fear', '78823', 'detail', 'ကြောက်ရွံ့မှုနှင့် အံ့ဩရိုသေမှု', 'ကြောက်ရွံ့မှု'),
    ('Remove likelihood of expert knowledge', '78823', 'detail', 'ပိုသိနိုင်ဖွယ်ရှိသည်', 'ပိုသိသည်'),
    ('Remove recovered-supplies use stage', '97663', 'objective', 'အဲဒီပစ္စည်းတွေကို သုံးပြီး', 'အဲဒီပစ္စည်းတွေကို ပစ်ပြီး')
]
for case in cases:
    reject(*case)
# A true count swap, with the original digit multiset retained, is also rejected.
candidate = copy.deepcopy(d)
candidate['97617']['objective'] = candidate['97617']['objective'].replace('8 ခု', 'တစ်ခု', 1).replace('တစ်လုံး', '8 လုံး', 1)
assert sorted(re.findall(r'\d+', candidate['97617']['objective'])) == sorted(re.findall(r'\d+', d['97617']['objective']))
try:
    check_meaning(candidate)
except AssertionError:
    negative.append({'case': 'Actual artifact/helmet count swap preserving all digits', 'id': 97617, 'field': 'objective', 'result': 'rejected', 'originalSHA256': th(d['97617']['objective']), 'mutatedSHA256': th(candidate['97617']['objective'])})
else:
    raise AssertionError('True count swap accepted')
for q, fs in e.items():
    for f, en in fs['english'].items():
        if en is None:
            candidate = copy.deepcopy(d)
            candidate[q][f] = 'Invented source state'
            try:
                check_meaning(candidate)
            except AssertionError:
                negative.append({'case': 'Invent unavailable source state', 'id': int(q), 'field': f, 'result': 'rejected'})
            else:
                raise AssertionError('Unavailable state accepted')
after = {n: sha(P / n) for n in freeze['sha256']}
assert after == before
assert all(line.rstrip() == line for line in Path(__file__).read_text(encoding='utf8').splitlines())
receipt = {'result': 'PASS', 'checkedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'partition': 'badlands_routes', 'frozenBeforeSHA256': before, 'frozenAfterSHA256': after, 'frozenManifestSHA256': sha(P / 'frozen-artifact-hashes.json'), 'rootValidatorSHA256': sha(root_path), 'rootValidatorTerminalWriteRedirectOnly': True, 'rootValidatorReceipt': 'badlands_routes-review-raw.json', 'authorControlReceipt': 'badlands_routes-review-authorchecks.json', 'independentMetadataRows': metadata_rows, 'independentFieldChecks': field_rows, 'rawDeepLBatchEvidence': raw_evidence, 'rawDeepLAvailableFieldsAccountedOnce': len(seen), 'independentNegativeControls': negative, 'independentNegativeCount': len(negative), 'pending': ['native Myanmar proofreading', 'new pronunciation approval', 'current live verification', 'controller hardware verification'], 'claim': 'All checks are actual local executions against frozen primary evidence. In-memory negative controls are simulations, not live verification.'}
write('badlands_routes-review-integrity.json', receipt)
print(json.dumps({'result': 'PASS', 'frozenFiles': len(after), 'questIDs': len(e), 'slots': len(field_rows), 'rawInputs': len(seen), 'independentNegativeControlsRejected': len(negative)}))
