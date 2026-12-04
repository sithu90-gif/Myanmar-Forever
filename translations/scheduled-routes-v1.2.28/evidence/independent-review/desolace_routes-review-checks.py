import json,sys,re,hashlib,datetime,zipfile
from pathlib import Path
O=Path(__file__).resolve().parent;W=O.parent;P=W/'desolace_routes';ROOT=W.parents[1];R=ROOT/'work/Myanmar-Forever-v1.2.28'
def read(p): return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def ts(t): return hashlib.sha256(t.encode()).hexdigest() if t is not None else None
def save(p,v): Path(p).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
M=read(P/'frozen-artifact-hashes.json');mh=sha(P/'frozen-artifact-hashes.json')
assert mh=='9c22f7c3aa36d6aa6d9249f1e7b153fae96a458c50d6566ba16cf8f4969efb4d'
def frozen():
 a={f:sha(P/f) for f in M['sha256']};assert a==M['sha256'];return a
before=frozen();sys.path.insert(0,str(R/'tools'))
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua,compare_upstream
s=read(P/'english-sources.json');my=read(P/'edited.json');selection=read(W/'selection.json');meta=read(W/'metadata.json');rootmeta=read(W/'current-primary-own-id-metadata.json')['records'];bounds=read(P/'source-boundaries.json');dec=json.JSONDecoder();fields=['title','detail','objective','progress','complete'];ids=[str(x['id']) for x in selection['groups']['desolace_routes']]
# Execute actual scoped verifier, changing only its final report destination.
vp=W/'verify_workers.py';src=vp.read_text(encoding='utf-8');old='(W/filename if len(groups)==3 else W/groups[0]/filename)';new="(W/'independent-review'/'desolace_routes-review-raw.json')"
assert src.count(old)==1;scoped=src.replace(old,new);argv=sys.argv[:];sys.argv=[str(vp),'desolace_routes'];exec(compile(scoped,str(vp),'exec'),{'__name__':'__main__','__file__':str(vp)});sys.argv=argv
actual=read(O/'desolace_routes-review-raw.json');assert actual['sourcedFields']==actual['enabledFields']==87
records=[];secondary_absent=[];source_links=[]
for q in ids:
 hp=P/(q+'-wowhead.html');raw=hp.read_text(encoding='utf-8');en=parse_wowhead(raw);assert en==s[q]['english'];assert sha(hp)==rootmeta[q]['sourceHTMLSHA256']==s[q]['sourceHTMLSHA256']
 own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert own and all(x==own[0] for x in own)
 ga=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  table=dec.raw_decode(raw[m.end():])[0]
  if q in table: ga.append(table[q])
 assert ga and all(x==ga[0] for x in ga);assert own[0]==bounds[q]['ownPrimaryRecord']==rootmeta[q]['ownQuest'];assert ga==bounds[q]['ownGathererRecords'];assert ga[0]==rootmeta[q]['ownGatherer']
 assert own[0]['id']==int(q) and own[0]['name']==en['title']==meta[q]['S']['1'];assert own[0]['reqlevel']==meta[q]['S']['4'] and own[0]['level']==meta[q]['S']['5'];assert ga[0]['reqrace']==ga[0]['reqclass']==0
 assert not re.search(r'<NYI>|REUSE ME|\bUnused\b|\bObsolete\b',en['title'],re.I)
 assert bounds[q]['installedQuestRecord']==meta[q];assert bounds[q]['installedPreQuestGroup12']==meta[q].get('12');assert bounds[q]['installedPreQuestSingle13']==meta[q].get('13');assert bounds[q]['installedNext22']==meta[q]['S'].get('22')
 assert bounds[q]['primaryParagraphs']=={f:en[f].split('\n\n') if en[f] else None for f in en}
 rs=[]
 for f in fields:
  a=en[f];b=my[q][f];assert (a is None)==(b is None)
  if a:
   assert len(a.split('\n\n'))==len(b.split('\n\n'));assert re.findall(r'<[^>]*>',a)==re.findall(r'<[^>]*>',b)
  rs.append({'field':f,'englishSHA256':ts(a),'reviewedMyanmarSHA256':ts(b),'sourcePresent':a is not None,'paragraphs':len(a.split('\n\n')) if a else 0,'markers':re.findall(r'<[^>]*>',a or '')})
 sp=P/(q+'-sixty.html');secondary=s[q]['references'].get('sixty',{})
 if sp.exists():
  raw2=sp.read_text(encoding='utf-8');pats={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
  pats.update({f:r'<h2>'+h+r'</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,h in [('detail','Description'),('progress','Progress'),('complete','Completion')]})
  parsed={f:clean(m[1]) or None if (m:=re.search(p,raw2,re.S)) else None for f,p in pats.items()};assert parsed==secondary['english'];assert sha(sp)==secondary['sha256']
 else: assert secondary.get('error');parsed=None;secondary_absent.append({'id':int(q),'evidence':secondary})
 objective=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>\s*(.*?)(?:<table|<ul|<h2|<div class="pad")',raw,re.S)
 description=re.search(r'<h2[^>]*>Description</h2>(.*?)(?:<h2|<div class="pad")',raw,re.S)
 sections={'objective':objective[1] if objective else None,'detail':description[1] if description else None}
 for f,h in [('progress','progress'),('complete','completion')]:
  m=re.search(r'<div id="lknlksndgg-'+h+r'"[^>]*>(.*?)</div>',raw,re.S);sections[f]=m[1] if m else None
 links={f:[{'kind':k,'id':n,'label':clean(label)} for k,n,label in re.findall(r'<a[^>]*href="/forever/(item|npc|zone|faction|spell|object)=(\d+)[^"]*"[^>]*>(.*?)</a>',h or '',re.S)] for f,h in sections.items()}
 for f,ls in links.items():
  for x in ls:
   # All literal named linked item/NPC/place identities visible in English are retained.
   if x['label'] in en.get(f,''):
    assert x['label'] in my[q][f],(q,f,'linked identity missing',x)
 tables=[clean(x) for x in re.findall(r'<table class="icon-list"[^>]*>(.*?)</table>',raw,re.S)];assert tables==bounds[q]['objectiveTables']
 source_links.append({'id':int(q),'links':links})
 records.append({'id':int(q),'primaryHTMLSHA256':sha(hp),'secondaryHTMLSHA256':sha(sp) if sp.exists() else None,'ownQuest':own[0],'ownGathererRecords':ga,'installedSummary':meta[q]['S'],'fields':rs,'objectiveTables':tables,'secondaryParsed':parsed,'rawBoundaries':{f:{'html':h,'sha256':ts(h)} for f,h in sections.items()},'upstreamVariants':bounds[q]['upstreamVariants']})
# Independent pins and parsed catalog equality.
pin=read(W/'upstream-reference.json');cat=ROOT/'work/upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua';package=ROOT/'work/upstream/UA_Forever-1.1.4.zip';assert sha(cat)==pin['catalogSHA256'];assert sha(package)==pin['assetSHA256']
ua,_=load_ua(cat);prev,_=load_ua(ROOT/'work/upstream/1.1.2/UA_Forever/entries/forever/cliend_db/quests.lua');diff=compare_upstream(prev,ua);assert not any(diff.values())
for row in selection['groups']['desolace_routes']:
 q=str(row['id']);assert ua[row['id']]==row['uaVariants']==bounds[q]['upstreamVariants'];assert {v['en'] for v in ua[row['id']]}=={s[q]['english']['title']}
# Full current 50 exact-ID level/required-level evidence is internally consistent.
all50=read(W/'current-primary-own-id-metadata.json');assert len(all50['records'])==50 and not all50['installedCurrentLevelDifferences']
for q,r in all50['records'].items():
 assert r['ownQuest']['reqlevel']==meta[q]['S']['4'] and r['ownQuest']['level']==meta[q]['S']['5']
# Actual author semantic suite, allowing I/O only in this review namespace.
sp=P/'check_semantics.py';code=sp.read_text(encoding='utf-8');needle="def save(n,v):(P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
replacement="def save(n,v):\n if n=='semantic-controls-receipt.json':\n  (P.parent/'independent-review'/'desolace_routes-review-semantic-controls.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')\n else: assert read(n)==v,(n,'regenerated contract changed')"
assert code.count(needle)==1;exec(compile(code.replace(needle,replacement),str(sp),'exec'),{'__name__':'__main__','__file__':str(sp)})
sem=read(O/'desolace_routes-review-semantic-controls.json');assert len(sem['negativeControls'])==12 and sem['positiveContracts']==52
# Independent semantic source bindings supplement the unchanged suite.
independent=[]
def check_bindings(d):
 for q,f,clauses in [(1367,'detail',['Magram','သူတို့ရန်သူ Gelkis','ရွေးချယ်ရင်','လုံလောက်တဲ့ လေးစားမှု ရလာတဲ့အခါ','Warug','အရှေ့တောင်ဘက်']),(1368,'detail',['Gelkis','အမုန်းဆုံးပြိုင်ဘက် Magram','ရွေးချယ်ရင်','လေးစားမှု ရလာပြီးနောက်','Uthek the Wise','အနောက်တောင်ဘက်']),(1386,'objective',['Kolkar Centaurs (ကော်လ်ကာ ဆန်တောစ်) 12','Kolkar Scouts (ကော်လ်ကာ စကောက်တ်စ်) 12','Kolkar Maulers (ကော်လ်ကာ မောလာစ်) 6','Warug']),(5741,'detail',['ကောလာဟလ','ဒဏ္ဍာရီအရ','မပေးရဘူး','ထိပ်ပေါ်မှာ']),(97265,'complete',['လှည့်လည်နေသရွေ့','အရဲမစွန့်နိုင်ဘူး','သူ့လက်ထဲမှာ','သေခြင်းတောင် ထွက်ပေါက် ဖြစ်မှာ မဟုတ်ဘူး']),(92814,'detail',['သူမ အပြစ်ကြောင့် မဟုတ်ဘဲ']),(92755,'progress',['ပျောက်သွား၊ ပျက်စီးသွား','စွမ်းအား ကုန်သွား','အသစ် မဟုတ်ဘူး'])]:
  assert all(t in d[str(q)][f] for t in clauses),(q,f,'source condition/target binding')
check_bindings(my)
for label,q,f,old,new in [('Magram choice wrong enemy',1367,'detail','သူတို့ရန်သူ Gelkis','သူတို့ရန်သူ Magram'),('Gelkis choice wrong spokesman',1368,'detail','Uthek the Wise','Warug'),('same digit inventory Scouts/Maulers reversed',1386,'objective','Kolkar Scouts (ကော်လ်ကာ စကောက်တ်စ်) 12 ကောင်နှင့် Kolkar Maulers (ကော်လ်ကာ မောလာစ်) 6','Kolkar Scouts (ကော်လ်ကာ စကောက်တ်စ်) 6 ကောင်နှင့် Kolkar Maulers (ကော်လ်ကာ မောလာစ်) 12'),('rumor made certainty',5741,'detail','ကောလာဟလ','အတည်ပြုချက်'),('soulstone death negation reversed',97265,'complete','သေခြင်းတောင် ထွက်ပေါက် ဖြစ်မှာ မဟုတ်ဘူး','သေခြင်းက ထွက်ပေါက် ဖြစ်မှာပဲ')]:
 d=json.loads(json.dumps(my));assert old in d[str(q)][f];d[str(q)][f]=d[str(q)][f].replace(old,new)
 try: check_bindings(d)
 except AssertionError: independent.append({'label':label,'id':q,'field':f,'result':'REJECTED'})
 else: raise AssertionError(('negative passed',label))
pron=read(P/'pronunciations.json');maint=read(W/'maintained-pronunciations.json');assert len(maint)==5376;assert not [(t,v,maint[t]) for t,v in pron.items() if t in maint and v!=maint[t]]
after=frozen();assert before==after and mh==sha(P/'frozen-artifact-hashes.json')
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'desolace_routes','questIDs':18,'fieldSlots':90,'sourcedFields':87,'enabledFields':87,'unavailableFields':[[1361,'progress'],[1362,'progress'],[97265,'progress']],'formalHolds':0,'frozenManifestSHA256':mh,'frozenBefore':before,'frozenAfter':after,'upstreamReference':pin,'upstreamPackageSHA256':sha(package),'upstreamCatalogSHA256':sha(cat),'changesSince1_1_2':diff,'scopedVerifierSourceSHA256':sha(vp),'scopedVerifierOnlyModification':'Final report write destination redirected to independent-review/desolace_routes-review-raw.json; all validation logic unchanged','scopedVerifierReceiptSHA256':sha(O/'desolace_routes-review-raw.json'),'sourceRecords':records,'linkedIdentities':source_links,'secondaryUnavailable':secondary_absent,'all50CurrentLevelsMatchInstalled':True,'authorSemanticPositiveContracts':52,'authorSemanticNegativeControls':12,'independentAdditionalNegatives':independent,'maintainedTermCount':len(maint),'pronunciations':{'total':len(pron),'matchedExisting':len(set(pron)&set(maint)),'newNativePending':{t:v for t,v in pron.items() if t not in maint}},'inputsSHA256':{n:sha(W/n) for n in ['selection.json','metadata.json','current-primary-own-id-metadata.json','metadata-reference.json','upstream-reference.json','source-evidence-dispositions.json','maintained-pronunciations.json','maintained-identity-screen.json']},'notes':'Machine source/provenance/structure tests supplement actual independent bilingual reading; not native, live or hardware verification.'}
save(O/'desolace_routes-review-checks.json',out);print(json.dumps({'result':'PASS','reviewChecksSHA256':sha(O/'desolace_routes-review-checks.json'),'frozenFiles':len(before),'scopedFields':87,'semanticPositive':52,'semanticNegative':12,'independentNegative':len(independent),'sourceRecords':len(records)}))