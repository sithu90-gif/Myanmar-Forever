"""Independent future-batch integration probe; fixtures and proposed logic live only in memory."""
from pathlib import Path
import sys,json,hashlib,copy,inspect,datetime
from unittest.mock import patch
root=Path(r'C:/Users/edwar/Documents/Codex/2026-11-05/what-is-our-latest-wow-addon')
r=root/'work/Myanmar-Forever-v1.2.27';out=root/'work/diplomat-opening-2026-12-04/independent-review'
sys.path.insert(0,str(r/'tools'))
import build_release as b
import honorific_runtime as h
originalHashes={p:hashlib.sha256((r/p).read_bytes()).hexdigest() for p in ('tools/build_release.py','tools/test_build_release.py','tools/honorific_runtime.py','tools/honorific_tests.lua')}
manifest=b.read(r/'releases/1.2.27.json');future=copy.deepcopy(manifest);future['version']='1.2.28'
relative='translations/synthetic-future-batch-v1.2.28'
future['packs'].append(relative)
records={};sources={};audits=[];rows=[]
for qid in range(999101,999151):
 q=str(qid);en={'title':f'Synthetic future quest {qid}','detail':'Synthetic fixture detail.','objective':None,'progress':None,'complete':None}
 fields={'title':'စမ်းသပ် '+q,'detail':'စမ်းသပ်စာသား။','objective':None,'progress':None,'complete':None}
 records[q]=fields;sources[q]={'english':en};rows.append({'id':qid,'en':en['title']})
 audits.append({'id':qid,'fields':{f:{'englishSHA256':b.text_sha(en[f]),'myanmarSHA256':b.text_sha(t)} for f,t in fields.items()}})
fixtures={'pack.json':{'rows':rows,'drafts':records,'overrides':{},'pronunciations':{},'annotationExceptions':{},'heldFields':[]},'english-sources.json':sources,'review-audit.json':audits}
realRead=b.read;realSha=b.sha
folder=r/relative
encoded=lambda obj:json.dumps(obj,ensure_ascii=False,sort_keys=True).encode()
def fixtureRead(path):return copy.deepcopy(fixtures[path.name]) if path.parent==folder else realRead(path)
def fixtureSha(path):return hashlib.sha256(encoded(fixtures[path.name])).hexdigest() if path.parent==folder else realSha(path)
def exercise(name,operation,shouldPass,contains=None):
 try:
  value=operation()
  result={'case':name,'observed':'PASS','expected':'PASS' if shouldPass else 'REJECT'}
  if isinstance(value,tuple):result['questIDs']=len(value[0])
 except (AssertionError,KeyError,ValueError,TypeError) as exc:
  result={'case':name,'observed':'REJECT','expected':'PASS' if shouldPass else 'REJECT','error':str(exc)}
  assert not shouldPass,(name,str(exc))
  if contains:assert contains in str(exc),(name,str(exc))
  return result
 assert shouldPass,name+' unexpectedly accepted'
 return result
# All tests below exercise the actual corrected functions; no in-memory replacement is applied.
cases=[]
with patch.object(b,'read',side_effect=fixtureRead),patch.object(b,'sha',side_effect=fixtureSha):
 cases.append(exercise('actual corrected1.2.27 unchanged repair',lambda:b.compose(manifest),True))
 cases.append(exercise('actual corrected1.2.28 complete composer appends50 reviewed-shape records',lambda:b.compose(future),True))
 current=b.compose(manifest);actualFuture=b.compose(future)
 assert len(actualFuture[0])==2236 and len(current[0])==2186
 assert actualFuture[1][:len(current[1])]==current[1]
 assert {qid:actualFuture[0][qid] for qid in current[0]}==current[0]
 drafts,futureRows,*_=actualFuture
 def direct(mm,dd=None,rr=None):return h.validate_composition(mm,dd if dd is not None else drafts,rr if rr is not None else futureRows,b.compose)
 for version in (None,1,'1.2.26','0.6.2','1.02.28','1.2.28-beta','1.2',' 1.2.27','1.2.27 '):
  mm=copy.deepcopy(future);mm['version']=version
  cases.append(exercise('older/unstable/invalid opt-in rejected: '+str(version),lambda mm=mm:b.compose(mm),False,'Honorific capability requires'))
 for version in ('1.10.0','2.0.0'):
  mm=copy.deepcopy(future);mm['version']=version
  cases.append(exercise('numeric future version remains supported: '+version,lambda mm=mm:b.compose(mm),True))
 mm=copy.deepcopy(future);mm['version']='1.2.27'
 cases.append(exercise('exact1.2.27 retains zero-addition pack restriction',lambda:b.compose(mm),False,'Opening release may only append its repair pack'))
 altered=copy.deepcopy(current[0]);altered['7']['detail']+=' စမ်းသပ်'
 cases.append(exercise('exact1.2.27 conserves every prior field',lambda:direct(manifest,altered,current[1]),False,'Opening release changed earlier quest fields'))
 alteredRows=copy.deepcopy(current[1]);alteredRows[0]['enAliases']=['Synthetic changed alias']
 cases.append(exercise('exact1.2.27 conserves rows and aliases',lambda:direct(manifest,current[0],alteredRows),False,'Opening repair changed catalog keys/aliases'))
 altered=copy.deepcopy(current[0]);altered['999999']={'title':'စမ်းသပ်','detail':None,'objective':None,'progress':None,'complete':None}
 cases.append(exercise('exact1.2.27 rejects directly added record',lambda:direct(manifest,altered,current[1]),False,'Opening release changed earlier quest fields'))
 for mutation in ('reorder','remove_repair','remove_old'):
  mm=copy.deepcopy(future)
  if mutation=='reorder':mm['packs'][0],mm['packs'][1]=mm['packs'][1],mm['packs'][0]
  elif mutation=='remove_repair':mm['packs'].remove(h.PACK)
  else:mm['packs'].pop(0)
  cases.append(exercise('future unchanged prefix: '+mutation,lambda mm=mm:direct(mm),False,'must preserve unchanged'))
 for mutation in ('extra','case','deleted','duplicate','final'):
  altered=copy.deepcopy(drafts)
  if mutation=='extra':altered['999101']['detail']+=' <sir/madam>'
  elif mutation=='case':altered['1274']['detail']=altered['1274']['detail'].replace('<sir/madam>','<Sir/Madam>')
  elif mutation=='deleted':altered['1274']['detail']=altered['1274']['detail'].replace('<sir/madam>','')
  elif mutation=='duplicate':altered['1274']['detail']+=' <sir/madam>'
  else:altered['1274']['detail']+=' စမ်းသပ်'
  cases.append(exercise('future pinned marker/final: '+mutation,lambda altered=altered:direct(future,altered),False))
 originalHRead=h.read
 for mutation in ('english','label_hash'):
  def changedEvidence(path):
   value=originalHRead(path)
   if mutation=='english' and path==r/h.PACK/'english-sources.json':value['1274']['english']['detail']+=' changed'
   if mutation=='label_hash' and path==r/h.PACK/'honorific-labels.json':value['sir']['finalLabelSHA256']='0'*64
   return value
  with patch.object(h,'read',side_effect=changedEvidence):
   cases.append(exercise('future pinned evidence: '+mutation,lambda:direct(future),False))
 # Out-of-scope marker survives generic source and review matching, but the dedicated inventory must still reject it.
 savedFixtures=copy.deepcopy(fixtures)
 fixtures['pack.json']['drafts']['999101']['detail']+=' <sir/madam>'
 fixtures['english-sources.json']['999101']['english']['detail']+=' <sir/madam>'
 fixtures['review-audit.json'][0]['fields']['detail']={'englishSHA256':b.text_sha(fixtures['english-sources.json']['999101']['english']['detail']),'myanmarSHA256':b.text_sha(fixtures['pack.json']['drafts']['999101']['detail'])}
 fixtures['pack.json']['annotationExceptions']={'999101':{'detail':{'sir':'Synthetic marker negative fixture.','madam':'Synthetic marker negative fixture.'}}}
 cases.append(exercise('complete future composer rejects source/review-matched out-of-scope marker',lambda:b.compose(future),False,'Honorific marker must occur exactly once'))
 fixtures.clear();fixtures.update(savedFixtures)
 # Generic prior-hash protection remains active for valid later reviewed corrections.
 fixtures['pack.json']['overrides']={'7':{'detail':'စမ်းသပ်စာသား။'}}
 fixtures['english-sources.json']['7']={'english':{'title':next(row['en'] for row in futureRows if row['id']==7),'detail':'Synthetic fixture detail.'}}
 fixtures['review-audit.json'].append({'id':7,'fields':{'detail':{'englishSHA256':b.text_sha('Synthetic fixture detail.'),'myanmarSHA256':b.text_sha('စမ်းသပ်စာသား။')}}})
 cases.append(exercise('future old-field override without prior hash',lambda:b.compose(future),False,'Override requires the exact prior translation hash'))
 fixtures['pack.json']['overridePriorSHA256']={'7':{'detail':'0'*64}}
 cases.append(exercise('future old-field override incorrect prior hash',lambda:b.compose(future),False,'Override requires the exact prior translation hash'))
 fixtures['pack.json']['overridePriorSHA256']['7']['detail']=b.text_sha(drafts['7']['detail'])
 cases.append(exercise('future old-field override exact prior hash and source/review',lambda:b.compose(future),True))
 result=b.compose(future)[0];assert result['7']['detail']=='စမ်းသပ်စာသား။' and len(result)==2236
# Confirm feature-off paths stay exact byte no-ops for historical manifests.
prior=b.read(r/'releases/1.2.26.json')
for relative,transform in [('QuestBridge.lua',h.patched_bridge_source),('TermIntroductions.lua',h.patched_term_source),('BuildSource/build.py',h.patched_builder_source)]:
 original=(b.BASE/relative).read_bytes();assert transform(original,prior)==original
for p,expected in originalHashes.items():assert hashlib.sha256((r/p).read_bytes()).hexdigest()==expected,p
result={'result':'PASS','reviewType':'Independent affected forward-compatibility review of actual corrected code','reviewedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'fixtureOnly':'Synthetic sources and review records are in memory; they are not translation or live evidence.','cases':cases,'casesCount':len(cases),'futureSyntheticQuestIDs':2236,'newSyntheticRecords':50,'sourceSHA256':originalHashes,'resolvedFinding':'P1 in historical code-review-forward-compatibility.json: the actual corrected composer now permits the next reviewed batch and exact-prior-hash corrections without relaxing exact1.2.27 or marker/source/prefix/label guards.'}
path=out/'code-review-final-forward-compatibility.json';path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'result':result['result'],'casesCount':len(cases),'futureSyntheticQuestIDs':2236,'path':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2))
