import copy, datetime, hashlib, json, pathlib, re, sys
ROOT = pathlib.Path.cwd()
W = ROOT / 'work/morning-2026-12-09'
P = W / 'drowned_routes'
OUT = W / 'independent-review'
OUT.mkdir(exist_ok=True)
R = ROOT / 'work/Myanmar-Forever-v1.2.38'
def read(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tsha(t): return None if t is None else hashlib.sha256(t.encode('utf-8')).hexdigest()
def write(n, d): (OUT / n).write_text(json.dumps(d, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
now = lambda: datetime.datetime.now(datetime.timezone.utc).isoformat()
manifest = read(W / 'frozen-author-manifests.json')['partitions']['drowned_routes']
assert manifest['manifestSHA256'] == sha(P / 'frozen-artifact-hashes.json') == '8443b14c445db48020edc558c7cbf4c650c825a5acafef61e9459ba29f96ae1e'
def frozen():
    actual = {n: sha(P / n) for n in manifest['sha256']}
    assert actual == manifest['sha256']
    return {'result': 'PASS', 'checkedAtUTC': now(), 'fileCount': len(actual), 'manifestSHA256': manifest['manifestSHA256'], 'sha256': actual}
write('drowned_routes-review-frozen-before.json', frozen())
# These original files are loaded in full. The reviewer separately read all five English/Myanmar slots and raw outputs in two groups.
all_json = {p.name: read(p) for p in P.glob('*.json')}
en = all_json['english-sources.json']; edited = all_json['edited.json']
reviews = {str(x['id']): x for x in all_json['review-audit.json']}
prov = all_json['comparison-provenance.json']; holds = all_json['held-fields.json']
selection = read(W / 'selection.json'); ownroot = read(W / 'current-primary-own-id-metadata.json')['records']
metadata = read(W / 'metadata.json'); installed = read(W / 'installed-records.json')
maintained = read(W / 'maintained-pronunciations.json'); pn = all_json['pronunciations.json']
rootflags = read(W / 'maintained-identity-screen.json')['partitions']['drowned_routes']
casefold_screen = read(W / 'maintained-casefold-consistency-screen.json')
for term, value in maintained.items(): assert pn[term] == value
sys.path.insert(0, str(R / 'tools'))
from fetch_quest_sources import parse_wowhead, clean
from countercheck_ua import load_ua
ua_path = ROOT / 'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua'
ua, _ = load_ua(ua_path)
upstream = read(W / 'upstream-reference.json'); mdref = read(W / 'metadata-reference.json')
assert sha(ROOT / 'work/upstream/UA_Forever-1.2.1.zip') == upstream['assetSHA256']
assert sha(ua_path) == upstream['catalogSHA256']
assert sha(W / 'metadata.json') == sha(W / 'installed-records.json') == mdref['decodedInstalledRecordsSHA256']
F = ['title', 'detail', 'objective', 'progress', 'complete']
decoder = json.JSONDecoder(); source_checks = []; field_pins = []; heldkeys = {(str(x['id']), x['field']) for x in holds}
for row in selection['groups']['drowned_routes']:
    q = str(row['id']); raw = (P / (q + '-wowhead.html')).read_text(encoding='utf-8')
    primary = parse_wowhead(raw)
    assert primary == en[q]['english'] == all_json['fetched.json'][q]['references']['wowhead']['english']
    own = [decoder.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\[' + q + r'\],\s*', raw)]
    gather = []
    for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*', raw):
        table = decoder.raw_decode(raw[m.end():])[0]
        if q in table: gather.append(table[q])
    assert own and gather and all(x == own[0] for x in own) and all(x == gather[0] for x in gather)
    assert own[0] == ownroot[q]['ownQuest'] and gather[0] == ownroot[q]['ownGatherer']
    assert row['installedRecord'] == installed[q] and row['metadata'] == metadata[q]['S']
    assert own[0]['name'].casefold() == primary['title'].casefold() == gather[0]['name_enus'].casefold()
    assert own[0]['reqlevel'] == row['metadata']['4'] and own[0]['level'] == row['metadata']['5']
    assert gather[0]['reqclass'] == gather[0]['reqrace'] == 0 and own[0]['side'] == gather[0]['_side']
    assert not re.search(r'\bUnused\b|<NYI>|REUSE ME', primary['title'], re.I)
    assert ua[int(q)] == row['uaVariants']
    assert en[q]['sourceHTMLSHA256'] == sha(P / (q + '-wowhead.html'))
    boundary = clean(re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?(?=<h2[^>]*>Description</h2>)', raw, re.S)[0])
    for f in F:
        eng = primary[f]; my = edited[q][f]; audit = reviews[q]['fields'][f]; pr = prov['fields'][q][f]
        assert audit['englishSHA256'] == pr['englishSHA256'] == tsha(eng)
        for k in ['myanmarSHA256', 'editedSHA256', 'finalEditedSHA256']: assert audit[k] == tsha(my)
        assert pr['editedSHA256'] == tsha(my)
        b = all_json['source-boundaries.json'][q]['fields'][f]
        assert b['englishSHA256'] == tsha(eng) and b['finalEditedSHA256'] == tsha(my)
        assert b['sourceParagraphs'] == (len(eng.split('\n\n')) if eng else 0)
        assert b['finalParagraphs'] == (len(my.split('\n\n')) if my else 0)
        if my:
            assert eng and len(my.split('\n\n')) == len(eng.split('\n\n'))
            assert sorted(re.findall(r'<(?:name|class|race)>', eng)) == sorted(re.findall(r'<(?:name|class|race)>', my))
            assert eng.count('<') == my.count('<') and eng.count('>') == my.count('>')
        else: assert eng is None or (q, f) in heldkeys
        field_pins.append({'id': int(q), 'field': f, 'englishSHA256': tsha(eng), 'reviewedMyanmarSHA256': tsha(my), 'disposition': 'held' if (q, f) in heldkeys else 'enabled' if my else 'source absent'})
    source_checks.append({'id': int(q), 'ownQuest': own[0], 'ownType5Gatherer': gather[0], 'installedS': row['metadata'], 'objectiveProvidedBoundary': boundary, 'primaryHTMLSHA256': sha(P / (q + '-wowhead.html')), 'UAEnglishAliases': [x['en'] for x in ua[int(q)]], 'UAVariantCount': len(ua[int(q)])})
assert len(field_pins) == 65 and sum(x['disposition'] == 'enabled' for x in field_pins) == 56
assert sum(x['disposition'] == 'source absent' for x in field_pins) == 6 and len(heldkeys) == 3
for h in holds:
    assert h['sourceEnglish'] == en[str(h['id'])]['english'][h['field']]
    assert h['englishSHA256'] == tsha(h['sourceEnglish']) and h['rawDeepLSHA256'] == tsha(h['rawDeepLProposal'])
    for key in ['Request', 'Response', 'Index']: assert sha(P / h['rawDeepL' + key + 'File']) == h['rawDeepL' + key + 'SHA256']
# Execute the actual shared scoped validator, changing exactly and only its terminal receipt destination.
validator = W / 'verify_workers.py'; code = validator.read_text(encoding='utf-8')
old = "(W/filename if len(groups)==3 else W/groups[0]/filename).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
new = "(W/'independent-review/drowned_routes-review-raw.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
assert code.count(old) == 1
original_argv = sys.argv[:]; sys.argv = [str(validator), 'drowned_routes']
exec(compile(code.replace(old, new), str(validator), 'exec'), {'__file__': str(validator), '__name__': '__main__'})
sys.argv = original_argv
# Execute the author's actual 46 semantic controls, changing only its terminal receipt destination.
semantic = P / 'check_owned.py'; code = semantic.read_text(encoding='utf-8')
old = "(D/'contract-check-receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')"
new = "(D.parent/'independent-review/drowned_routes-review-author-semantic.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')"
assert code.count(old) == 1
exec(compile(code.replace(old, new), str(semantic), 'exec'), {'__file__': str(semantic), '__name__': '__main__'})
# Additional independent source-derived meaning controls; each bad input actually changes a full field.
independent = []
def rejected(name, q, f, required, before, after):
    text = edited[q][f]; assert before in text and before != after
    altered = text.replace(before, after, 1)
    assert altered != text and all(x in text for x in required) and not all(x in altered for x in required)
    independent.append({'case': name, 'id': int(q), 'field': f, 'requiredSourceBoundMyanmar': required, 'badBefore': before, 'badAfter': after, 'result': 'rejected'})
rejected('Cobra hood absence must not become presence', '95775', 'complete', ['ပါးပျဉ်းလည်း မရှိဘူး', 'ရေယက်တွေလည်း မရှိဘူး'], 'ပါးပျဉ်းလည်း မရှိဘူး', 'ပါးပျဉ်းလည်း ရှိတယ်')
rejected('Rumored truesilver use must remain reported', '96774', 'detail', ['သတင်းထွက်တယ်'], 'သတင်းထွက်တယ်', 'ငါသေချာသိတယ်')
rejected('Secret transaction must remain between speaker and player', '96774', 'complete', ['ငါတို့ကြားမှာပဲ'], 'ငါတို့ကြားမှာပဲ', 'လူတိုင်းသိအောင်')
rejected('Dibbs discovery remains conditional on research', '95787', 'detail', ['သုတေသနသာ မှန်ရင်'], 'သုတေသနသာ မှန်ရင်', 'သုတေသနမမှန်ရင်')
rejected('Karnik does not specialize in trolls', '95799', 'complete', ['အထူးပြုတာ မဟုတ်ပေမယ့်'], 'အထူးပြုတာ မဟုတ်ပေမယ့်', 'အထူးပြုတာဖြစ်လို့')
rejected('Dibbs is not a mage', '95788', 'complete', ['တစ်ယောက် မဟုတ်ဘူး'], 'တစ်ယောက် မဟုတ်ဘူး', 'တစ်ယောက်ဖြစ်တယ်')
rejected('New loa discovery remains possible', '95787', 'complete', ['ဖြစ်နိုင်တယ်'], 'ဖြစ်နိုင်တယ်', 'သေချာပေါက်ဖြစ်တယ်')
rejected('Whole population rather than part', '97130', 'progress', ['သူတို့လူထုတစ်ရပ်လုံးကို'], 'သူတို့လူထုတစ်ရပ်လုံးကို', 'သူတို့လူထုတချို့ကို')
rejected('Tablet completion quantity cannot decrease', '95787', 'complete', ['လေးချပ်'], 'လေးချပ်', 'သုံးချပ်')
rejected('Scroll collector remains possible', '95385', 'detail', ['ရှိကောင်းရှိနိုင်တယ်'], 'ရှိကောင်းရှိနိုင်တယ်', 'သေချာပေါက်ရှိတယ်')
rejected('Oral tradition must not become written tradition', '96078', 'detail', ['ပါးစပ်ရာဇဝင် ပြောပြရင်း'], 'ပါးစပ်ရာဇဝင် ပြောပြရင်း', 'စာရေးမှတ်တမ်းတင်ရင်း')
rejected('Captain target cannot replace coroner quantity binding', '95791', 'objective', ['Saltseer Coroners (ဆော့လ်တ်စီးယာ ကော်ရိုနာဇ်) 3'], 'Saltseer Coroners (ဆော့လ်တ်စီးယာ ကော်ရိုနာဇ်) 3', 'Captain Dreadrise (ခက်ပ်တန် ဒရက်ဒ်ရိုက်ဇ်) 3')
write('drowned_routes-review-independent-controls.json', {'result': 'PASS', 'cases': independent, 'negativeCaseCount': len(independent), 'claim': 'Supplementary explicit source meaning controls; full 65-slot bilingual reread performed separately.'})
old = edited['97130']['detail']; new = old.replace('witch doctors (ဝစ်ချ် ဒေါက်တာဇ်)', 'witch doctors (ဝစ်ချ် ဒေါ့ခ်တာဇ်)')
assert old != new and maintained['Witch Doctors'] == 'ဝစ်ချ် ဒေါ့ခ်တာဇ်'
issue = {'field': 'detail', 'englishSHA256': tsha(en['97130']['english']['detail']), 'reviewedMyanmarSHA256': tsha(old), 'old': old, 'new': new, 'proposedFullField': new, 'reason': 'The source explicitly says certain witch doctors. The established maintained plural Witch Doctors pronunciation is ဝစ်ချ် ဒေါ့ခ်တာဇ်. A lowercase new key currently supplies ဝစ်ချ် ဒေါက်တာဇ်, changing the maintained Doctor core by case-only duplication. Restore the existing full maintained plural pronunciation while conserving all sound text.', 'pronunciationOverrides': {'witch doctors': 'ဝစ်ချ် ဒေါ့ခ်တာဇ်'}, 'sourceEvidence': {'sourceFile': '97130-wowhead.html', 'sourceHTMLSHA256': sha(P / '97130-wowhead.html'), 'sourcePhrase': 'certain witch doctors amongst the ancient Gurubashi', 'maintainedFile': 'maintained-pronunciations.json', 'maintainedSHA256': sha(W / 'maintained-pronunciations.json'), 'maintainedTerm': 'Witch Doctors', 'maintainedPronunciation': maintained['Witch Doctors']}}
# Every broad-screen term receives an independently written source-aware disposition.
reasons = {
(95776, 'detail', 'Hands'): ('ordinary acquisition idiom', "get their hands on anything", 'The source means acquiring something dangerous; no named equipment slot or target.'),
(95776, 'detail', 'Well'): ('ordinary adverb', 'You have done well', 'This evaluates the completed coastal fighting.'),
(95776, 'complete', 'Well'): ('ordinary adverb', 'You have done well', 'This is praise for the player, unrelated to a named well.'),
(95775, 'complete', 'Hands'): ('ordinary anatomy', "Kin\'weelay\'s hands shake", 'The stage describes trembling hands, while the NPC identity is retained.'),
(95775, 'complete', 'Hand'): ('ordinary giving verb', 'as you hand him the rubbings', 'The player gives rubbings to Kin\'weelay; this is not a named Hand identity.'),
(95775, 'complete', 'Ancient'): ('ordinary age adjective', 'ancient Zandali', 'Zandali is retained with pronunciation; ancient describes language age.'),
(96078, 'detail', 'Well'): ('ordinary additive phrase', 'for you as well', 'As well adds an extra copy for the player, not a place or object.'),
(96078, 'detail', 'Keep'): ('ordinary preservation verb', 'keep much of our traditions alive', 'The source describes oral preservation of traditions.'),
(96774, 'detail', 'Hands'): ('ordinary acquisition idiom', 'get his hands on one of those idols', 'Mazu\'kon wants to acquire an idol, not an object named Hands.'),
(96774, 'detail', 'Ancient'): ('ordinary historical adjective', 'ancient Gurubashi', 'Gurubashi is retained; ancient describes the historical people.'),
(96774, 'complete', 'Keep'): ('ordinary secrecy verb', 'keep this little transaction between us', 'The source requests secrecy about this transaction.'),
(95789, 'detail', 'Keep'): ('ordinary listening idiom', "keep'n my ear to the ground", 'The speaker gathers magical-object news; no keep building is meant.'),
(95787, 'detail', 'Hands'): ('ordinary anatomy', "Loremaster Dibbs' hands shake", 'The source stage describes Dibbs trembling; full NPC identity is retained.'),
(95787, 'complete', 'Ancient'): ('ordinary age adjective', 'My ancient Zandali is a bit rusty', 'Ancient modifies Zandali knowledge; no creature named Ancient is present.'),
(95788, 'objective', 'trolls'): ('retained race with Myanmar plural', 'from trolls in the Drowned City', 'troll (ထရိုးလ်) plus တွေ preserves the race and plural without repeating a separate English plural.'),
(95788, 'objective', 'Trolls'): ('case-insensitive duplicate race match', 'from trolls in the Drowned City', 'Same source race as lowercase trolls; retained troll plus Myanmar plural is explicit.'),
(95788, 'complete', 'Great Sea'): ('ordinary size plus creature noun', 'a great sea serpent of some kind', 'Great modifies sea serpent; the named geographic Great Sea is not asserted.'),
(95799, 'complete', 'trolls'): ('retained race with Myanmar plural', "my area of study isn't focused on trolls", 'troll (ထရိုးလ်) plus တွေ retains the race within the negative specialization statement.'),
(95799, 'complete', 'Trolls'): ('case-insensitive duplicate race match', "my area of study isn't focused on trolls", 'The capitalized flag points to the same retained race, not another identity.'),
(97130, 'title', 'Ancient'): ('ordinary title adjective', 'Ancient Gurubashi Secrets', 'This title describes old secrets, while Gurubashi remains recognizable; it is not the exact idol-item title.'),
(97130, 'detail', 'Ancient'): ('ordinary historical adjective', 'an ancient Gurubashi ruin', 'Ancient describes ruins and former Gurubashi practitioners; Gurubashi is retained.'),
(97130, 'progress', 'Carnage'): ('ordinary slaughter noun', 'merciless bedlam and carnage', 'The source describes ritual chaos and slaughter, not a named NPC.'),
(97130, 'progress', 'Ancient'): ('ordinary historical adjective', 'the ancient troll empires', 'Ancient describes historical empires; the troll race is retained.'),
(95385, 'complete', 'engineer'): ('ordinary occupational boast', 'a new legendary engineer', 'Dudd boasts about his future reputation. It is not a named NPC rank or profession interface label; အင်ဂျင်နီယာ conveys the occupation.')}
dispositions = []
for x in rootflags:
    q = x['id']; f = x['field']; terms = x['missingMaintainedEnglishMatches']; td = []
    for term in terms:
        decision, phrase, reason = reasons[(q, f, term)]
        assert phrase in en[str(q)]['english'][f]
        td.append({'term': term, 'decision': decision, 'reason': reason, 'sourcePhrase': phrase})
    dispositions.append({'id': q, 'field': f, 'missingMaintainedEnglishMatches': terms, 'englishSHA256': tsha(en[str(q)]['english'][f]), 'reviewedMyanmarSHA256': tsha(edited[str(q)][f]), 'termDispositions': td})
assert len(dispositions) == 16 and sum(len(x['termDispositions']) for x in dispositions) == 24
quests = [{'id': int(q), 'fieldsReviewed': F, 'issues': [issue] if q == '97130' else []} for q in edited]
evidence_issues = [{'file': 'new-pronunciations.json', 'authorFileSHA256': sha(P / 'new-pronunciations.json'), 'jsonPath': ['witch doctors'], 'oldValue': 'ဝစ်ချ် ဒေါက်တာဇ်', 'newValue': 'ဝစ်ချ် ဒေါ့ခ်တာဇ်', 'sourceEvidence': {'file': 'maintained-pronunciations.json', 'sha256': sha(W / 'maintained-pronunciations.json'), 'jsonPath': ['Witch Doctors'], 'value': 'ဝစ်ချ် ဒေါ့ခ်တာဇ်', 'englishPhrase': 'certain witch doctors amongst the ancient Gurubashi'}, 'reason': 'Case-only new alias must use the existing whole maintained plural pronunciation; preserve the frozen original and correct a guarded derived copy.'}]
write('drowned_routes-review-source.json', {'result': 'PASS', 'checkedAtUTC': now(), 'sourceChecks': source_checks, 'fieldPins': field_pins, 'sourceControls': 'Own-ID/type5/typed installed/all UA variants/primary reparse/all65field hashes and paragraph/marker boundaries verified', 'noNewSourceFetch': True})
write('drowned_routes-review-frozen-after.json', frozen())
report = {'result': 'CHANGES_REQUIRED', 'partition': 'drowned_routes', 'questIDs': 13, 'fieldSlots': 65, 'sourcedFields': 59, 'enabledFields': 56, 'sourceAbsentFields': 6, 'formalHoldCount': 3, 'checkedAtUTC': now(), 'reviewer': 'fresh independent reviewer m9_review_drowned; did not author this partition', 'quests': quests, 'evidenceIssues': evidence_issues, 'pronunciationOverrides': {'witch doctors': 'ဝစ်ချ် ဒေါ့ခ်တာဇ်'}, 'maintainedIdentityScreenDispositions': dispositions, 'sourcePins': {'UA': upstream, 'QuestieDB': mdref}, 'frozenIntegrity': {'before': 'drowned_routes-review-frozen-before.json', 'after': 'drowned_routes-review-frozen-after.json', 'fileCount': 55, 'manifestSHA256': manifest['manifestSHA256'], 'result': 'PASS'}, 'checks': {'actualScopedValidator': {'result': 'PASS', 'receipt': 'drowned_routes-review-raw.json', 'scriptSHA256': sha(validator), 'modification': 'Only terminal receipt write redirected into reviewer-owned path; all validation logic unchanged'}, 'actualAuthorSemanticControls': {'result': 'PASS', 'negativeCases': 46, 'receipt': 'drowned_routes-review-author-semantic.json', 'scriptSHA256': sha(semantic), 'modification': 'Only terminal receipt write redirected into reviewer-owned path'}, 'independentSupplementaryControls': {'result': 'PASS', 'negativeCases': len(independent), 'receipt': 'drowned_routes-review-independent-controls.json'}, 'rawDeepL': 'All4original request/response/index chains verified and actual59output texts read; 59availablefields mapped once including3held proposals; context ignored by Free explicitly recorded.', 'bilingualReread': 'Actual complete English/Myanmar reread in groups7+6, all5slots per quest including6source-null states and3genuine held proposals; checked voices, negatives, uncertainty, conditions, count targets, destinations, ordered jokes/stages, identities and maintained pronunciations.', 'allNamedJSON': 'All partition JSON loaded in full, unique semantic notes/audits/contracts/boundaries reviewed, exact aliases checked against current values.', 'sourceBoundIdentityEnglishTerms': 'All13contracts supported by canonical English including95798title Unicode semantic needles; no invented ordinary English title.'}, 'sourceCaveats': ['All13secondary60.tools references are explicit HTTP403, with current primary HTML available and rehashed.', '95776Progress currently exists although pinnedUA variant has null; independent current primary supports it.', '95798detail/objective/complete remain full-field holds: actual Provided item heading+installedS11=270339 Bundle of I\'lalai Findings versus named I\'lalai Fetish270343. Independent web item page text confirms distinct names and provides no explicit contents relation. Author403 log is historical actual request availability; root web summary claims no rawHTMLhash.', '95798held completion original DeepL proposal incorrectly says love for magics; it was read but is not semantically approved or enabled.', 'Independent web cached releases/latest yielded stale1.1.4; root confirmed fresh officialGitHubAPI1.2.1commit27557a5e2f7aafe077ce7b72928d4a0ac6e9142f. Local officialZIP/catalog rehashes match recorded pins. Final prepublication API refresh is root-owned.', 'Muln/Kurzen remain exact unlinked short source references; no identifying full NPC mapper for those references was present in these fields. Loa Hethiss retains generic lore term and named deity separately; no required text churn proposed.'], 'pending': {'nativeMyanmarProofreading': 'pending', 'newPronunciationApproval': 'pending native review', 'currentLiveForeverVerification': 'not tested', 'controllerHardwareVerification': 'not tested', 'finalCandidateCorrectionReview': 'await root follow-up; not performed or claimed'}, 'candidateApplied': False}
report['reviewerArtifactSHA256'] = {p.name: sha(p) for p in OUT.glob('drowned_routes-review-*') if p.is_file()}
write('drowned_routes.json', report)
print(json.dumps({'result': report['result'], 'questIDs': 13, 'fieldSlots': 65, 'issues': 1, 'evidenceIssues': len(evidence_issues), 'frozenFiles': 55, 'allFrozenUnchanged': True}, ensure_ascii=False))
