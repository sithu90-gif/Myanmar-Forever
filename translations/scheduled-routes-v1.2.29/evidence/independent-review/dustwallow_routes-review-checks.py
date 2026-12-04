import copy,datetime,hashlib,json,re,sys
from pathlib import Path
W=Path(__file__).resolve().parent.parent;P=W/'dustwallow_routes';R=W.parent/'Myanmar-Forever-v1.2.29'
read=lambda x:json.loads(x.read_text(encoding='utf-8-sig'))
sha=lambda x:hashlib.sha256(x.read_bytes()).hexdigest()
ts=lambda x:hashlib.sha256(x.encode()).hexdigest() if x is not None else None
manifest=read(P/'frozen-artifact-hashes.json');before={n:sha(P/n) for n in manifest['sha256']};assert before==manifest['sha256']
E=read(P/'english-sources.json');M=read(P/'edited.json');B=read(P/'source-boundaries.json');A={str(q['id']):q for q in read(P/'review-audit.json')};SEL=read(W/'selection.json');META=read(W/'metadata.json');CUR=read(W/'current-primary-own-id-metadata.json')['records'];PROV=read(P/'comparison-provenance.json');MA=read(W/'maintained-pronunciations.json')
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
assert not lint(M,read(P/'pronunciations.json'),read(P/'annotation-exceptions.json'))
ua,_=load_ua(W.parent/'upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua');old,_=load_ua(W.parent/'upstream/1.1.2/UA_Forever/entries/forever/cliend_db/quests.lua')
source=[]
for q,v in E.items():
 raw=(P/(q+'-wowhead.html')).read_text(encoding='utf-8');own=json.loads(re.search(r'\$\.extend\(g_quests\['+q+r'\],\s*(\{.*?\})\);',raw,re.S)[1]);gatherers=[]
 for match in re.finditer(r'WH\.Gatherer\.addData\(5,\s*16,\s*(\{.*?\})\);',raw,re.S):
  record=json.loads(match[1]);
  if q in record:gatherers.append(record[q])
 assert own==CUR[q]['ownQuest']==B[q]['ownQuestMetadata']
 assert gatherers and all(g==CUR[q]['ownGatherer'] for g in gatherers)
 assert len(gatherers)==len(B[q]['ownGathererRecords'])
 assert all(all(g[k]==x for k,x in stored.items()) for g,stored in zip(gatherers,B[q]['ownGathererRecords']))
 assert own['side']==(1 if int(q) in SEL['reviewGroups']['dustwallow_routes'][0] else 2) and own['reqlevel']==30
 assert all(g['reqclass']==g['reqrace']==0 for g in gatherers)
 assert META[q]==B[q]['installedRecord'] and META[q]['S']==B[q]['installedMetadata']
 assert ua[int(q)]==B[q]['uaVariants']==next(a['uaVariants'] for a in SEL['groups']['dustwallow_routes'] if a['id']==int(q))
 assert ua[int(q)]==old[int(q)]
 rawclean=re.sub(r'<script\b[^>]*>.*?</script>','',raw,flags=re.S|re.I)
 objectivechunk=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>\s*(.*?)(?:<h2|<div class="pad")',rawclean,re.S)[1]
 assert objectivechunk==B[q]['objectiveBoundaryHTML']
 assert [clean(t) for t in re.findall(r'<table\b[^>]*>.*?</table>',objectivechunk,re.S)]==B[q]['objectiveTables']
 for src in ['wowhead','sixty']:
  h=(P/(q+'-'+src+'.html')).read_text(encoding='utf-8')
  if src=='wowhead':parsed=parse_wowhead(h)
  else:
   patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'};patterns.update({f:rf'<h2>{head}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,head in [('detail','Description'),('progress','Progress'),('complete','Completion')]});parsed={f:clean(x[1]) if (x:=re.search(pat,h,re.S)) else None for f,pat in patterns.items()}
  assert parsed==v['references'][src]['english'] and sha(P/(q+'-'+src+'.html'))==v['references'][src]['sha256']
 for f,en in v['english'].items():
  my=M[q][f];ev=A[q]['fields'][f];assert ev['englishSHA256']==ts(en)
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert ev[key]==ts(my)
  assert B[q]['fieldStateParagraphs'][f]==(en.split('\n\n') if en else None)
  if my:assert len(my.split('\n\n'))==len(en.split('\n\n')) and re.findall(r'<[^>]+>',my)==re.findall(r'<[^>]+>',en)
 b.validate_fields(q,M[q],v,A[q],set())
 source.append({'id':int(q),'ownQuest':own,'gathererCount':len(gatherers),'installedPreQuestGroup':META[q].get('12',[]),'installedPreQuestSingle':META[q].get('13',[]),'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'allFiveSlotsChecked':True})
assert META['1276']['12']==[1273,1323]
assert parse_wowhead((P/'1301-wowhead.html').read_text(encoding='utf-8'))['objective']=='This quest is no longer available within the game.' and '1301' not in M
# Source-bound independent semantic facts, in addition to executing all author's contracts.
scope={'__file__':str(P/'check_semantics.py')};prefix=(P/'check_semantics.py').read_text(encoding='utf-8').split('assert not validate(M),validate(M)')[0];exec(compile(prefix,str(P/'check_semantics.py'),'exec'),scope)
author_validate=scope['validate']
facts=[(1302,'detail','ကျွန်တော့်ညီအစ်ကို James','Source brother has no younger/older age.'),(1253,'detail','သံဒိုင်းတစ်ချပ်','Source material is iron, not steel.'),(1251,'detail','သံဒိုင်းတစ်ချပ်','Same source material on Horde clue.'),(1268,'complete','ပိုင်ရှင်ရဲ့ မိန်းမနဲ့ ကလေးပါ အသတ်ခံခဲ့ရတယ်','Woman/pup humanoid family, corroborated UA wife/child; no dog.'),(1252,'detail','Lieutenant Paval Reethe (လူတဲနန့်တ် ပါဗယ်လ် ရီးသ်)','Full embossed rank/name.'),(1269,'detail','Lieutenant Paval Reethe (လူတဲနန့်တ် ပါဗယ်လ် ရီးသ်)','Parallel Horde embossed rank/name.'),(1273,'progress','Reethe (ရီးသ်) ကို ရှာတွေ့ပြီလား။','Secondary actual labeled Progress, not duplicate offer.')]
def validate(m):
 issues=author_validate(m)
 for q,f,needle,meaning in facts:
  if needle not in (m[str(q)][f] or ''):issues.append((q,f,'independent-source-fact'))
 return issues
assert not validate(M),validate(M)
controls=[('iron-not-steel',1253,'detail','သံဒိုင်းတစ်ချပ်','သံမဏိဒိုင်းတစ်ချပ်'),('same-iron-horde',1251,'detail','သံဒိုင်းတစ်ချပ်','သံမဏိဒိုင်းတစ်ချပ်'),('brother-age',1302,'detail','ကျွန်တော့်ညီအစ်ကို James','ကျွန်တော့်ညီ James'),('family-not-dog',1268,'complete','ကလေးပါ အသတ်ခံခဲ့ရတယ်','ခွေးကလေးပါ အသတ်ခံခဲ့ရတယ်'),('rank-omission',1252,'detail','Lieutenant Paval Reethe','Paval Reethe'),('manufacture-negation',1319,'complete','ငါ့လက်ရာလည်း လုံးဝ မဟုတ်ဘူး','ငါ့လက်ရာလည်း သေချာတယ်'),('track-direction',1284,'detail','ကနေ ခွာရာတန်းတွေ ထွက်ခွာသွားတယ်','ဆီကို ခွာရာတန်းတွေ ဝင်လာတယ်'),('conditional-referral',1282,'detail','တကယ် မေးမှဖြစ်မယ်ဆိုရင်','မဖြစ်မနေ'),('tauren-uncertainty',1320,'detail','ခန့်မှန်းမိတယ်','သေချာသိတယ်'),('insignia-colors',1252,'detail','အဖြူရောင်ကြွေရည်အောက်ခံ','အနက်ရောင်ကြွေရည်အောက်ခံ'),('wrong-count',1322,'objective','6 ခု','5 ခု'),('wrong-target',1322,'objective','Acidic Venom Sacs','Darkfang spiders'),('southeast-vs-southwest',1269,'complete','အရှေ့တောင်ဘက်','အနောက်တောင်ဘက်'),('escort-order',1273,'objective','Ogron (အော့ဂရွန်) နဲ့အတူ Reethe (ရီးသ်) ကို သွားတွေ့ပြီး စကားပြောပါ။ ပြီးမှ','Krog (ခရော့ဂ်) ဆီ အရင်ပြန်ပါ။ ပြီးမှ'),('theft-suspicion',1269,'complete','သံသယရှိနေကြတယ်','သေချာသိနေကြတယ်'),('secondary-progress-duplication',1273,'progress',M['1273']['progress'],M['1273']['detail'])]
negative=[]
for label,q,f,prior,bad in controls:
 assert M[str(q)][f].count(prior)==1,(label,'mutation applicability')
 mutated=copy.deepcopy(M);mutated[str(q)][f]=mutated[str(q)][f].replace(prior,bad,1);caught=validate(mutated);assert caught,(label,'not caught');negative.append({'name':label,'id':q,'field':f,'englishSHA256':ts(E[str(q)]['english'][f]),'reviewedMyanmarSHA256':ts(M[str(q)][f]),'old':prior,'bad':bad,'caught':caught})
for cat in ['numeric','written','actions','ordered','directions']:
 for row in scope['C'].get(cat,[]):assert scope['C']['englishSHA256'][str(row['id'])+'.'+row['field']]==ts(E[str(row['id'])]['english'][row['field']])
for row in read(P/'identity-contracts.json')['contracts']:assert row['englishSHA256']==ts(E[str(row['id'])]['english'][row['field']])
assert {n:sha(P/n) for n in manifest['sha256']}==before
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'dustwallow_routes','questIDs':15,'fieldSlots':75,'sourcedFields':69,'enabledFields':69,'formalHolds':0,'unavailableSlots':6,'frozenFileCount':72,'frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'frozenBefore':before,'frozenAfter':before,'sourceRecords':source,'negativeControls':negative,'independentSemanticFacts':[{'id':q,'field':f,'needle':n,'meaning':m,'englishSHA256':ts(E[str(q)]['english'][f]),'reviewedMyanmarSHA256':ts(M[str(q)][f])} for q,f,n,m in facts],'actualAuthorContractsExecuted':True,'rawWorkerReceipt':{'file':'dustwallow_routes-review-raw.json','sha256':sha(W/'independent-review'/'dustwallow_routes-review-raw.json')},'nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
f=W/'independent-review'/'dustwallow_routes-review-checks.json';f.write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n');print(json.dumps({'result':'PASS','frozenFiles':72,'negativeControls':len(negative),'receiptSHA256':sha(f)}))
