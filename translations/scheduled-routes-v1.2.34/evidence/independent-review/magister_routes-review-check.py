from pathlib import Path
import json, re, html, hashlib, sys, datetime, urllib.request
ROOT=Path.cwd(); W=ROOT/'work/morning-2026-12-07'; P=W/'magister_routes'; R=ROOT/'work/Myanmar-Forever-v1.2.34'; O=W/'independent-review'
read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda s:hashlib.sha256(s.encode('utf-8')).hexdigest() if s is not None else None
write=lambda p,x:p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
manifest=read(P/'frozen-artifact-hashes.json'); frozen=manifest['sha256']
def verify_frozen():
    errors=[name for name,value in frozen.items() if sha(P/name)!=value]
    assert not errors, errors
    return {'result':'PASS','files':len(frozen),'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'filesSHA256':dict(frozen)}
before=verify_frozen()
source=W/'verify_workers.py'; code=source.read_text(encoding='utf-8')
old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text("
new="(W/'independent-review/magister_routes-review-raw.json').write_text("
assert code.count(old)==1
sys.argv=[str(source),'magister_routes']
exec(compile(code.replace(old,new),str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
contract=P/'verify_contracts.py';cc=contract.read_text(encoding='utf-8')
old="(D/'contract-negative-cases.json').write_text("
new="(D.parent/'independent-review/magister_routes-review-contracts.json').write_text("
assert cc.count(old)==1
exec(compile(cc.replace(old,new),str(contract),'exec'),{'__name__':'__main__','__file__':str(contract)})
sys.path.insert(0,str(R/'tools')); from fetch_quest_sources import parse_wowhead,clean
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource')); from linguistic_lint import lint
FIELDS=['title','detail','objective','progress','complete']; en=read(P/'english-sources.json');my=read(P/'edited.json');prov=read(P/'comparison-provenance.json'); audit={str(x['id']):x for x in read(P/'review-audit.json')};holds=read(P/'held-fields.json');bd=read(P/'source-boundaries.json');cur=read(W/'current-primary-own-id-metadata.json')['records'];sel=read(W/'selection.json');meta=read(W/'metadata.json');mf=read(W/'maintained-pronunciations.json');pron=read(P/'pronunciations.json');notes=read(P/'semantic-notes.json');fresh=read(O/'magister_routes-review-sources/fetched.json');dec=json.JSONDecoder()
assert lint(my,pron,read(P/'annotation-exceptions.json'))==[]
assert [[str(q) for q in g] for g in sel['reviewGroups']['magister_routes']]==[list(en)[:10],list(en)[10:]]
rawrows=[]; source_rows=[]; field_rows=[]; batches=[];seen=set()
for batch in prov['batchFiles']:
    for key in ['request','response','index']:assert sha(P/batch[key+'File'])==batch[key+'SHA256']
    req=read(P/batch['requestFile']);response=read(P/batch['responseFile']);payload=response.get('structuredContent',response);index=read(P/batch['indexFile']);out=payload['translations'][0]['translations']
    assert req['targetLangs']==['MY'] and len(req['text'])==len(index)==len(out) and len(req['text'])<=50 and sum(map(len,req['text']))<5000
    assert 'sourceLang' not in req
    for i,ix in enumerate(index):
        q=str(ix['id']);f=ix['field'];v=prov['fields'][q][f];assert (q,f) not in seen;seen.add((q,f))
        assert req['text'][i]==ix['text']==en[q]['english'][f]
        assert tsha(ix['text'])==ix['englishSHA256']==v['englishSHA256']
        assert v['rawDeepLRequestFile']==batch['requestFile'] and v['rawDeepLResponseFile']==batch['responseFile'] and v['rawDeepLIndexFile']==batch['indexFile']
        assert v['requestIndex']==v['responseIndex']==i and v['responseTargetIndex']==0
        assert tsha(out[i]['text'])==v['rawDeepLSHA256'] and tsha(my[q][f])==v['editedSHA256']
        rawrows.append({'id':int(q),'field':f,'englishSHA256':tsha(req['text'][i]),'editedSHA256':tsha(my[q][f]),'rawDeepLSHA256':tsha(out[i]['text']),'request':batch['requestFile'],'response':batch['responseFile'],'index':batch['indexFile'],'entryIndex':i})
    batches.append(dict(batch,entries=len(index),sourceCharacters=sum(map(len,req['text'])),responseKeys=list(response),payloadKeys=list(payload)))
assert len(seen)==94
assert sum(len(read(f)['text']) for f in P.glob('deepl-*-request.json'))==94
for q,row in en.items():
    path=P/(q+'-wowhead.html');raw=path.read_text(encoding='utf-8');parsed=parse_wowhead(raw)
    assert parsed==row['english']==fresh[q]['references']['wowhead']['english']
    assert sha(path)==row['sourceSHA256']==row['sourceHTMLSHA256']==bd[q]['primarySHA256']==cur[q]['sourceHTMLSHA256']
    own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)]
    assert own and all(x==own[0] for x in own)
    gathers=[]
    for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
        table=dec.raw_decode(raw[m.end():])[0]
        if q in table:gathers.append(table[q])
    assert gathers and all(x==gathers[0] for x in gathers)
    assert own[0]==cur[q]['ownQuest']==bd[q]['ownQuest'] and gathers[0]==cur[q]['ownGatherer']==bd[q]['ownGatherer']
    assert own[0]['id']==int(q) and own[0]['name']==parsed['title']==gathers[0]['name_enus']
    assert gathers[0].get('reqrace')==0 and gathers[0].get('reqclass')==0
    assert own[0].get('side',0)==gathers[0]['_side'] and own[0]['reqlevel']==meta[q]['S']['4'] and own[0]['level']==meta[q]['S']['5']
    assert meta[q]==bd[q]['installedRecord']
    selection=next(x for x in sel['groups']['magister_routes'] if str(x['id'])==q)
    assert selection['installedRecord']==meta[q] and selection['uaVariants']==bd[q]['UAVariants']
    assert sorted({x['en'] for x in selection['uaVariants']})==bd[q]['UAEnglishTitles']==[parsed['title']]
    objective=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>\s*(.*?)(?:<h2[^>]*>Description</h2>)',raw,re.S)[1]
    tables=[clean(x) for x in re.findall(r'<table\b.*?</table>',objective,re.S)]
    links=[{'url':html.unescape(a),'label':clean(b)} for a,b in re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>(.*?)</a>',objective,re.S) if clean(b)]
    assert tables==bd[q]['fields']['objective']['tables'] and links==bd[q]['fields']['objective']['linkedLabels']
    sid=meta[q]['S'].get('11'); tableProvided=[]
    for block in re.findall(r'<table\b.*?</table>',objective,re.S):
        if '(Provided)' in clean(block):
            tableProvided+=re.findall(r'href="[^"\n]*?/item=(\d+)[^"\n]*"',block)
    if '(Provided)' in objective:assert sid is not None and str(sid) in tableProvided,(q,sid,tableProvided)
    source_rows.append({'id':int(q),'sourceSHA256':sha(path),'freshHTMLSHA256':sha(O/'magister_routes-review-sources'/(q+'-wowhead.html')),'ownQuest':own[0],'ownGatherer':gathers[0],'installedSummary':meta[q]['S'],'preQuestGroup':meta[q].get('12'),'preQuestSingle':meta[q].get('13'),'installedNext':meta[q]['S'].get('22'),'providedS11':sid,'objectiveTables':tables,'objectiveLinks':links,'UAFactions':[x['faction'] for x in selection['uaVariants']],'UAStates':[{f:x[f] is not None for f in FIELDS} for x in selection['uaVariants']],'secondarySource':fresh[q]['references']['sixty']})
    for f in FIELDS:
        et=parsed[f];mt=my[q][f];a=audit[q]['fields'][f]
        assert a['englishSHA256']==tsha(et)
        for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==tsha(mt)
        assert notes[q]['englishSHA256'][f]==tsha(et) and notes[q]['finalEditedSHA256'][f]==tsha(mt)
        assert (q,f) in seen if et is not None else ((q,f) not in seen and mt is None)
        if mt is not None:
            assert len(re.findall(r'<(?:name|race|class|priest/priestess)>',et))==len(re.findall(r'<(?:name|race|class|priest/priestess)>',mt))
            assert re.findall(r'<(?:name|race|class|priest/priestess)>',et)==re.findall(r'<(?:name|race|class|priest/priestess)>',mt)
            assert et.count('\n\n')==mt.count('\n\n'),(q,f,'paragraphs')
            stages=lambda t:len(re.findall(r'<(?!name>|race>|class>|priest/priestess>)[^>]*>',t,re.S))
            assert stages(et)==stages(mt),(q,f,'stage directions')
            assert re.findall(r'\d+',et)==re.findall(r'\d+',mt),(q,f,'numeric tokens')
        field_rows.append({'id':int(q),'field':f,'englishSHA256':tsha(et),'reviewedMyanmarSHA256':tsha(mt),'state':'held' if et and mt is None else 'enabled' if mt is not None else 'source unavailable','rawAccounted':et is not None,'paragraphs':None if et is None else et.count('\n\n')+1,'markers':re.findall(r'<(?:name|race|class|priest/priestess)>',et or '')})
h=holds[0];assert len(holds)==1 and h['id']==96018 and h['field']=='objective'
v=prov['fields']['96018']['objective'];rr=read(P/v['rawDeepLResponseFile']);rr=rr.get('structuredContent',rr)
assert h['sourceEnglish']==en['96018']['english']['objective'] and h['englishSHA256']==tsha(h['sourceEnglish']) and h['rawDeepLProposal']==rr['translations'][0]['translations'][v['responseIndex']]['text'] and h['rawDeepLSHA256']==tsha(h['rawDeepLProposal']) and my['96018']['objective'] is None
for item,title in [('255667','Coalesced Mana Crystal'),('271882','Pile of Pylon Parts')]:
    raw=(P/(item+'-item-wowhead.html')).read_text(encoding='utf8');heading=clean(re.search(r'<h1\b[^>]*>(.*?)</h1>',raw,re.S)[1]);assert title==heading
assert 'Ancient (အိန်းရှန့်)' in my['93594']['complete'] and 'Ancient (အိန်းရှန့်)' in my['93404']['detail']
assert 'Ancient Mana Crystals' in en['96018']['english']['objective'] and not re.search(r'<a[^>]*>Ancient Mana Crystals</a>',(P/'96018-wowhead.html').read_text(encoding='utf8'))
assert my['93609']['complete'].count('<name>')==2 and 'သွေးကိုထားခဲ့။ ပန်းတွေ မင်းယူထား။' in my['93606']['complete']
after=verify_frozen()
receipt={'result':'PASS','partition':'magister_routes','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'questIDs':20,'fieldSlots':100,'sourcedFields':94,'enabledFields':93,'unavailableFields':6,'heldFields':holds,'frozenBefore':before,'frozenAfter':after,'sourceRows':source_rows,'fieldHashes':field_rows,'rawProvenanceRows':rawrows,'batchChains':batches,'actualValidatorSourceSHA256':sha(source),'actualValidatorOnlyWriteRedirected':True,'actualContractsSourceSHA256':sha(contract),'actualContractsOnlyWriteRedirected':True,'rawReceiptSHA256':sha(O/'magister_routes-review-raw.json'),'contractsReceiptSHA256':sha(O/'magister_routes-review-contracts.json'),'sourcePins':{x:sha(W/x) for x in ['selection.json','metadata.json','metadata-reference.json','current-primary-own-id-metadata.json','maintained-pronunciations.json','upstream-reference.json']},'claim':'Machine integrity evidence supplements actual independent full English/Myanmar reread, not native proofreading or current live verification.'}
write(O/'magister_routes-review-checks.json',receipt)
print(json.dumps({k:receipt[k] for k in ['result','questIDs','fieldSlots','sourcedFields','enabledFields','unavailableFields','actualValidatorOnlyWriteRedirected','actualContractsOnlyWriteRedirected']}))
