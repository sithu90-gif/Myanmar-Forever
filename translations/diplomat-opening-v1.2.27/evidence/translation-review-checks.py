from pathlib import Path
from collections import Counter
import datetime, hashlib, importlib.util, json, re, sys
P=Path(__file__).resolve().parents[3]
W=P/'work/diplomat-opening-2026-12-04'
B=P/'work/Myanmar-Forever-v1.2.26'
R=P/'work/Myanmar-Forever-v1.2.27'
PACK=R/'translations/diplomat-opening-v1.2.27'
OUT=W/'independent-review/translation-review-machine-receipt.json'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda s:hashlib.sha256(s.encode('utf-8')).hexdigest() if s is not None else None
frozen=read(W/'author-frozen-inputs.json')
def frozen_check():
    result={k:{'expected':v,'actual':sha(PACK/k)} for k,v in frozen['sha256'].items()}
    assert len(result)==17 and all(x['expected']==x['actual'] for x in result.values())
    return result
before=frozen_check()
sys.path.insert(0,str(R/'tools'))
def module(name,path):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
b26=module('translation_review_base_composer',B/'tools/build_release.py')
b27=module('translation_review_current_composer',R/'tools/build_release.py')
oldm=read(B/'releases/1.2.26.json');newm=read(R/'releases/1.2.27.json')
old,oldrows,*_=b26.compose(oldm)
new,newrows,_,_,_,holds=b27.compose(newm)
pack=read(PACK/'pack.json');sources=read(PACK/'english-sources.json');audit=read(PACK/'review-audit.json');labels=read(PACK/'honorific-labels.json')
body=pack['overrides']['1274']['detail'];en=sources['1274']['english']['detail']
EN='761534bfc152e3fa9f2572af8a9bdcbc5583166bb93ec1e57260a648364e7af6'
MY='b74d92038ffac903ff91ae58492aacb54f27ee9c3f11517726b539ec022375b6'
RAW='319a59f7d7176482023040f103d03e75895a829b9dc772b800055eb6db7f810c'
assert ts(en)==EN and ts(body)==MY
assert pack['rows']==[] and pack['drafts']=={} and pack['overrides']=={'1274':{'detail':body}}
assert not pack.get('overridePriorSHA256') and old['1274']['detail'] is None
assert set(old)==set(new) and oldrows==newrows
changes=[{'id':q,'field':f,'priorSHA256':ts(old[q][f]),'finalSHA256':ts(new[q][f])} for q in old for f in old[q] if old[q][f]!=new[q][f]]
assert changes==[{'id':'1274','field':'detail','priorSHA256':None,'finalSHA256':MY}]
assert len(old)==len(new)==2186
assert sum(bool(t) for x in old.values() for t in x.values())==9974
assert sum(bool(t) for x in new.values() for t in x.values())==9975
assert newm['packs']==oldm['packs']+['translations/diplomat-opening-v1.2.27']
assert newm['runtimeFeatures']=={'sirMadamOpeningV1':True}
for rel in oldm['packs']:
    for name in ['pack.json','english-sources.json','review-audit.json']:
        assert sha(B/rel/name)==sha(R/rel/name),(rel,name,'previous artifact changed')
assert body.count('<sir/madam>')==en.count('<sir/madam>')==1
assert len(body.split('\n\n'))==len(en.split('\n\n'))==2
assert Counter(re.findall(r'<(?:name|class|race|priest/priestess|sir/madam)>',body,re.I))==Counter(re.findall(r'<(?:name|class|race|priest/priestess|sir/madam)>',en,re.I))
assert re.findall(r'\d+',body)==re.findall(r'\d+',en)==[]
assert not re.search(r'[\u0400-\u04ff\ufffd\ue000-\uf8ff]',body)
a=audit[0]['fields']['detail'];assert len(audit)==1 and audit[0]['id']==1274 and set(audit[0]['fields'])=={'detail'}
assert a['englishSHA256']==EN
for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256','readFinalEditedSHA256']: assert a[k]==MY
historical=read(PACK/'evidence/historical-held-field.json')
baseholds=b26.compose(oldm)[-1];priorhold=next(h for h in baseholds if h['id']==1274 and h['field']=='detail')
assert historical==priorhold
assert historical['sourceEnglish']==en and historical['authorOriginalEditedProposal']==body
assert ts(historical['rawDeepLProposal'])==RAW
expected_original={'request':'144c5d9eb031b8671c2cf0690ef7362202d7de046bb2b5c274d155822564793d','response':'2899403d0cea64402b7de6d3062475c9f9d07fb6615aa806a7f8ec745c45b277','index':'b4c3d09a4217e93c2c0604b4f2c0f3b4801fd1627ba0c86340f0a019da16c30f'}
original={}
for kind,expected in expected_original.items():
    p=PACK/f'evidence/opening-original-{kind}.json';prior=B/'translations/scheduled-routes-v1.2.23/evidence/alliance_routes'/historical['rawDeepL'+kind.capitalize()+'File']
    assert sha(p)==sha(prior)==expected
    original[kind]=read(p)
rq=original['request'].get('request',original['request']);rr=original['response']['structuredContent'];ix=original['index']['fields']
assert rq['targetLangs']==['MY'] and 'sourceLang' not in rq and len(rq['text'])==len(ix)==27
assert len(rr['translations'])==1 and rr['translations'][0]['targetLang']=='MY'
responses=rr['translations'][0]['translations'];assert len(responses)==27
for n,entry in enumerate(ix):
    assert rq['text'][n]==entry['text'] and ts(entry['text'])==entry['englishSHA256']
    assert responses[n]['detectedSourceLanguage']=='EN'
assert historical['requestIndex']==historical['responseIndex']==15 and historical['responseTargetIndex']==0
assert ix[15]['id']==1274 and ix[15]['field']=='detail' and ix[15]['text']==en
assert responses[15]['text']==historical['rawDeepLProposal'] and ts(responses[15]['text'])==RAW
current=read(W/'current-english/fetched.json')['1274'];assert current==read(PACK/'evidence/current-source-reference.json')
fetch=module('translation_review_source_parser',R/'tools/fetch_quest_sources.py')
rawhtml=(W/'current-english/1274-wowhead.html').read_text(encoding='utf8')
assert sha(W/'current-english/1274-wowhead.html')==sources['1274']['sourceHTMLSHA256']==current['references']['wowhead']['sha256']
assert fetch.parse_wowhead(rawhtml)==sources['1274']['english']==current['references']['wowhead']['english']
assert 'lknlksndgg-progress' not in rawhtml and sources['1274']['english']['progress'] is None
assert '&lt;sir/madam&gt;' in rawhtml and re.search(r'Description</h2>Excuse me,',rawhtml)
assert '<br /><br />If you could quietly head to Stormwind Keep' in rawhtml
assert sha(W/'current-english/1274-sixty.html')==current['references']['sixty']['sha256']
assert current['references']['sixty']['english']['detail'].replace(' sir / madam','<sir/madam>')==en
newrq=read(PACK/'evidence/honorific-deepl-request.json');newrr=read(PACK/'evidence/honorific-deepl-response.json');newix=read(PACK/'evidence/honorific-deepl-index.json')
assert newrq['text']==['Sir','Madam'] and newrq['targetLangs']==['MY'] and 'sourceLang' not in newrq
assert newrq['context']==en.split('\n\n')[0]
assert newrr['isError'] is False and newrr['structuredContent']['ignoredParameters']==['context']
newtargets=newrr['structuredContent']['translations'];assert len(newtargets)==1 and newtargets[0]['targetLang']=='MY'
rawlabels=newtargets[0]['translations'];assert len(rawlabels)==len(newix)==2
content=json.loads(next(c['text'] for c in newrr['content'] if c['type']=='text' and c['text'].startswith('{')))
assert content==newrr['structuredContent']
assert set(labels)=={'sir','madam'}
label_results={}
for n,(key,word,pron) in enumerate([('sir','Sir','ဆာ'),('madam','Madam','မက်ဒမ်')]):
    v=labels[key];entry=newix[n];raw=rawlabels[n]
    assert v['en']==word and v['pronunciation']==pron and raw['detectedSourceLanguage']=='EN'
    assert v['englishSHA256']==entry['englishSHA256']==ts(word) and entry['text']==word and entry['key']==key
    assert v['requestIndex']==v['responseIndex']==entry['requestIndex']==entry['responseIndex']==n
    assert v['responseTargetIndex']==entry['responseTargetIndex']==0
    assert v['rawDeepLSHA256']==ts(raw['text'])
    full=word+' ('+pron+')';assert ts(full)==v['finalLabelSHA256'] and pack['pronunciations'][word]==pron
    for kind in ['request','response','index']:assert sha(PACK/v[kind+'File'])==v[kind+'SHA256']
    assert v['reviewStatus']['native']=='pending'
    label_results[key]={'english':word,'rawDeepL':raw['text'],'proposedFinal':full,'englishSHA256':ts(word),'rawDeepLSHA256':ts(raw['text']),'finalLabelSHA256':ts(full),'resolvedBodySHA256':ts(body.replace('<sir/madam>',full)),'detectedSourceLanguage':'EN'}
assert rawlabels[0]['text']=='မင်းကြီး' and 'မင်းကြီး' not in body and all('မင်းကြီး' not in v['proposedFinal'] for v in label_results.values())
comparison=read(PACK/'evidence/comparison-provenance.json');assert comparison['honorifics']==labels
assert comparison['opening']['englishSHA256']==EN and comparison['opening']['rawDeepLSHA256']==RAW and comparison['opening']['finalMyanmarSHA256']==MY
assert read(PACK/'evidence/glossary-check.json')['structuredContent']['error']['reason']=='pro_required'
pron=read(W/'maintained-pronunciations.json')
for term in ['Bishop DeLavey','Stormwind Keep']:assert pack['pronunciations'][term]==pron[term] and (term+' ('+pron[term]+')') in body
assert pack['annotationExceptions'].keys()=={'1274'} and pack['annotationExceptions']['1274'].keys()=={'detail'}
assert pack['annotationExceptions']['1274']['detail'].keys()=={'sir','madam'}
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'))
from linguistic_lint import lint
lintactual=lint(pack['overrides'],pack['pronunciations'],pack['annotationExceptions']);assert lintactual==[]
lintwithout=lint(pack['overrides'],pack['pronunciations'],{});assert {x['term'] for x in lintwithout}=={'sir','madam'}
resolvedlint={}
for k,v in label_results.items():
    resolvedlint[k]=lint({'1274':{'detail':body.replace('<sir/madam>',v['proposedFinal'])}},pack['pronunciations'],{})
    assert resolvedlint[k]==[]
context_ids=['1274','1241','1242','1243','1244'];context_sources={}
for relative in oldm['packs']:
    context_sources.update({q:s for q,s in read(B/relative/'english-sources.json').items() if q in context_ids})
context_sources['1274']=sources['1274'];author=read(PACK/'evidence/author-review.json');context={}
for q in context_ids:
    assert next(r for r in newrows if str(r['id'])==q)['en']==context_sources[q]['english']['title']=='The Missing Diplomat'
    context[q]={}
    for f in ['title','detail','objective','progress','complete']:
        eh=ts(context_sources[q]['english'][f]);mh=ts(new[q][f]);av=author['fields'][q][f]
        assert av['englishSHA256']==eh and av['myanmarSHA256']==mh
        context[q][f]={'englishSHA256':eh,'myanmarSHA256':mh,'conservedFromPrior':new[q][f]==old[q][f],'disposition':'reviewed null-to-text fill' if (q,f)==('1274','detail') else 'prior text conserved'}
chain=['1274','1241','1242','1243','1244','1245','1246','1447','1247','1248','1249','1250','1264','1265','1266','1324','1267']
chainbodies=lambda d:sum(bool(d[q][f]) for q in chain for f in ['detail','progress','complete'])
assert chainbodies(old)==41 and chainbodies(new)==42
assert 51-chainbodies(old)==10 and 51-chainbodies(new)==9
assert all(new['86776'][f]==old['86776'][f] for f in old['86776'])
after=frozen_check();assert before==after
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Independent translation provenance, structural lint and field conservation only; no runtime/native/live certification','scriptSHA256':sha(Path(__file__)),'frozenInputCount':17,'frozenBefore':before,'frozenAfter':after,'allFrozenUnchanged':True,'changedFields':changes,'newQuestRecords':0,'questCounts':{'before':2186,'after':2186},'enabledFieldCounts':{'before':9974,'after':9975},'priorPackSourceAuditFilesBytePreserved':True,'historicalOpening':{'englishSHA256':EN,'rawDeepLSHA256':RAW,'finalMyanmarSHA256':MY,'originalFileSHA256':expected_original,'requestResponseIndex':15,'responseTargetIndex':0,'cardinality':27,'allIndexInputsAndLanguageVerified':True,'historicalHoldReasonPreserved':historical['reason']},'currentSource':{'wowheadHTMLSHA256':sha(W/'current-english/1274-wowhead.html'),'sixtyHTMLSHA256':sha(W/'current-english/1274-sixty.html'),'parserAgreesWithPinnedAllFiveStates':True,'progressAbsentBoundaryInspected':True,'twoParagraphs':True,'sourceMarkerCount':1},'honorificLabels':label_results,'rawDeepLContextIgnored':True,'cloudGlossaryUnavailableFreePlan':True,'linguisticLint':{'actualNarrowExceptions':lintactual,'withoutExceptions':lintwithout,'resolvedFormsNoExceptions':resolvedlint},'contextQuestIDs':list(map(int,context_ids)),'contextFieldSlots':25,'contextHashes':context,'allPriorQuestFieldTextConservedExceptOneNullFill':True,'chainFixtureBodyCounts':{'before':41,'after':42,'beforeNullStates':10,'afterNullStates':9,'meaning':'Composed-data inventory only; not live or runtime routing proof'},'runtimeReview':'pending separate engineer/reviewer evidence','nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
OUT.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':'PASS','receipt':str(OUT),'receiptSHA256':sha(OUT),'scriptSHA256':sha(Path(__file__)),'frozenCount':17,'contextSlots':25,'changedFields':changes,'lintIssues':len(lintactual)},ensure_ascii=False))