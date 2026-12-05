import json,re,sys,hashlib,copy,datetime
from pathlib import Path
W=Path(__file__).resolve().parent.parent;P=W/'arathi_routes';R=W.parent/'Myanmar-Forever-v1.2.31';O=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead,clean
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint,occurrences
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
textsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
write=lambda n,d:(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=P/'frozen-artifact-hashes.json';manifesthash='3c11dac0544e40cf8d3cc7f3f251296ff0f943802dab76449f4acd472a8b7aa3';frozen=read(manifest)
def freezecheck():
 assert sha(manifest)==manifesthash
 assert len(frozen['sha256'])==68
 for n,h in frozen['sha256'].items():assert sha(P/n)==h,(n,'frozen bytes changed')
 return {'manifestSHA256':sha(manifest),'files':len(frozen['sha256']),'allHashesMatch':True}
before=freezecheck();E=read(P/'english-sources.json');D=read(P/'edited.json');S=read(W/'selection.json');M=read(W/'maintained-pronunciations.json');A=read(P/'pronunciations.json');B=read(P/'source-boundaries.json');SS=read(P/'source-sanity.json');current=read(W/'current-primary-own-id-metadata.json')['records'];meta=read(W/'metadata.json');prov=read(P/'comparison-provenance.json');aud={str(x['id']):x for x in read(P/'review-audit.json')};sel={str(x['id']):x for x in S['groups']['arathi_routes']};dec=json.JSONDecoder()
assert len(M)==5740 and len(E)==20
assert S['reviewGroups']['arathi_routes']==[[638,639,640,641,643,644,645,646],[663,662,664,665,666,668],[669,670,651,652,653,688]]
assert not read(P/'held-fields.json')
metadatahash=read(W/'metadata-reference.json')['decodedCatalogSHA256'];assert sha(W/'metadata.json')==metadatahash
assert sha(W/'installed-records.json')==metadatahash
sourcechecks=[];fieldhashes={};identity=[]
for q in E:
 h=(P/f'{q}-wowhead.html').read_text(encoding='utf8');hs=sha(P/f'{q}-wowhead.html');en=E[q]['english'];assert parse_wowhead(h)==en
 assert E[q]['sourceSHA256']==E[q]['sourceHTMLSHA256']==hs
 own=[dec.raw_decode(h[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',h)]
 assert own and all(v==own[0] for v in own)
 gathers=[];npc=[];tables=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*(\d+)\s*,\s*(\d+)\s*,\s*',h):
  data=dec.raw_decode(h[m.end():])[0]
  if m.group(1)=='5' and q in data:gathers.append(data[q])
  if m.group(1)=='1':npc.extend({'id':i,'name':v.get('name_enus')} for i,v in data.items())
 assert gathers and all(v==gathers[0] for v in gathers)
 assert own[0]==current[q]['ownQuest']==B[q]['ownIDMetadata']==SS[q]['ownPrimary']
 assert gathers==B[q]['ownIDGatherer']==SS[q]['ownGathererRecords'] and gathers[0]==current[q]['ownGatherer']
 assert own[0]['id']==int(q) and own[0]['name']==en['title']==gathers[0]['name_enus']
 assert own[0]['level']==meta[q]['S']['5'] and own[0]['reqlevel']==meta[q]['S']['4']
 assert meta[q]==SS[q]['installedRecord'] and meta[q]['S']==sel[q]['metadata']
 assert own[0]['side']==gathers[0]['_side'] and gathers[0]['reqclass']==gathers[0]['reqrace']==0
 assert own[0]['envChange']['status'] in ['unchanged','updated'] and not re.search(r'unavailable|unused|removed',str(own[0]['envChange']),re.I)
 assert B[q]['allPrimaryStateFields']==en and B[q]['sourceHTMLSHA256']==hs
 assert SS[q]['allUAVariants']==sel[q]['uaVariants']
 assert B[q]['allUAVariantEnglishAliases']==SS[q]['englishAliases']==sorted({v['en'] for v in sel[q]['uaVariants']})
 assert en['title'] in SS[q]['englishAliases']
 assert all(v['faction']=={1:'Alliance',2:'Horde',3:'Both'}[own[0]['side']] for v in sel[q]['uaVariants'])
 noscript=re.sub(r'<script\b[^>]*>.*?</script>','',h,flags=re.S|re.I);main=noscript[noscript.index('<h1 class="heading-size-1"'):];area=re.search(r'</h1>(.*?)(?:<h2|<div class="pad")',main,re.S)[1]
 assert clean(area)==B[q]['objectiveProvidedRewardAreaText']
 rawarea=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>(.*?)(?=<h2[^>]*>Description</h2>)',h,re.S)[1]
 assert textsha(rawarea)==B[q]['objectiveProvidedRewardAreaSHA256']
 fieldhashes[q]={}
 for f,enval in en.items():
  my=D[q][f];ah=aud[q]['fields'][f];fieldhashes[q][f]={'englishSHA256':textsha(enval),'reviewedMyanmarSHA256':textsha(my)}
  assert (enval is None)==(my is None)
  assert ah['englishSHA256']==textsha(enval)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert ah[k]==textsha(my),(q,f,k)
  assert ah['sourceHTMLSHA256']==hs
  assert enval is None or enval.count('\n\n')==my.count('\n\n')
  if enval is not None:
   assert re.findall(r'\d+',enval)==re.findall(r'\d+',my),(q,f,'digits')
   assert sorted(re.findall(r'<(?:name|class|race)>',enval))==sorted(re.findall(r'<(?:name|class|race)>',my)),(q,f,'markers')
  for o in occurrences(my or ''):
   if o['annotation']:
    assert o['term'] in enval,(q,f,o['term'],'retained phrase not source')
    expected=A[o['term']]
    if q=='665' and f=='detail' and o['term']=="O'Breen" and "Mr. O'Breen ("+o['annotation']+")" in my:expected=A["Mr. O'Breen"]
    assert o['annotation']==expected,(q,f,o)
    if o['term'] in M:assert o['annotation']==M[o['term']]
    identity.append({'id':int(q),'field':f,'term':o['term'],'pronunciation':o['annotation'],'maintainedExact':o['term'] in M})
 sourcechecks.append({'id':int(q),'sourceHTMLSHA256':hs,'ownQuest':own[0],'ownGathererRecords':gathers,'currentNPCRecords':npc,'objectiveAreaText':clean(area),'UAEnglishAliases':SS[q]['englishAliases'],'UAVariants':len(SS[q]['allUAVariants']),'installedRecordsMatch':True,'sourceFieldsMatch':True,'secondary':E[q]['references']['sixty']})
assert not lint(D,A,read(P/'annotation-exceptions.json'))
# Execute the actual frozen root validator, preserving all validation code and assertions.
v=W/'verify_workers.py';vb=v.read_bytes();vc=vb.decode('utf8');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";new="(W/'independent-review'/'arathi_routes-review-raw.json').write_text";assert vc.count(old)==1
sys.argv=[str(v),'arathi_routes'];exec(compile(vc.replace(old,new),str(v),'exec'),{'__file__':str(v),'__name__':'__main__'});assert v.read_bytes()==vb
raw=read(O/'arathi_routes-review-raw.json');assert raw['result']=='PASS' and raw['sourcedFields']==raw['enabledFields']==96
# All actual requests, indexes and structured/text response copies; each96 source slots once.
chains=[];seen=set();requests=[]
for batch in prov['batchFiles']:
 rq=read(P/batch['requestFile']);out=read(P/batch['responseFile']);ix=read(P/batch['indexFile']);outdata=out['structuredContent'];assert rq['targetLangs']==['MY'] and 'sourceLang' not in rq and not rq.get('customInstructions')
 assert len(rq['text'])==len(ix)==batch['texts'] and sum(map(len,rq['text']))==batch['textCharacters']<5000 and len(ix)<=50
 assert rq.get('context') and any(rq['context'] in t for row in E.values() for t in row['english'].values() if t)
 copies=[]
 for c in out['content']:
  if c.get('type')=='text':
   try:d=json.loads(c['text'])
   except ValueError:continue
   if 'translations' in d:copies.append(d)
 assert copies and all(c==outdata for c in copies)
 for n,t in enumerate(rq['text']):
  x=ix[n];q=str(x['id']);f=x['field'];pr=prov['fields'][q][f];result=outdata['translations'][0]['translations'][n]
  assert t==E[q]['english'][f]==x['text'];assert x['englishSHA256']==textsha(t)
  assert pr['rawDeepLRequestFile']==batch['requestFile'] and pr['rawDeepLResponseFile']==batch['responseFile'] and pr['rawDeepLIndexFile']==batch['indexFile']
  assert pr['requestIndex']==pr['responseIndex']==n and pr['responseTargetIndex']==0
  assert textsha(result['text'])==pr['rawDeepLSHA256'] and textsha(D[q][f])==pr['editedSHA256']
  assert (q,f) not in seen;seen.add((q,f));chains.append({'id':int(q),'field':f,'request':batch['requestFile'],'requestIndex':n,'rawSHA256':textsha(result['text']),'englishSHA256':textsha(t),'finalMyanmarSHA256':textsha(D[q][f]),'detectedSourceLanguage':result['detectedSourceLanguage']})
 requests.append({'request':batch['requestFile'],'texts':len(ix),'characters':sum(map(len,rq['text'])),'contextSent':True,'contextApplied':'Free service notice says ignored','requestSHA256':sha(P/batch['requestFile']),'responseSHA256':sha(P/batch['responseFile']),'indexSHA256':sha(P/batch['indexFile'])})
assert len(requests)==5 and len(chains)==len(seen)==96
# Independently source-bound semantic checks; exact prose read above establishes their meaning.
C=read(P/'semantic-contracts.json');I=read(P/'identity-contracts.json')
def verify(ds):
 for x in I['contracts']:
  q=str(x['id']);f=x['field'];assert x['englishSHA256']==textsha(E[q]['english'][f]);assert all(t in E[q]['english'][f] and t in ds[q][f] for t in x['terms'])
 for key,h in C['englishSHA256'].items():
  q,f=key.split('.');assert textsha(E[q]['english'][f])==h
 for x in C['numeric']:
  q=str(x['id']);f=x['field']
  for z in x['bindings']:
   assert re.search(r'\b'+str(z['quantity'])+r'\s+'+re.escape(z['term'])+r'\b',E[q]['english'][f]);assert re.search(re.escape(z['term'])+r'\s*\([^)]*\)\s*'+str(z['quantity'])+r'\b',ds[q][f])
 for cat in ['written','actions']:
  for x in C[cat]:assert all(t in ds[str(x['id'])][x['field']] for t in x['needles']) and all(t not in ds[str(x['id'])][x['field']] for t in x.get('forbidden',[]))
 for x in C['ordered']:
  positions=[ds[str(x['id'])][x['field']].index(t) for t in x['terms']];assert positions==sorted(positions) and len(positions)==len(set(positions))
 for x in C['directions']:
  for z in x['bindings']:assert z['span'] in ds[str(x['id'])][x['field']] and z['place'] in z['span'] and z['direction'] in z['span']
 # Extra checks cover literal English stages/destinations not all covered by author contracts.
 for q,f,es,ms in [(645,'detail','behind the chapel','ဝတ်ပြုကျောင်းငယ်နောက်ဘက်'),(665,'detail','just up the hill','တောင်ကုန်းပေါ် နည်းနည်းတက်'),(653,'detail','in a shop of the Forlorn Cavern','Forlorn Cavern (ဖော်လောန် ကဲဗန်) ထဲက ဆိုင်တစ်ဆိုင်မှာ'),(688,'detail','Speak with Zaruk in Hammerfall','Hammerfall (ဟဲမ်မာဖောလ်) က Zaruk (ဇာရုခ်) နဲ့ စကားပြောပါ'),(670,'progress','from Booty Bay to Ratchet','Booty Bay (ဘူတီ ဘေး) ကနေ Ratchet (ရက်ချက်တ်) အထိ')]:
  assert es in E[str(q)]['english'][f] and ms in ds[str(q)][f]
 for q in [653,688]:assert 'giants' in E[str(q)]['english']['detail'] and 'giants (ဂျိုင်ယန့်စ်)' in ds[str(q)]['detail']
 assert C['formalHolds']==[]
verify(D);neg=[]
def bad(name,q,f,old,new):
 d=copy.deepcopy(D);assert old in d[str(q)][f];d[str(q)][f]=d[str(q)][f].replace(old,new);assert d[str(q)][f]!=D[str(q)][f]
 try:verify(d)
 except (AssertionError,ValueError):neg.append({'name':name,'id':q,'field':f,'englishSHA256':textsha(E[str(q)]['english'][f]),'positiveMyanmarSHA256':textsha(D[str(q)][f]),'negativeMyanmarSHA256':textsha(d[str(q)][f]),'result':'REJECTED'})
 else:raise AssertionError(('meaningful negative accepted',name))
bad('11 fragments changed to12',640,'objective','11 ခု','12 ခု')
bad('10raiders3sorceresses target/count swap',664,'objective','Daggerspine Raiders (ဒက်ဂါစပိုင်းန် ရေးဒါဇ်) 10 ယောက်နဲ့ Daggerspine Sorceresses (ဒက်ဂါစပိုင်းန် ဆော်ဆရက်စ်ဇ်) 3','Daggerspine Raiders (ဒက်ဂါစပိုင်းန် ရေးဒါဇ်) 3 ယောက်နဲ့ Daggerspine Sorceresses (ဒက်ဂါစပိုင်းန် ဆော်ဆရက်စ်ဇ်) 10')
bad('10 gems changed to11',666,'objective','10 ခု','11 ခု')
bad('written eleven changed to twelve',640,'detail','ဆယ့်တစ်ပိုင်း','ဆယ့်နှစ်ပိုင်း')
bad('four sigils changed to three',645,'detail','ဆစ်ဂျစ်လ်လေးခု','ဆစ်ဂျစ်လ်သုံးခု')
bad('northeast changed southeast',638,'detail','အရှေ့မြောက်','အရှေ့တောင်')
bad('OR condition changed AND',651,'detail','ဒါမှမဟုတ်','ပြီးတော့')
bad('banishment changed killing',651,'detail','နှင်ထုတ်ဖို့','သတ်ဖို့')
bad('escort loses return leg',665,'objective','အသွားအပြန်','အသွား')
bad('goggles return negated',666,'objective','ပြန်ပေးစေချင်တယ်','ပြန်မပေးစေချင်တယ်')
bad('readiness inverted Alliance',653,'detail','ငါ အဆင်သင့်ဖြစ်တဲ့အခါ','ငါ အဆင်သင့်မဖြစ်တဲ့အခါ')
bad('readiness inverted Horde',688,'detail','ငါ အဆင်သင့်ဖြစ်တဲ့အခါ','ငါ အဆင်သင့်မဖြစ်တဲ့အခါ')
bad('confidentiality replaced public',670,'detail','လျှို့လျှို့ဝှက်ဝှက်','လူသိရှင်ကြား')
bad('tomb behind chapel inverted',645,'detail','ဝတ်ပြုကျောင်းငယ်နောက်ဘက်','ဝတ်ပြုကျောင်းငယ်ရှေ့ဘက်')
bad('cave uphill inverted downhill',665,'detail','တောင်ကုန်းပေါ် နည်းနည်းတက်','တောင်ကုန်းအောက် နည်းနည်းဆင်း')
bad('giants omitted',653,'detail','giants (ဂျိုင်ယန့်စ်)','သူတို့')
bad('source shop omitted',653,'detail','ထဲက ဆိုင်တစ်ဆိုင်မှာ','ထဲမှာ')
bad('destination Ratchet changed',670,'progress','Ratchet (ရက်ချက်တ်)','Hammerfall (ဟဲမ်မာဖောလ်)')
bad('order kill/deliver reversed',652,'objective','Fozruk (ဖော့ဇ်ရုခ်) ကို ရှာပြီး သတ်ပါ။ Rod of Order (ရော့ဒ် အော့ဗ် အော်ဒါ) ကို Arathi Highlands (အာရာသီ ဟိုင်းလန်းဒ်စ်) ရှိ Keystone (ကီးစတုန်း) ထံ ယူလာပါ။','Rod of Order (ရော့ဒ် အော့ဗ် အော်ဒါ) ကို Arathi Highlands (အာရာသီ ဟိုင်းလန်းဒ်စ်) ရှိ Keystone (ကီးစတုန်း) ထံ ယူလာပါ။ Fozruk (ဖော့ဇ်ရုခ်) ကို ရှာပြီး သတ်ပါ။')
after=freezecheck();report={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenBefore':before,'frozenAfter':after,'actualRootValidator':{'source':str(v),'sha256':sha(v),'onlyModification':old+' redirected to own independent-review/arathi_routes-review-raw.json terminal write','validationLogicUnchanged':True,'rawReceiptSHA256':sha(O/'arathi_routes-review-raw.json')},'metadataCatalogSHA256':metadatahash,'sourceChecks':sourcechecks,'fieldHashes':fieldhashes,'DeepLRequests':requests,'DeepLFieldChains':chains,'paragraphDigitsMarkers':'PASS all100slots/96available','identityAnnotations':identity,'maintainedTermCount':len(M),'maintainedExactConflicts':[],'identityContracts':len(I['contracts']),'semanticContractCounts':{k:len(C[k]) for k in ['numeric','written','actions','ordered','directions']},'negativeControls':neg,'nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','claimLimit':'Machine checks supplement the separate complete bilingual reread; no native or live claim.'};write('arathi_routes-review-checks.json',report)
print(json.dumps({'result':'PASS','frozenFiles':68,'questIDs':20,'fieldSlots':100,'sourcedFields':96,'DeepLRequests':len(requests),'negativeControlsRejected':len(neg)}))
