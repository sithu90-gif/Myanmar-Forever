import json,re,hashlib,sys,datetime,copy
from pathlib import Path
P=Path.cwd();W=P/'work/morning-2026-12-05';D=W/'stranglethorn_routes';O=W/'independent-review';R=P/'work/Myanmar-Forever-v1.2.30'
load=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
write=lambda name,data:(O/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
manifest=load(D/'frozen-artifact-hashes.json');assert sha(D/'frozen-artifact-hashes.json')=='21859d96f42f60a1c25b31a10d487fe99dc6ad418ebc4e0d97ef96ef29f50cc2'
def frozen():
 hashes={n:sha(D/n) for n in manifest['sha256']};assert hashes==manifest['sha256'];return hashes
before=frozen();assert len(before)==68
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua,compare_upstream
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
sel=load(W/'selection.json');rows=sel['groups']['stranglethorn_routes'];ids=[str(x['id']) for x in rows];E=load(D/'english-sources.json');M=load(D/'edited.json');B=load(D/'source-boundaries.json');A={str(x['id']):x for x in load(D/'review-audit.json')};meta=load(W/'current-primary-own-id-metadata.json')['records'];installed=load(W/'metadata.json');F=['title','detail','objective','progress','complete']
assert sel['reviewGroups']['stranglethorn_routes']==[[616,578,601,602,603,610,611],[581,582,584,585,596,629,95748,95770]]
ref=load(W/'upstream-reference.json');cat=P/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';pkg=P/'work/upstream/UA_Forever-1.2.1.zip'
assert sha(cat)==ref['catalogSHA256'] and sha(pkg)==ref['assetSHA256'];ua,_=load_ua(cat);old,_=load_ua(P/'work/upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua');delta=compare_upstream(old,ua);assert not {int(x) for x in ids}&{x['id'] for x in delta['changedQuestRecords']}
dec=json.JSONDecoder();source=[];states=[];fieldhashes={};secondary_differences=[]
for row in rows:
 q=str(row['id']);h=(D/(q+'-wowhead.html')).read_text(encoding='utf8');parsed=parse_wowhead(h);wh=E[q]['references']['wowhead'];assert parsed==wh['english'];assert sha(D/(q+'-wowhead.html'))==wh['sha256']==E[q]['sourceHTMLSHA256']==E[q]['sourceSHA256'];assert ua[int(q)]==row['uaVariants']==B[q]['allUAVariants']
 own=[dec.raw_decode(h[x.end():])[0] for x in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',h)];g=[]
 for x in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',h):
  table=dec.raw_decode(h[x.end():])[0]
  if q in table:g.append(table[q])
 assert own and g and all(x==own[0] for x in own) and all(x==g[0] for x in g);assert own==B[q]['ownIDExtend'] and g==B[q]['ownIDGatherer'];assert own[0]==meta[q]['ownQuest'] and g[0]==meta[q]['ownGatherer']
 assert own[0]['name']==parsed['title']==E[q]['en']==row['metadata']['1'];assert not re.search('Unused|REUSE ME|<NYI>',own[0]['name'],re.I);assert installed[q]==row['installedRecord']==B[q]['installedFullRecord'];assert installed[q]['S']==row['metadata']==B[q]['installedSummary'];assert g[0]['reqclass']==g[0]['reqrace']==0
 tables=[clean(t) for t in re.findall(r'<table[^>]*class="[^"]*icon-list[^>]*>(.*?)</table>',h,re.S)][:10];assert tables==B[q]['objectiveTableLabels']
 sec=E[q]['references']['sixty'];sn=D/(q+'-sixty.html')
 if sn.is_file():
  hs=sn.read_text(encoding='utf8');patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
  patterns.update({f:rf'<h2>{head}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,head in [('detail','Description'),('progress','Progress'),('complete','Completion')]});sp={f:clean(m[1]) or None if (m:=re.search(pat,hs,re.S)) else None for f,pat in patterns.items()};assert sp==sec['english'] and sha(sn)==sec['sha256']
  secondary_differences += [{'id':int(q),'field':f,'primarySHA256':th(parsed[f]),'secondarySHA256':th(sp[f]),'primaryPresent':bool(parsed[f]),'secondaryPresent':bool(sp[f])} for f in F if parsed[f]!=sp[f]]
 else:assert q=='602' and 'timed out' in sec['error'].lower()
 for f in F:
  en=E[q]['english'][f];my=M[q][f];rev=A[q]['fields'][f];assert rev['englishSHA256']==th(en)
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert rev[key]==th(my),(q,f,key)
  if en!=parsed[f]:assert (q,f)==('578','progress') and parsed[f] is None and en==sec['english'][f] and E[q]['fieldSourceOverrides'][f]['reference']=='sixty'
  assert (en is None)==(my is None)
  if en:
   assert len(en.split('\n\n'))==len(my.split('\n\n'));assert sorted(re.findall(r'<(?:name|race|class)>',en))==sorted(re.findall(r'<(?:name|race|class)>',my));assert re.findall(r'\d+',en)==re.findall(r'\d+',my)
  else:states.append([int(q),f])
  fieldhashes[q+'.'+f]={'englishSHA256':th(en),'reviewedMyanmarSHA256':th(my)}
 source.append({'id':int(q),'ownIDQuest':own[0],'ownIDGatherer':g[0],'duplicateCounts':[len(own),len(g)],'sourceHTMLSHA256':sha(D/(q+'-wowhead.html')),'installedPreQuestSingle':installed[q].get('13',[]),'installedPreQuestGroup':installed[q].get('12',[]),'UAEnglishAliases':[x['en'] for x in ua[int(q)]],'UAFactions':[x.get('faction') for x in ua[int(q)]],'objectiveTableLabels':tables})
assert states==[[616,'progress'],[603,'progress']] and load(D/'held-fields.json')==[]
# Execute the actual shared verifier, changing ONLY its final report destination.
vp=W/'verify_workers.py';v=vp.read_text(encoding='utf8');oldwrite='(W/filename if len(groups)==3 else W/groups[0]/filename).write_text';newwrite="(W/'independent-review'/'stranglethorn_routes-review-raw.json').write_text";assert v.count(oldwrite)==1
sys.argv=[str(vp),'stranglethorn_routes'];exec(compile(v.replace(oldwrite,newwrite),str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'})
# Run the author's full source-bound semantic controls unchanged except the write destination.
sp=D/'verify_semantics.py';v=sp.read_text(encoding='utf8');oldwrite="(D/'semantic-check-receipt.json').write_text";newwrite="(D.parent/'independent-review'/'stranglethorn_routes-review-semantic.json').write_text";assert v.count(oldwrite)==1
exec(compile(v.replace(oldwrite,newwrite),str(sp),'exec'),{'__file__':str(sp),'__name__':'__main__'})
prov=load(D/'comparison-provenance.json');chains=[]
for batch in prov['batchFiles']:
 rq=load(D/batch['requestFile']);resp=load(D/batch['responseFile']);assert not resp.get('isError');assert 'sourceLang' not in rq and 'customInstructions' not in rq;assert len(rq['text'])<=50 and sum(map(len,rq['text']))<5000
 payload=[json.loads(x['text']) for x in resp['content'] if x.get('type')=='text' and x.get('text','').lstrip().startswith('{')];assert len(payload)==1 and payload[0]==resp['structuredContent']
 assert rq.get('context') and any(rq['context'] in (E[q]['english']['detail'] or '') for q in ids)
 for item in resp['structuredContent']['translations'][0]['translations']:assert item['detectedSourceLanguage']=='EN' and item['text']
 chains.append({'requestFile':batch['requestFile'],'texts':len(rq['text']),'chars':sum(map(len,rq['text'])),'responseContentMatchesStructured':True,'sourceLanguage':'unset','targetLanguages':rq['targetLangs'],'providerIgnoredParameters':resp['structuredContent'].get('ignoredParameters')})
assert sum(x['texts'] for x in chains)==73
final=frozen();assert before==final
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Independent machine/source supplement only; semantic conclusions and required changes are in stranglethorn_routes.json','manifestSHA256':sha(D/'frozen-artifact-hashes.json'),'frozenAuthorFilesBefore':before,'frozenAuthorFilesAfter':final,'sourceRecords':source,'all75FieldHashes':fieldhashes,'unavailableSlots':states,'sourceSecondaryDifferences':secondary_differences,'rawDeepLBatches':chains,'officialUA':ref,'UASelectedVariantsMatchExactCatalog':True,'UAChangesSince1_1_4':delta,'actualSharedVerifierSHA256':sha(vp),'actualAuthorSemanticVerifierSHA256':sha(sp),'maintainedPronunciationsSHA256':sha(W/'maintained-pronunciations.json'),'rootMaintainedScreenSHA256':sha(W/'maintained-identity-screen.json'),'pending':['native Myanmar proofreading','new pronunciation approval','current live Forever verification','controller hardware verification']}
write('stranglethorn_routes-review-checks.json',out)
print(json.dumps({'result':'PASS','questIDs':len(ids),'slots':len(fieldhashes),'availableFields':73,'unavailableSlots':states,'frozenFiles':len(final),'requests':len(chains),'sourceRecords':len(source)}))
