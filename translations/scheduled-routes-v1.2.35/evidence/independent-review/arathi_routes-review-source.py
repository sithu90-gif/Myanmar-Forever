from pathlib import Path
import json,re,html,hashlib,datetime,copy
W=Path(__file__).resolve().parent.parent
P=W/'arathi_routes'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda s:hashlib.sha256(s.encode('utf8')).hexdigest() if s is not None else None
E=read(P/'english-sources.json');D=read(P/'edited.json');V=read(P/'comparison-provenance.json');A={str(x['id']):x for x in read(P/'review-audit.json')};N=read(P/'pronunciations.json');MA=read(W/'maintained-pronunciations.json');M=read(W/'current-primary-own-id-metadata.json')['records'];MD=read(W/'metadata.json');S={str(x['id']):x for x in read(W/'selection.json')['groups']['arathi_routes']};F=read(P/'frozen-artifact-hashes.json');dec=json.JSONDecoder()
assert sha(P/'frozen-artifact-hashes.json')=='1313172f216a0cee18724b50e445d84176d91f789da262daea643e3b50cdb532'
assert len(F['sha256'])==42
for n,h in F['sha256'].items():assert sha(P/n)==h,n
ids=list(E);fields=['title','detail','objective','progress','complete'];expectedTables={
'92707':[('item',253711,"Goliath's Wristguards",1)],
'92872':[('npc',269668,'Pouch of Tomb Dust thrown into the sea behind Stromgarde',1),('item',278543,'Pouch of Tomb Dust',1)],
'92867':[('npc',2569,'Boulderfist Mauler',5),('npc',2590,'Syndicate Conjuror',3),('npc',2588,'Syndicate Prowler',6),('npc',2558,'Witherbark Berserker',3)],
'95143':[],'95315':[('item',275994,"Captain Nials' Correspondence",1)],
'79624':[('item',213422,'Illegible Recipe',1)],
'79677':[('item',213526,'Hybrid Haunch',1),('item',213527,"Smuggler's Spice Blend",1),('item',283389,"Skonk's List",1)],'79678':[]}
annotations={
'92707':{'detail':["Goliath's Wristguards",'Hammerfall','Drum Fel'],'objective':["Goliath's Wristguards",'Drum Fel','Hammerfall'],'complete':['Witherbark']},
'92872':{'detail':['Azeroth','Pouch of Tomb Dust','Stromgarde Keep'],'objective':['Pouch of Tomb Dust','The Great Sea','Caretaker Alaric','Stromgarde Keep'],'complete':['Pouch of Tomb Dust']},
'92867':{'detail':['Boulderfist','Syndicate','Stromgarde'],'objective':['Stromgarde Keep','Boulderfist','Syndicate','Witherbark','Groundskeeper Lomar'],'complete':['Stromgarde']},
'95143':{'title':["Tan'jani"],'detail':["Tan'jani",'Loch Modan','Riverglades',"Rog'mar"],'objective':['Riverglades',"Rog'mar","Tan'jani"],'complete':["Tor'gan","Krom'rosh",'Twilight']},
'95315':{'title':['Riverglades'],'detail':['Wetlands','Alliance','Farholde',"Captain Nials' Correspondence"],'objective':["Captain Nials' Correspondence",'Riverglades','Farholde Keep','Demar Brant']},
'79624':{'detail':['Illegible Recipe','Ogre'],'objective':['Illegible Recipe','Ogre'],'progress':['Skonk'],'complete':['Illegible Recipe','Skonk']},
'79677':{'detail':['Ogre','Skonk',"Skonk's List"],'objective':['Skonk','Arathi Highlands']},
'79678':{'detail':['Skonk'],'objective':['Skonk'],'complete':['Skonk']}}
for term,value in N.items():assert term not in MA or MA[term]==value
seen=set();sourceproof={};fieldproof={};absent=[];rawtexts=0
for q in ids:
 h=(P/(q+'-wowhead.html')).read_text(encoding='utf8');own=[];g=[]
 for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',h):own.append(dec.raw_decode(h[m.end():])[0])
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',h):
  x=dec.raw_decode(h[m.end():])[0]
  if q in x:g.append(x[q])
 assert own and all(x==M[q]['ownQuest'] for x in own)
 assert g and all(x==M[q]['ownGatherer'] for x in g)
 assert MD[q]==S[q]['installedRecord'] and MD[q]['S']==M[q]['installedSummary']==S[q]['metadata']
 assert own[0]['id']==int(q) and own[0]['name']==E[q]['english']['title']
 assert all(x['reqclass']==0 and x['reqrace']==0 for x in g)
 a=h.index('<h1 class="heading-size-1">');z=h.index('<h2 class="heading-size-3">Description',a);pre=h[a:z];tables=[]
 for quantity,row in re.findall(r'<tr data-icon-list-quantity="(\d+)"[^>]*>(.*?)</tr>',pre,re.S):
  t,num,label=re.search(r'<a[^>]+href="/forever/(npc|item)=(\d+)/[^\"]*"[^>]*>(.*?)</a>',row,re.S).groups();tables.append((t,int(num),html.unescape(re.sub('<[^>]*>','',label)),int(quantity)))
 assert tables==expectedTables[q],(q,tables)
 mappermarker='var myMapper = new Mapper(';i=h.index(mappermarker,a)+len(mappermarker);mapper=dec.raw_decode(h[i:])[0]
 npcmap=[{'id':v['id'],'name':v['name'],'point':v['point']} for zone in mapper['objectives'].values() for level in zone['levels'] for v in level if v['point'] in ['start','end']]
 for f,tag in [('progress','lknlksndgg-progress'),('complete','lknlksndgg-completion')]:assert ('id="'+tag+'"' in h)==(E[q]['english'][f] is not None)
 sourceproof[q]={'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'gQuestsOwnIDOccurrences':len(own),'gathererType5OwnIDOccurrences':len(g),'objectiveProvidedTableRows':tables,'npcMapper':npcmap,'fullInstalledRecordMatched':True,'UAEnglishAliases':[x['en'] for x in S[q]['uaVariants']]}
 fieldproof[q]={}
 for f in fields:
  en=E[q]['english'][f];my=D[q][f];pv=V['fields'][q][f];audit=A[q]['fields'][f]
  assert pv['englishSHA256']==audit['englishSHA256']==th(en)
  for alias in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert audit[alias]==th(my),(q,f,alias)
  assert pv['editedSHA256']==th(my)
  if en is None:
   assert my is None and pv['rawDeepLSHA256'] is None and audit['rawDeepLSHA256'] is None;absent.append({'id':int(q),'field':f})
  else:
   assert len(en.split('\n\n'))==len(my.split('\n\n'))
   assert re.findall(r'<[^>]+>',en)==re.findall(r'<[^>]+>',my),(q,f,'markers')
   req=read(P/pv['rawDeepLRequestFile']);out=read(P/pv['rawDeepLResponseFile']);ix=read(P/pv['rawDeepLIndexFile']);i=pv['requestIndex'];oi=pv['responseIndex'];ti=pv['responseTargetIndex']
   assert req['targetLangs']==['MY'] and 'sourceLang' not in req and sum(map(len,req['text']))<5000
   assert req['text'][i]==en==ix[i]['text'] and str(ix[i]['id'])==q and ix[i]['field']==f and ix[i]['englishSHA256']==th(en)
   sc=out['structuredContent'];assert not out['isError'] and json.loads(out['content'][1]['text'])==sc
   assert sc['translations'][ti]['targetLang']=='MY' and len(sc['translations'][ti]['translations'])==len(req['text'])
   raw=sc['translations'][ti]['translations'][oi];assert raw['detectedSourceLanguage']=='EN' and th(raw['text'])==pv['rawDeepLSHA256']==audit['rawDeepLSHA256']
   for typ in ['Request','Response','Index']:assert sha(P/pv['rawDeepL'+typ+'File'])==pv[typ.lower()+'FileSHA256']
   pair=(pv['rawDeepLRequestFile'],i);assert pair not in seen;seen.add(pair);rawtexts+=1
  fieldproof[q][f]={'englishSHA256':th(en),'reviewedMyanmarSHA256':th(my),'sourceState':'available' if en is not None else 'source absent; kept null','wholeIdentitiesChecked':annotations.get(q,{}).get(f,[])}
assert rawtexts==36==sum(len(read(p)['text']) for p in P.glob('deepl-*-request.json')) and len(absent)==4
def check_annotations(candidate):
 for q,fs in annotations.items():
  for f,terms in fs.items():
   for term in terms:assert term+' ('+N[term]+')' in candidate[q][f],(q,f,term)
check_annotations(D)
negative=[]
for q,fs in annotations.items():
 for f,terms in fs.items():
  for term in terms:
   token=term+' ('+N[term]+')';wrong=copy.deepcopy(D);wrong[q][f]=wrong[q][f].replace(token,term,1);assert wrong[q][f]!=D[q][f]
   try:check_annotations(wrong)
   except AssertionError:pass
   else:raise AssertionError(('accepted wrong annotation',q,f,term))
   negative.append({'id':int(q),'field':f,'case':'Remove whole pronunciation for '+term,'result':'rejected by field-specific source-reviewed identity contract'})
# Exact counts/IDs matter even when aggregate totals remain unchanged.
wrong=copy.deepcopy(expectedTables);wrong['92867'][0]=('npc',2569,'Boulderfist Mauler',6);wrong['92867'][2]=('npc',2588,'Syndicate Prowler',5);assert sum(x[3] for x in wrong['92867'])==17 and wrong['92867']!=expectedTables['92867'];negative.append({'case':'Swap Mauler5/Prowler6 while retaining total17','result':'rejected'})
wrong=copy.deepcopy(expectedTables);wrong['79677'][0]=('item',213526,'Balmy Brew',1);assert wrong['79677']!=expectedTables['79677'];negative.append({'case':'Restore old Brew with same quantity','result':'rejected'})
for n,h in F['sha256'].items():assert sha(P/n)==h,n
report={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'arathi_routes','questIDs':8,'fieldSlots':40,'availableFields':36,'absentFields':absent,'sourceProof':sourceproof,'fieldProof':fieldproof,'actualDeepLFields':rawtexts,'independentAnnotationControls':negative,'independentAnnotationControlCount':len(negative),'allCurrentAuditHashAliases':'PASS including all null hashes','frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'frozenBeforeAfter':'42 files unchanged','manualReviewLimitation':'These source/provenance checks supplement actual English/rawDeepL/finalMyanmar linguistic rereading; they do not establish native proofreading or current live/controller testing.'}
out=W/'independent-review/arathi_routes-review-source.json';out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'result':report['result'],'questIDs':8,'fieldSlots':40,'actualDeepLFields':rawtexts,'independentAnnotationControlCount':len(negative),'frozenFilesUnchanged':42,'receiptSHA256':sha(out)},ensure_ascii=False))
