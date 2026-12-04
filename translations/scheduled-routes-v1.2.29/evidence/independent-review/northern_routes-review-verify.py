import json,sys,re,hashlib,datetime,runpy,copy
from pathlib import Path
W=Path(__file__).resolve().parents[1];P=W/'northern_routes';R=W.parent/'Myanmar-Forever-v1.2.29';O=Path(__file__).resolve().parent
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsh=lambda s:hashlib.sha256(s.encode()).hexdigest() if s is not None else None
manifest=rd(P/'frozen-artifact-hashes.json')
def frozen():
 assert sha(P/'frozen-artifact-hashes.json')=='d5b301bb808f3062428025d1a2b4be9d27a6733cb28399431d90dfc8cde5bb6d'
 assert all(sha(P/f)==h for f,h in manifest['sha256'].items())
frozen()
original=Path.write_text
expected=(P/'raw-source-proof-audit-northern_routes.json').resolve()
def redirect(self,data,*a,**kw):
 assert self.resolve()==expected,('unexpected write',str(self))
 return original(O/'northern_routes-review-raw.json',data,*a,**kw)
Path.write_text=redirect
try:
 sys.argv=[str(W/'verify_workers.py'),'northern_routes']
 runpy.run_path(str(W/'verify_workers.py'),run_name='__main__')
finally:Path.write_text=original
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
E=rd(P/'english-sources.json');D=rd(P/'edited.json');A={str(x['id']):x for x in rd(P/'review-audit.json')};V=rd(P/'comparison-provenance.json');S=rd(W/'selection.json');M=rd(W/'metadata.json');B=rd(P/'source-boundaries.json');CM=rd(W/'current-primary-own-id-metadata.json')['records']
ids=[str(x['id']) for x in S['groups']['northern_routes']];FS=['title','detail','objective','progress','complete'];rows=[];boundaries=[];discrepancies=[];seen=set()
for q in ids:
 h=(P/(q+'-wowhead.html')).read_text(encoding='utf8');primary=parse_wowhead(h);assert primary==E[q]['english']
 own=json.loads(re.search(r'\$\.extend\(g_quests\['+q+r'\],\s*(\{.*?\})\);',h)[1]);assert own==B[q]['primaryOwnIDMetadata']==CM[q]['ownQuest']
 gather=[]
 for match in re.finditer(r'WH.Gatherer.addData\(5,\s*16,\s*(\{[^\n]*\})\);',h):
  g=json.loads(match[1]);
  if q in g:gather.append(g[q])
 assert gather and gather==B[q]['allGathererOwnIDRecords']
 for g in gather:assert g['name_enus']==primary['title'] and g['_side']==own['side'] and g['reqclass']==g['reqrace']==0
 assert own['id']==int(q) and own['reqlevel']<100
 assert own['name']==M[q]['S']['1'] and own['level']==M[q]['S']['5'] and own['reqlevel']==M[q]['S']['4']
 assert all(x['en']==primary['title'] for x in next(x for x in S['groups']['northern_routes'] if str(x['id'])==q)['uaVariants'])
 for name,ref in E[q]['references'].items():
  if 'error' in ref:
   assert not (P/(q+'-'+name+'.html')).exists();continue
  p=P/(q+'-'+name+'.html');assert sha(p)==ref['sha256'];raw=p.read_text(encoding='utf8')
  if name=='sixty':
   pat={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
   pat.update({f:rf'<h2>{label}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,label in [('detail','Description'),('progress','Progress'),('complete','Completion')]})
   parsed={f:(clean(m[1]) or None) if (m:=re.search(pat[f],raw,re.S)) else None for f in FS}
  else:parsed=parse_wowhead(raw)
  assert parsed==ref['english'],(q,name,'secondary reparse differs')
 for f in FS:
  en=primary[f];my=D[q][f];a=A[q]['fields'][f];v=V['fields'][q][f]
  assert a['englishSHA256']==v['englishSHA256']==tsh(en)
  for key in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[key]==tsh(my)
  assert v['editedSHA256']==tsh(my)
  assert (en is None)==(my is None)
  if en is None:
   assert not re.search(r'lknlksndgg-'+('completion' if f=='complete' else f),h);rows.append({'id':int(q),'field':f,'sourceState':'unavailable','englishSHA256':None,'myanmarSHA256':None});continue
  assert re.findall(r'<(?:name|class|race|priest/priestess)>',en)==re.findall(r'<(?:name|class|race|priest/priestess)>',my)
  assert len(re.split(r'\n\s*\n',en))==len(re.split(r'\n\s*\n',my))
  assert len(re.findall(r'<(?!name>|class>|race>)[^>]+>',en))==len(re.findall(r'<(?!name>|class>|race>)[^>]+>',my))
  req=rd(P/v['rawDeepLRequestFile']);req=req.get('request',req);out=rd(P/v['rawDeepLResponseFile']);out=out.get('structuredContent',out);ix=rd(P/v['rawDeepLIndexFile']);ix=ix.get('fields',ix) if isinstance(ix,dict) else ix
  i=v['requestIndex'];oi=v['responseIndex'];ti=v['responseTargetIndex'];rawmy=out['translations'][ti]['translations'][oi]['text']
  assert req['text'][i]==en and req['targetLangs']==['MY'] and len(req['text'])<=50 and sum(map(len,req['text']))<5000
  assert not req.get('sourceLang') and not req.get('customInstructions')
  assert str(ix[i]['id'])==q and ix[i]['field']==f and ix[i]['text']==en and tsh(ix[i]['text'])==tsh(en)
  assert tsh(rawmy)==v['rawDeepLSHA256'];assert (v['rawDeepLRequestFile'],i) not in seen;seen.add((v['rawDeepLRequestFile'],i))
  for label in ['Request','Response','Index']:assert sha(P/v['rawDeepL'+label+'File'])==v['rawDeepL'+label+'SHA256']
  rows.append({'id':int(q),'field':f,'sourceState':'available','englishSHA256':tsh(en),'myanmarSHA256':tsh(my),'rawDeepLSHA256':tsh(rawmy),'request':v['rawDeepLRequestFile'],'requestIndex':i,'response':v['rawDeepLResponseFile'],'responseIndex':oi,'index':v['rawDeepLIndexFile']})
 region=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>(.*?)(?=<h2[^>]*>Description)',h,re.S)[0]
 boundaries.append({'id':int(q),'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'objectiveTableText':clean(region),'links':[{'url':u,'label':clean(t)} for u,t in re.findall(r'<a [^>]*href="([^"]+)"[^>]*>(.*?)</a>',region,re.S)],'ownQuest':own,'ownGatherer':gather,'installedObjective':M[q].get('8'),'primaryObjective':primary['objective']})
 if M[q].get('8') and M[q]['8'][0]!=primary['objective']:discrepancies.append({'id':int(q),'field':'objective','installed':M[q]['8'][0],'primary':primary['objective']})
assert len(rows)==75 and len(seen)==72 and sum(len(rd(P/b['requestFile'])['text']) for b in V['batchFiles'])==72
# Execute exact author semantic logic independently; redirect only its final receipt write.
ns=runpy.run_path(str(P/'check_semantics.py'),run_name='independent_import')
expected=(P/'semantic-check-receipt.json').resolve()
def redirect_sem(self,data,*a,**kw):
 assert self.resolve()==expected,('unexpected semantic write',str(self))
 return original(O/'northern_routes-review-semantic-author-logic.json',data,*a,**kw)
Path.write_text=redirect_sem
try:ns['run']()
finally:Path.write_text=original
# Independent source-bound assertions and meaningful mutations, separate from author logic.
def guards(d):
 for q,terms in [('691',[('Witherbark Tusks',10),('Witherbark Medicine Pouches',4)]),('678',[('Boulderfist Brutes',10),('Boulderfist Magi',4)]),('679',[('Boulderfist Shaman',15),('Boulderfist Lords',10)]),('701',[('Raptor Hearts',12)]),('97539',[('Surgical Spidersilk',12)])]:
  for term,n in terms:assert re.search(re.escape(term)+r'\s*\([^)]*\)\s*'+str(n)+r'\b',d[q]['objective'])
 assert "Sealed Letter to Archmage Malin (စီးလ်ဒ် လက်တာ တူ အာ့ခ်မေ့ဂျ် မာလင်)" in d['697']['objective'] and 'ရှိ Archmage Malin (' in d['697']['objective']
 assert 'သုတေသနသာ မှန်မယ်ဆိုရင်' in d['691']['progress'] and 'တိုက်မကြည့်မချင်း မသိနိုင်ပါဘူး' in d['691']['progress'] and '<Kryten' not in d['691']['progress']
 assert 'လောလောဆယ်တော့' in d['847']['detail'] and 'ငါ လက်ခံယုံကြည်လာအောင်' in d['847']['detail']
 assert 'မသွားခင် Skuerto' in d['695']['detail']
 assert d['697']['complete'].index('စာကိုဖွင့်လိုက်ပြီး')<d['697']['complete'].index('သင် လုပ်နိုင်ခဲ့ပြီ')<d['697']['complete'].index('ကျေးဇူးတင်ပါတယ်')
 return True
guards(D);negative=[]
for label,q,f,old,new in [('same-total679','679','objective','15 ကောင်နဲ့ Boulderfist Lords (ဘိုးလ်ဒါဖစ်စ်တ် လော့ဒ်ဇ်) 10 ကောင်','10 ကောင်နဲ့ Boulderfist Lords (ဘိုးလ်ဒါဖစ်စ်တ် လော့ဒ်ဇ်) 15 ကောင်'),('whole-item4533','697','objective','Sealed Letter to Archmage Malin','Sealed Letter'),('research-uncertainty-lost','691','progress','သုတေသနသာ မှန်မယ်ဆိုရင်','သုတေသနက သေချာပေါက် မှန်လို့'),('random-knife-certainty','691','progress','တိုက်မကြည့်မချင်း မသိနိုင်ပါဘူး','တိုက်စရာမလိုဘဲ သိနိုင်ပါတယ်'),('847-permanent-conversion','847','detail','လောလောဆယ်တော့','အမြဲတမ်းအတွက်'),('695-before-leaving-order','695','detail','မသွားခင် Skuerto','ပြန်လာပြီးမှ Skuerto')]:
 t=copy.deepcopy(D);assert old in t[q][f];t[q][f]=t[q][f].replace(old,new,1)
 try:guards(t)
 except AssertionError:negative.append({'name':label,'result':'REJECTED'})
 else:raise AssertionError((label,'bad mutation accepted'))
frozen()
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'frozenFilesBeforeAndAfter':len(manifest['sha256']),'fields':rows,'sourceBoundariesAndOwnMetadata':boundaries,'installedObjectiveDiscrepancies':discrepancies,'independentMeaningfulNegatives':negative,'nativeMyanmarProofreading':'pending','newPronunciationReview':'pending native review','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
original(O/'northern_routes-review-integrity.json',json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':'PASS','slots':len(rows),'rawFields':len(seen),'independentNegatives':len(negative),'frozenFiles':68,'installedObjectiveDiscrepancies':discrepancies},ensure_ascii=False))
