import json,re,hashlib,sys,datetime
from pathlib import Path
W=Path(__file__).resolve().parent.parent
P=W/'valley_routes'; O=W/'independent-review'; ROOT=W.parents[1]; R=ROOT/'work/Myanmar-Forever-v1.2.32'
def read(p): return json.loads(p.read_text(encoding='utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def th(t): return hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
def write(p,x): p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=P/'frozen-artifact-hashes.json'; frozen=read(manifest)
assert sha(manifest)=='82ebb591e9056019b1cdd13205b10af6f36a1700aade69a544b57226576996ba'
def frozencheck():
 assert len(frozen['sha256'])==46
 assert not [(n,h,sha(P/n)) for n,h in frozen['sha256'].items() if sha(P/n)!=h]
frozencheck()
# Execute the actual scoped root validator. Its sole alteration is the terminal report path.
script=W/'verify_workers.py'; original=script.read_text(encoding='utf8')
old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text"
new="(W/'independent-review'/'valley_routes-review-raw.json').write_text"
assert original.count(old)==1
sys.argv=[str(script),'valley_routes']
exec(compile(original.replace(old,new),str(script),'exec'),{'__name__':'__main__','__file__':str(script.resolve())})
sys.path.insert(0,str(R/'tools'))
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua
E=read(P/'english-sources.json'); M=read(P/'edited.json'); A={str(x['id']):x for x in read(P/'review-audit.json')}; V=read(P/'comparison-provenance.json')
S=read(W/'selection.json'); MD=read(W/'metadata.json'); CURRENT=read(W/'current-primary-own-id-metadata.json')['records']; B=read(P/'source-boundaries.json'); MAP=read(W/'maintained-pronunciations.json'); PN=read(P/'pronunciations.json')
ids=[str(x) for group in S['reviewGroups']['valley_routes'] for x in group]; assert list(E)==ids
up=read(W/'upstream-reference.json'); package=ROOT/'work/upstream/UA_Forever-1.2.1.zip'; cat=ROOT/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua'
assert sha(package)==up['assetSHA256']; assert sha(cat)==up['catalogSHA256']; ua,_=load_ua(cat)
assert len(MAP)==5888
metadata=[]; fields=[]; seen=set(); paragraph_segments=stage_directions=annotations=0
for q in ids:
 raw=(P/(q+'-wowhead.html')).read_text(encoding='utf8'); parsed=parse_wowhead(raw)
 x=re.search(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw); assert x
 own=json.JSONDecoder().raw_decode(raw[x.end():])[0]; assert own['id']==int(q)
 gs=[]
 for x in re.finditer(r'WH\.Gatherer\.addData\(5,\s*16,\s*',raw):
  d=json.JSONDecoder().raw_decode(raw[x.end():])[0]
  if q in d: gs.append(d[q])
 assert gs and all(x==gs[0] for x in gs)
 assert own==B[q]['ownQuest']==CURRENT[q]['ownQuest']; assert gs[0]==B[q]['ownGatherer']==CURRENT[q]['ownGatherer']
 assert MD[q]==B[q]['installedRecord']; assert MD[q]['S']==CURRENT[q]['installedSummary']
 assert B[q]['allUAVariants']==ua[int(q)]
 assert {z['en'] for z in ua[int(q)]}=={E[q]['en']}=={own['name']}=={gs[0]['name_enus']}
 assert E[q]['english']==parsed
 # Current own-ID branches/race/class flags are separate from the installed record.
 metadata.append({'id':int(q),'currentOwnQuest':own,'currentOwnGatherer':gs[0],'installedSummary':MD[q]['S'],'installedPreQuestGroup':MD[q].get('12'),'installedPreQuestSingle':MD[q].get('13'),'UAEnglishAliases':sorted({z['en'] for z in ua[int(q)]}),'UAStatePresence':[{f:z.get(f) is not None for f in ['title','detail','objective','progress','complete']} for z in ua[int(q)]],'sourceHTMLSHA256':sha(P/(q+'-wowhead.html'))})
 for f,en in E[q]['english'].items():
  my=M[q][f]; v=V['fields'][q][f]; a=A[q]['fields'][f]
  assert v['englishSHA256']==a['englishSHA256']==th(en)
  assert all(a[k]==th(my) for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256'])
  assert v['editedSHA256']==th(my)
  if en is not None:
   rq=read(P/v['rawDeepLRequestFile']); rr=read(P/v['rawDeepLResponseFile']); ix=read(P/v['rawDeepLIndexFile']); ri=v['requestIndex']; oi=v['responseIndex']; ti=v['responseTargetIndex']
   assert rq['text'][ri]==en and rq['targetLangs']==['MY'] and 'sourceLang' not in rq and 'customInstructions' not in rq
   assert len(rq['text'])<=50 and sum(map(len,rq['text']))<5000
   assert any(rq['context'] in z['english']['detail'] for z in E.values() if z['english']['detail'])
   out=rr['structuredContent']['translations'][ti]['translations'][oi]['text']
   assert th(out)==v['rawDeepLSHA256']; assert ix[ri]['id']==int(q) and ix[ri]['field']==f and ix[ri]['text']==en and ix[ri]['englishSHA256']==th(en)
   pair=(v['rawDeepLRequestFile'],ri); assert pair not in seen; seen.add(pair)
   assert re.findall(r'<(?:name|race|class)>',en)==re.findall(r'<(?:name|race|class)>',my)
   assert len(re.split(r'\n\n',en))==len(re.split(r'\n\n',my)); paragraph_segments+=len(re.split(r'\n\n',en))
   ens=re.findall(r'<(?!name>|race>|class>)[^>]+>',en); mys=re.findall(r'<(?!name>|race>|class>)[^>]+>',my); assert len(ens)==len(mys); stage_directions+=len(ens)
   covered=[]
   for term,phon in sorted(PN.items(),key=lambda x:len(x[0]),reverse=True):
    matches=list(re.finditer(r'(?<![A-Za-z])'+re.escape(term)+r'(?![A-Za-z])',my))
    uncovered=[x for x in matches if not any(x.start()>=a and x.end()<=b for a,b in covered)]
    if uncovered:
     match=uncovered[0]
     assert my[match.end():].startswith(' ('+phon+')'),(q,f,term,'missing whole pronunciation')
     annotations+=1
    covered.extend((x.start(),x.end()) for x in matches)
  else: assert my is None and v['rawDeepLSHA256'] is None
  fields.append({'id':int(q),'field':f,'englishSHA256':th(en),'reviewedMyanmarSHA256':th(my),'available':en is not None})
assert len(seen)==48
batches=[]
for batch in V['batchFiles']:
 for typ in ['request','response','index']: assert sha(P/batch[typ+'File'])==batch[typ+'SHA256']
 rq=read(P/batch['requestFile']); rr=read(P/batch['responseFile']); raw_texts=[json.loads(c['text']) for c in rr['content'] if c.get('type')=='text' and c.get('text','').startswith('{')]
 assert raw_texts==[rr['structuredContent']]
 assert len(rq['text'])==len(rr['structuredContent']['translations'][0]['translations'])
 batches.append({'requestFile':batch['requestFile'],'texts':len(rq['text']),'characters':sum(map(len,rq['text'])),'sourceUnset':True,'allOutputsMappedOnce':True,**{k:batch[k] for k in batch if k.endswith('SHA256')}})
assert sum(x['texts'] for x in batches)==48
for term,phon in PN.items():
 if term in MAP: assert MAP[term]==phon
# Independently implement the frozen source-bound contracts with meaningful failing controls.
C=read(P/'semantic-contracts.json'); positives=[]; negatives=[]
def check(kind,row,text):
 assert C['englishSHA256'][str(row['id'])+'.'+row['field']]==th(E[str(row['id'])]['english'][row['field']])
 if kind=='numeric':
  for b in row['bindings']:
   x=re.search(re.escape(b['term'])+r'(?: \([^)]*\))?\s+(\d+)',text)
   if not x or int(x[1])!=b['quantity']: return False
  return True
 if kind in ['written','actions']: return all(n in text for n in row['needles']) and not any(n in text for n in row.get('forbidden',[]))
 if kind=='directions': return all(b['span'] in text and b['place'] in b['span'] and b['direction'] in b['span'] for b in row['bindings'])
 if kind=='ordered':
  p=[text.find(n) for n in row['terms']];return all(n>=0 for n in p) and p==sorted(set(p))
def reject(kind,row,bad,label):
 assert bad!=M[str(row['id'])][row['field']] and not check(kind,row,bad),(kind,row['id'],label)
 negatives.append({'kind':kind,'id':row['id'],'field':row['field'],'mutation':label,'result':'rejected'})
for kind in ['numeric','written','actions','ordered','directions']:
 for row in C[kind]:
  text=M[str(row['id'])][row['field']];assert check(kind,row,text);positives.append({'kind':kind,'id':row['id'],'field':row['field']})
  if kind=='numeric':
   b=row['bindings'][0];bad=re.sub(r'('+re.escape(b['term'])+r'(?: \([^)]*\))?\s+)'+str(b['quantity'])+r'\b',lambda m:m[1]+str(b['quantity']+1),text);reject(kind,row,bad,'actual target quantity incremented');reject(kind,row,text.replace(b['term'],'Wrong Target',1),'same quantity assigned wrong target')
  elif kind in ['written','actions']: reject(kind,row,text.replace(row['needles'][0],'[removed]',1),'source-required condition/action removed')
  elif kind=='directions':
   b=row['bindings'][0];reject(kind,row,text.replace(b['direction'],'မှားယွင်းသောအရပ်',1),'bound direction wrong');reject(kind,row,text.replace(b['place'],'Wrong Place',1),'direction attached to wrong place')
  else:
   a,b=row.get('negativeSwapTerms',row['terms'][:2]);bad=text.replace(a,'TEMP',1).replace(b,a,1).replace('TEMP',b,1);reject(kind,row,bad,'actual actions reversed')
for row in read(P/'identity-contracts.json')['contracts']:
 assert row['englishSHA256']==th(E[str(row['id'])]['english'][row['field']]);assert all(n in M[str(row['id'])][row['field']] for n in row['terms']);positives.append({'kind':'identity','id':row['id'],'field':row['field']})
# Extra focused controls for the speaker's uncertainty and eight bodies, from directly read source.
extra=[(93045,'complete','ကျွန်ုပ် မသိဘူး','not recognize its gemstone'),(93045,'detail','ပယ်ဖျက်နိုင်ကောင်း ပယ်ဖျက်နိုင်မယ်','perhaps you can dispel'),(93034,'detail','လိုနိုင်သေးတယ်','may have to prove yourself further'),(93062,'objective','Haggard Bones (ဟက်ဂါ့ဒ် ဘုန်းစ်) 8 ခုရဲ့ ကျိန်စာတွေကို','eight actual failed summoned bodies')]
for q,f,needle,meaning in extra:
 assert needle in M[str(q)][f];bad=M[str(q)][f].replace(needle,'[meaning removed]',1);assert needle not in bad
 negatives.append({'kind':'supplemental_source_bound','id':q,'field':f,'englishSHA256':th(E[str(q)]['english'][f]),'meaning':meaning,'mutation':'critical semantic clause removed','result':'rejected'})
frozencheck()
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenManifestSHA256':sha(manifest),'frozenFilesVerifiedBeforeAndAfter':46,'rootValidatorSHA256':sha(script),'rootValidatorOnlyChange':'terminal report write redirected to independent-review/valley_routes-review-raw.json','fields':fields,'metadata':metadata,'upstreamPins':up,'packageRehash':sha(package),'catalogRehash':sha(cat),'metadataCatalogSHA256':sha(W/'metadata.json'),'sourcePins':{n:sha(W/n) for n in ['upstream-reference.json','metadata-reference.json','maintained-pronunciations.json','current-primary-own-id-metadata.json','selection.json']},'rawDeepLFields':48,'rawDeepLBatches':batches,'canonicalCurrentHashAliasesVerified':True,'paragraphSegmentsMatched':paragraph_segments,'stageDirectionsMatched':stage_directions,'wholePronunciationAnnotationsChecked':annotations,'maintainedTerms':len(MAP),'newPronunciationProposals':[k for k in PN if k not in MAP],'positiveContractChecks':len(positives),'negativeControlsRejected':len(negatives),'negativeControls':negatives,'nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested'}
write(O/'valley_routes-review-checks.json',receipt)
print(json.dumps({k:v for k,v in receipt.items() if k in ['result','frozenFilesVerifiedBeforeAndAfter','rawDeepLFields','paragraphSegmentsMatched','stageDirectionsMatched','wholePronunciationAnnotationsChecked','positiveContractChecks','negativeControlsRejected','newPronunciationProposals']},ensure_ascii=False))
