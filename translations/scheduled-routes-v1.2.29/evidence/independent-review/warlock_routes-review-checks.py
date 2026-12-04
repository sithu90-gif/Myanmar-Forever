import json,re,sys,hashlib,datetime,copy,importlib.util
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent;P=W/'warlock_routes';ROOT=W.parent.parent;R=ROOT/'work/Myanmar-Forever-v1.2.29'
load=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
fsha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
write=lambda p,x:p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
frozen=load(P/'frozen-artifact-hashes.json')
def frozen_check():
 bad=[n for n,h in frozen['sha256'].items() if fsha(P/n)!=h];assert not bad,bad
 return {'result':'PASS','files':len(frozen['sha256']),'manifestSHA256':fsha(P/'frozen-artifact-hashes.json')}
before=frozen_check()
# Actual root validator, with all logic unchanged and its sole final write redirected.
vp=W/'verify_workers.py';src=vp.read_text(encoding='utf8');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text";assert src.count(old)==1
patched=src.replace(old,"(W/'independent-review/warlock_routes-review-raw.json').write_text")
argv=sys.argv[:];sys.argv=[str(vp),'warlock_routes'];exec(compile(patched,str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'});sys.argv=argv
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
s=load(P/'english-sources.json');e=load(P/'edited.json');audit={str(x['id']):x for x in load(P/'review-audit.json')};sel={str(x['id']):x for x in load(W/'selection.json')['groups']['warlock_routes']};bounds=load(P/'source-boundaries.json');current=load(W/'current-primary-own-id-metadata.json')['records'];metadata=load(W/'metadata.json');maintained=load(W/'maintained-pronunciations.json');pron=load(P/'pronunciations.json');c=load(P/'semantic-contracts.json');ic=load(P/'identity-contracts.json')
assert len(maintained)==5482
assert len(e)==20 and set(e)==set(sel)
sourcechecks=[];paragraphchecks=[];secondarydifferences=[]
for q in e:
 html=(P/(q+'-wowhead.html')).read_text(encoding='utf8');primary=parse_wowhead(html)
 own=re.findall(r'\$\.extend\(g_quests\['+q+r'\],\s*(\{.*?\})\);',html);assert len(own)==1
 own=json.loads(own[0]);assert own==bounds[q]['ownGQuests']==current[q]['ownQuest'];assert own['id']==int(q) and own['reqclass']==256 and own['reqlevel'] in [31,35] and own['reqlevel']<100
 assert not re.search('unused|unavailable|no longer',own['name'],re.I)
 gather=[json.loads(z)[q] for z in re.findall(r'WH.Gatherer.addData\(5,\s*16,\s*(\{.*?\})\);',html) if q in json.loads(z)];assert gather==bounds[q]['ownGathererRecords'] and gather and all(z['reqclass']==256 and z['name_enus']==own['name'] for z in gather)
 assert sel[q]['metadata']==bounds[q]['installedMetadata']==current[q]['installedSummary']==metadata[q]['S']
 assert sel[q]['installedRecord']==bounds[q]['installedRecord']==metadata[q]
 assert s[q]['upstreamVariants']==sel[q]['uaVariants'] and s[q]['en']==own['name'] and s[q]['en'] in [x['en'] for x in sel[q]['uaVariants']]
 stripped=re.sub(r'<script\b[^>]*>.*?</script>','',html,flags=re.S|re.I);end=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>',stripped,re.S).end();region=re.split(r'<h2\b',stripped[end:],maxsplit=1)[0];tables=re.findall(r'<table\b.*?</table>',region,re.S)
 assert tables==[x['rawHTML'] for x in bounds[q]['objectiveTables']]
 assert all(clean(t)==x['plainLabels'] and sha(t)==x['sha256'] for t,x in zip(tables,bounds[q]['objectiveTables']))
 refs=s[q]['references'];secondary={}
 for kind,ref in refs.items():
  if 'error' in ref:
   assert not (P/(q+'-'+kind+'.html')).exists();continue
  fp=P/(q+'-'+kind+'.html');h=fp.read_text(encoding='utf8');assert fsha(fp)==ref['sha256']
  if kind=='wowhead':rep=parse_wowhead(h)
  else:
   patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
   patterns.update({f:rf'<h2>{head}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,head in [('detail','Description'),('progress','Progress'),('complete','Completion')]})
   rep={f:clean(m[1]) or None if (m:=re.search(pat,h,re.S)) else None for f,pat in patterns.items()};secondary=rep
  assert rep==ref['english'],(q,kind,'reparse')
 if secondary:secondarydifferences.append({'id':int(q),'fieldsDifferingFromPrimary':[f for f in primary if primary[f]!=secondary[f]],'secondarySHA256':refs['sixty']['sha256']})
 for f,en in s[q]['english'].items():
  my=e[q][f];rv=audit[q]['fields'][f];assert all(rv[k]==sha(my) for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']);assert rv['englishSHA256']==sha(en)
  assert bool(en)==bool(my)
  assert re.findall(r'<[^>]+>',en or '')==re.findall(r'<[^>]+>',my or ''),(q,f,'markers')
  assert (en or '').count('\n\n')==(my or '').count('\n\n'),(q,f,'paragraphs')
  if en!=primary[f]:assert (q,f) in [('4786','progress'),('4961','progress')] and en==secondary[f] and not primary[f] and s[q]['fieldSourceOverrides'][f]['reference']=='sixty'
  paragraphchecks.append({'id':int(q),'field':f,'englishSHA256':sha(en),'reviewedMyanmarSHA256':sha(my),'paragraphs':en.count('\n\n')+1 if en else 0,'markers':re.findall(r'<[^>]+>',en or '')})
 sourcechecks.append({'id':int(q),'primarySHA256':fsha(P/(q+'-wowhead.html')),'currentLevel':own['level'],'requiredLevel':own['reqlevel'],'class':own['reqclass'],'side':own['side'],'primaryRace':own.get('reqrace',0),'installedRace':sel[q]['metadata'].get('6',0),'start':metadata[q].get('2'),'end':metadata[q].get('3'),'preQuestGroup12':metadata[q].get('12'),'preQuestSingle13':metadata[q].get('13'),'nextQuestInChainS22':metadata[q]['S'].get('22'),'tables':[clean(t) for t in tables],'fetchedSecondaryFailure':refs.get('sixty',{}).get('error')})
for term,ph in pron.items():
 if term in maintained:assert ph==maintained[term],(term,'maintained mismatch')
# Reuse pure author contract validator only; do NOT call its writing run().
spec=importlib.util.spec_from_file_location('warlock_author_semantic',P/'semantic_check.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
assert mod.validate(e,s,c,ic)
for key,h in c['englishSHA256'].items():q,f=key.split('.');assert sha(s[q]['english'][f])==h
negative=[]
def reject(q,f,old,new,label):
 assert old in e[q][f],(label,'missing valid original');z=copy.deepcopy(e);z[q][f]=z[q][f].replace(old,new)
 try:mod.validate(z,s,c,ic)
 except (AssertionError,ValueError):negative.append({'name':label,'result':'REJECTED','id':int(q),'field':f,'originalFragment':old,'mutatedFragment':new});return
 raise AssertionError('Accepted bad control '+label)
for x in ic['contracts']:
 reject(str(x['id']),x['field'],x['terms'][0],'Different Entity','wrong source identity '+str(x['id']))
for kind in ['actions','written','numeric','ordered','directions']:
 for i,x in enumerate(c[kind]):
  q=str(x['id']);f=x['field']
  if kind in ['actions','written']:old=x['needles'][0];new='ဆန့်ကျင်ဘက်အဓိပ္ပာယ်'
  elif kind=='numeric':a=x['bindings'][0];old=str(a['quantity']);new=str(int(a['quantity'])+1)
  elif kind=='ordered':old=x['terms'][0];new='Different Stage'
  else:old=x['bindings'][0]['span'];new=old.replace(x['bindings'][0]['direction'],'မြောက်ဘက်')
  reject(q,f,old,new,'contract '+kind+' '+q+'.'+f)
for q,f,old,new,label in [
 ('1796','complete','ဒီဝတ်ရုံကို နောက်ကျရင်','အနာဂတ်ဝတ်ရုံကို အရင်','reverse robe transformation'),
 ('4783','objective','Vials of Hatefury Blood','Lesser Infernal Stone','blood target replaced with stone preserving counts'),
 ('4784','detail','နှစ်ခဲ ယူလာပါ','သုံးခဲ ယူလာပါ','two coals changed to three'),
 ('4784','detail','မင်းကိုယ်တိုင် ဖန်တီးထားတဲ့ Soul Shard','အခြားသူ ဖန်တီးထားတဲ့ Soul Shard','personally created shard changed to another maker'),
 ('1799','detail','တစ်ခုကို ရွေးလိုက်ပါ','နှစ်ခုလုံးကို ရွေးလိုက်ပါ','choose one opposed path changed to both'),
 ('1799','detail','တောင်ဘက်ပိုင်း','အနောက်တောင်ဘက်ပိုင်း','English southern changed to UA southwest'),
 ('4962','detail','အကောင် သေခါနီးအချိန်မှာ ရတနာကို သုံးလိုက်ပါ','အကောင် ကျန်းမာချိန်မှာ ရတနာကို သုံးလိုက်ပါ','ruby used on healthy target'),
 ('4963','detail','ဒီမြကို ယူပါ','ဒီပတ္တမြားကို ယူပါ','emerald swapped with ruby'),
 ('4963','objective','Infus Emerald','Felhas Ruby','opposed branch item swapped'),
 ('4962','complete','နှစ်ခုလုံး ငါ့ဆီ ရလာမှ','တစ်ခုခု ငါ့ဆီ ရလာရင်','both orb and spirit changed to either'),
 ('4961','detail','မင်း အချိန်ကြာသွားရင်','မင်း မြန်မြန်လုပ်ရင်','demon returns when fast instead of delayed'),
 ('4961','objective','သတ်ပြီးမှ','မသတ်ခင်','speak before killing'),
 ('4961','detail','ငါ လွှတ်ထုတ်လိုက်တာနဲ့ နတ်ဆိုးကို မင်းသတ်ရမယ်','ငါ မလွှတ်ထုတ်ခင် နတ်ဆိုးကို မင်းသတ်ရမယ်','kill before released')]:reject(q,f,old,new,label)
after=frozen_check()
receipt={'result':'PASS','partition':'warlock_routes','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenBefore':before,'frozenAfter':after,'rawValidator':{'scriptSHA256':fsha(vp),'soleChange':'Only final report write redirected to independent-review/warlock_routes-review-raw.json','receiptSHA256':fsha(D/'warlock_routes-review-raw.json')},'sourceChecks':sourcechecks,'fieldChecks':paragraphchecks,'secondaryReparseDifferences':secondarydifferences,'positiveContracts':sum(len(c[k]) for k in ['numeric','written','actions','ordered','directions'])+len(ic['contracts']),'negativeControls':negative,'counts':{'quests':len(e),'fieldSlots':len(paragraphchecks),'enabled':sum(bool(v) for row in e.values() for v in row.values()),'unavailable':sum(v is None for row in e.values() for v in row.values()),'genuineDeepLFields':88,'frozenAuthorFiles':len(frozen['sha256'])},'maintainedTerms':len(maintained),'pending':['native Myanmar proofreading','new pronunciation approval','current live Forever verification','controller hardware verification']}
write(D/'warlock_routes-review-checks.json',receipt)
print(json.dumps({'result':'PASS','counts':receipt['counts'],'positiveContracts':receipt['positiveContracts'],'negativeControls':len(negative),'receiptSHA256':fsha(D/'warlock_routes-review-checks.json')},ensure_ascii=False))
