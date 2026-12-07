from pathlib import Path
import json, hashlib, sys, runpy, re, html as H, datetime
I=Path(__file__).resolve().parent; W=I.parent; O=W/'razorfen_smithing'; P=W.parents[1]; R=P/'work/Myanmar-Forever-v1.2.36'
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda t:hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
original=Path.write_text

def write(n,x):
    p=I/('razorfen_smithing-review-'+n)
    original(p,json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
    return p
manifest=rd(O/'frozen-artifact-hashes.json'); manifestHash=sha(O/'frozen-artifact-hashes.json')
assert manifestHash=='69112d06d567bb2b52797150e395bd8931a0db5f958be0ecacc7ee14a4e9f02f'
def frozen():
    assert len(manifest['sha256'])==49
    assert all(sha(O/n)==h for n,h in manifest['sha256'].items())
    assert sha(O/'frozen-artifact-hashes.json')==manifestHash
frozen()
# Execute the original validator; intercept only its terminal report destination.
validator=W/'verify_workers.py'; validatorHash=sha(validator)
expected=(O/'raw-source-proof-audit-razorfen_smithing.json').resolve(); raw=I/'razorfen_smithing-review-raw.json'; writes=[]
def redirect_raw(self,*a,**kw):
    assert self.resolve()==expected,('Unexpected validator write',str(self))
    writes.append(str(self)); return original(raw,*a,**kw)
sys.argv=[str(validator),'razorfen_smithing']; Path.write_text=redirect_raw
try:runpy.run_path(str(validator),run_name='__main__')
finally:Path.write_text=original
assert len(writes)==1 and sha(validator)==validatorHash
assert rd(raw)['result']=='PASS' and rd(raw)['sourcedFields']==63
write('validator-execution.json',{'result':'PASS','validator':str(validator),'sha256':validatorHash,'execution':'Original file run unchanged with razorfen_smithing argv; only terminal Path.write_text destination redirected. All original validation logic executed.','report':raw.name,'reportSHA256':sha(raw),'writeCount':len(writes)})
frozen()
# Execute every original source-bound author contract and negative control, guarding all original writes.
contractFile=O/'finalize_author.py'; contractHash=sha(contractFile)
allowed={'identity-contracts.json','semantic-contracts.json','maintained-identity-screen.json','semantic-validation.json','author-summary.json'}
contractWrites=[]
def redirect_contract(self,*a,**kw):
    assert self.parent.resolve()==O.resolve() and self.name in allowed,('Unexpected contract write',str(self))
    p=I/('razorfen_smithing-review-contract-'+self.name)
    contractWrites.append(self.name); return original(p,*a,**kw)
Path.write_text=redirect_contract
try:runpy.run_path(str(contractFile),run_name='__main__')
finally:Path.write_text=original
assert set(contractWrites)==allowed and len(contractWrites)==5 and sha(contractFile)==contractHash
sv=rd(I/'razorfen_smithing-review-contract-semantic-validation.json')
assert sv['result']=='PASS' and len(sv['negativeControls'])==118 and all(x['result']=='rejected' for x in sv['negativeControls'])
for n in allowed:assert rd(I/('razorfen_smithing-review-contract-'+n))==rd(O/n),('Reexecuted contract differs',n)
write('contracts-execution.json',{'result':'PASS','script':str(contractFile),'sha256':contractHash,'execution':'Original finalize_author.py run unchanged; all five original output writes redirected to reviewer receipts; no author writes. Generated contracts and outcomes equal frozen author evidence.','negativeControls':118,'allMeaningfulMutationsRequired':True,'controls':'13 wrong targets; wrong numeric target counts; omitted source conditions; stage swaps; direction mutations; unequal item-count swaps; invented absent Progress; every mutation must change text and be rejected.','outputHashes':{n:sha(I/('razorfen_smithing-review-contract-'+n)) for n in sorted(allowed)}})
frozen()
# Independent source extraction, provenance accounting and all current hash aliases.
sys.path.insert(0,str(R/'tools'))
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'))
from linguistic_lint import occurrences
sources=rd(O/'english-sources.json'); edited=rd(O/'edited.json'); own=rd(O/'own-id-metadata.json'); metadata=rd(W/'metadata.json'); root=rd(W/'current-primary-own-id-metadata.json')['records']; selection=rd(W/'selection.json')['groups']['razorfen_smithing']; prov=rd(O/'comparison-provenance.json'); audit={str(a['id']):a for a in rd(O/'review-audit.json')}; bounds=rd(O/'source-boundaries.json'); seed=rd(W/'maintained-pronunciations.json'); pron=rd(O/'pronunciations.json'); dec=json.JSONDecoder()
assert len(seed)==6271
assert set(sources)==set(edited)==set(own)==set(audit)=={str(x['id']) for x in selection}
fields=['title','detail','objective','progress','complete']; sourceRows=[]; seen=set(); batchRows=[]
for i in range(1,5):
    req=rd(O/f'deepl-{i}-request.json'); response=rd(O/f'deepl-{i}-response.json'); ix=rd(O/f'deepl-{i}-index.json'); st=response['structuredContent']
    assert not response.get('isError') and req['targetLangs']==['MY']
    payloads=[]
    for block in response['content']:
        if block.get('type')=='text':
            try:payloads.append(json.loads(block['text']))
            except json.JSONDecodeError:pass
    assert len(payloads)==1 and payloads[0]==st
    assert st['ignoredParameters']==['context']
    assert len(req['text'])==len(ix)==len(st['translations'][0]['translations'])
    assert all(x['detectedSourceLanguage']=='EN' for x in st['translations'][0]['translations'])
    assert len(req['text'])<=50 and sum(map(len,req['text']))<5000
    batchRows.append({'call':i,'texts':len(ix),'characters':sum(map(len,req['text'])),'rawContentEqualsStructuredContent':True,'contextIgnoredByFreePlan':True,'requestSHA256':sha(O/f'deepl-{i}-request.json'),'responseSHA256':sha(O/f'deepl-{i}-response.json'),'indexSHA256':sha(O/f'deepl-{i}-index.json')})
for q, entry in sources.items():
    rawHTML=(O/(q+'-wowhead.html')).read_text(encoding='utf-8'); parsed=parse_wowhead(rawHTML)
    assert {f:parsed[f] for f in fields}==entry['english']
    assert sha(O/(q+'-wowhead.html'))==entry['sourceSHA256']==entry['sourceHTMLSHA256']==root[q]['sourceHTMLSHA256']
    actualOwn=[dec.raw_decode(rawHTML[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',rawHTML)]
    gatherers=[]; items={}
    for m in re.finditer(r'WH\.Gatherer\.addData\(\s*(\d+)\s*,\s*(\d+)\s*,\s*',rawHTML):
        tab=dec.raw_decode(rawHTML[m.end():])[0]
        if m[1]=='5' and q in tab:gatherers.append({'type':5,'environment':int(m[2]),'record':tab[q]})
        if m[1]=='3':items.update(tab)
    assert actualOwn==own[q]['ownQuestOccurrences'] and gatherers==own[q]['type5GathererOccurrences']
    assert actualOwn and gatherers and all(x['id']==int(q) and x==root[q]['ownQuest'] for x in actualOwn)
    assert all(x['record']==root[q]['ownGatherer'] for x in gatherers)
    assert metadata[q]==own[q]['installedRecord']==next(x['installedRecord'] for x in selection if str(x['id'])==q)
    assert metadata[q]['S']==root[q]['installedSummary']
    assert all(x['name'].casefold()==parsed['title'].casefold() and x['reqlevel']==metadata[q]['S']['4'] and x['level']==metadata[q]['S']['5'] for x in actualOwn)
    assert own[q]['UAvariants']==next(x['uaVariants'] for x in selection if str(x['id'])==q)
    assert own[q]['UAEnglishAliases']==sorted({v['en'] for v in own[q]['UAvariants']})==entry['EnglishTitleAliases']==root[q]['UAEnglishTitles']
    start=rawHTML.index('<h1'); end=rawHTML.find('Related',start); body=rawHTML[start:end]
    tableTexts=[re.sub(r'\s+',' ',H.unescape(re.sub(r'<[^>]*>',' ',t))).strip() for t in re.findall(r'<table\b[^>]*>.*?</table>',body,re.S)]
    assert tableTexts==own[q]['actualTableText'] and items==own[q]['structuredItemTables']
    provided=metadata[q]['S'].get('11')
    if provided:
        assert items[str(provided)]['name_enus']==own[q]['providedItemLabel'] and 'Provided' in body
    else:assert own[q]['providedItemS11'] is None
    if parsed['progress'] is None:assert '>Progress<' not in body and 'id="lknlksndgg-progress"' not in body
    hashes={}
    for f in fields:
        en=entry['english'][f]; my=edited[q][f]; eh=th(en); mh=th(my); a=audit[q]['fields'][f]; p=prov['fields'][q][f]
        assert a['englishSHA256']==p['englishSHA256']==bounds[q]['fields'][f]['englishSHA256']==eh
        assert a['myanmarSHA256']==a['editedSHA256']==a['finalEditedSHA256']==p['editedSHA256']==mh
        assert rd(O/'semantic-contracts.json')['englishSHA256'][q+'.'+f]==eh
        if en is None:assert my is None and p['rawDeepLSHA256'] is None
        else:
            assert len(en.split('\n\n'))==len(my.split('\n\n'))
            assert sorted(re.findall(r'<(?:name|class|race)>',en))==sorted(re.findall(r'<(?:name|class|race)>',my))
            assert len(re.findall(r'<[^>]+>',en))-len(re.findall(r'<(?:name|class|race)>',en))==len(re.findall(r'<[^>]+>',my))-len(re.findall(r'<(?:name|class|race)>',my))
            req=rd(O/p['rawDeepLRequestFile']); rsp=rd(O/p['rawDeepLResponseFile'])['structuredContent']; ix=rd(O/p['rawDeepLIndexFile']); j=p['requestIndex']
            assert p['responseIndex']==j and p['responseTargetIndex']==0
            assert req['text'][j]==ix[j]['text']==en and str(ix[j]['id'])==q and ix[j]['field']==f and th(ix[j]['text'])==eh and ix[j]['index']==j
            assert th(rsp['translations'][0]['translations'][j]['text'])==p['rawDeepLSHA256']
            pair=(p['rawDeepLRequestFile'],j);assert pair not in seen;seen.add(pair)
            for o in occurrences(my):
                if o['annotation']:
                    assert pron[o['term']]==o['annotation']
                    if o['term'] in seed:assert seed[o['term']]==o['annotation']
        hashes[f]={'englishSHA256':eh,'reviewedMyanmarSHA256':mh,'state':'available' if en is not None else 'unavailable'}
    sourceRows.append({'id':int(q),'sourceHTMLSHA256':entry['sourceHTMLSHA256'],'sourceURL':entry['sourceURL'],'ownQuestOccurrences':len(actualOwn),'type5GathererOccurrences':len(gatherers),'level':actualOwn[0]['level'],'reqlevel':actualOwn[0]['reqlevel'],'side':actualOwn[0]['side'],'reqrace':gatherers[0]['record']['reqrace'],'reqclass':gatherers[0]['record']['reqclass'],'UAEnglishAliases':own[q]['UAEnglishAliases'],'UAvariantCount':len(own[q]['UAvariants']),'availableUAStates':[{f:v.get(f) is not None for f in fields} for v in own[q]['UAvariants']],'actualTableText':tableTexts,'providedItemS11':provided,'fieldHashes':hashes})
assert len(seen)==63==sum(x['texts'] for x in batchRows)
assert sum(x['ownQuestOccurrences'] for x in sourceRows)==13
assert sum(x['type5GathererOccurrences'] for x in sourceRows)==18
assert edited['3525']['progress'] is None and edited['2755']['progress'] is None
assert len(rd(O/'held-fields.json'))==0
assert pron['Auld Stonespire'].endswith(seed['Gann Stonespire'].split(' ',1)[1])
frozen()
write('source-provenance-checks.json',{'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'quests':sourceRows,'rawDeepLCalls':batchRows,'all63ActualRequestInputsAndOutputsExactlyOnce':True,'canonicalHashesAndAllFinalAliases':True,'paragraphMarkersAndStageDirections':True,'sourceEligibility':'Current exact own-ID and every matching type5 occurrence independently extracted; database eligibility is not live acceptance proof.','secondaryStatus':'All thirteen secondary references explicitly HTTP403; no secondary HTML or substituted dialogue claimed. Current primary reparsed in actual validator and this receipt.','manifestSHA256':manifestHash,'frozenFilesBeforeAndAfter':49,'frozenIntegrity':'PASS'})
print(json.dumps({'result':'PASS','quests':13,'slots':65,'available':63,'rawCalls':4,'rawTexts':63,'ownOccurrences':13,'gathererOccurrences':18,'negativeControls':118,'frozenFiles':49}))
