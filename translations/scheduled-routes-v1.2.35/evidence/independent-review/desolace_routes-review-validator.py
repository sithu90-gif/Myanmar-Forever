
import json,sys,datetime
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];W=Path(__file__).resolve().parent;R=ROOT/'work/Myanmar-Forever-v1.2.35'
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
selection=b.read(W/'selection.json')
groups=sys.argv[1:] or list(selection['groups'])
report={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partitions':{},'sourcedFields':0,'enabledFields':0}
for g in groups:
 folder=W/g;edited=b.read(folder/'edited.json');english=b.read(folder/'english-sources.json');reviews={str(x['id']):x for x in b.read(folder/'review-audit.json')};prov=b.read(folder/('comparison-provenance-corrected.json' if (folder/'comparison-provenance-corrected.json').exists() else 'comparison-provenance.json'));holds=b.read(folder/'held-fields.json')
 expected={str(q['id']) for q in selection['groups'][g]}
 rawfields=prov['fields']
 if isinstance(rawfields,list):
  mapping={}
  for item in rawfields:
   q=str(item['id']);f=item['field'];assert q in expected and f in b.FIELDS
   assert f not in mapping.setdefault(q,{})
   mapping[q][f]=item
  prov['fields']=mapping
 assert set(edited)==set(english)==set(reviews)==expected
 issues=lint(edited,b.read(folder/'pronunciations.json'),b.read(folder/'annotation-exceptions.json'));assert not issues,(g,issues)
 seen=set();n=0
 batches=prov.get('batchFiles',prov.get('batches',prov.get('batchResponses',prov.get('rawBatches',[]))))
 for batch in batches:
  for key,hashkey in [('inputFile','inputSHA256'),('requestFile','requestSHA256'),('responseFile','responseSHA256'),('indexFile','indexSHA256')]:
   if batch.get(key) and batch.get(hashkey): assert b.sha(folder/batch[key])==batch[hashkey],(g,batch[key],'Raw file changed')
  inf=batch.get('inputFile',batch.get('requestFile'))
  if inf:
   raw=b.read(folder/inf);request=raw.get('request',raw);assert sum(map(len,request['text']))<5000,(g,inf,'Request limit')
 for q in expected:
  p=folder/(q+'-wowhead.html');html=p.read_text(encoding='utf-8');primary=parse_wowhead(html);entry=english[q]
  hashes=[entry[k] for k in ['sourceSHA256','sourceHTMLSHA256'] if entry.get(k)]
  assert hashes and all(b.sha(p)==h for h in hashes),(g,q,'Primary source hash stale or missing')
  b.validate_fields(q,edited[q],entry,reviews[q],{(str(h['id']),h['field']) for h in holds})
  for f,en in entry['english'].items():
   field=prov['fields'].get(q,{}).get(f);text=edited[q][f]
   if field and field.get('batch') is not None and not any(field.get(k) for k in ['rawDeepLRequestFile','inputFile','requestFile']):
    batch=next(x for x in prov['rawBatches'] if x['batch']==field['batch'])
    field=dict(field,inputFile=batch['requestFile'],responseFile=batch['responseFile'],requestIndex=field['index'],responseIndex=field['index'])
    identity=batch['fieldIndexes'][field['index']]
    assert str(identity['id'])==q and identity['field']==f and identity['text']==en,(g,q,f,'Embedded input identity changed')
   if field is None:
    assert en is None and text is None,(g,q,f,'Missing sourced field provenance')
    field={'englishSHA256':None,'editedSHA256':None,'rawDeepLSHA256':None}
   assert field['englishSHA256']==b.text_sha(en) and field['editedSHA256']==b.text_sha(text),(g,q,f,'Provenance stale')
   if en!=primary[f]:
    alt=(entry.get('fieldSources',{}).get(f) or entry.get('fieldSourceURL',{}).get(f) or entry.get('fieldSourceOverrides',{}).get(f))
    assert alt and not primary[f] and en,(g,q,f,'Undocumented primary conflict')
    override=entry.get('fieldSourceOverrides',{}).get(f)
    if override:
     ref=entry['references'][override['reference']]
     assert ref['english'][f]==en and ref['sha256']==b.sha(folder/(q+'-sixty.html')),(g,q,f,'Secondaryoverrideproofchanged')

   if en is None:
    assert field['rawDeepLSHA256'] is None and text is None;continue
   inf=field.get('rawDeepLRequestFile',field.get('inputFile',field.get('requestFile')));outf=field.get('rawDeepLResponseFile',field.get('responseFile'))
   req=b.read(folder/inf);request=req.get('request',req)
   raw=b.read(folder/outf);raw=raw.get('structuredContent',raw)
   index=field.get('requestIndex',field.get('inputIndex'));oi=field.get('responseIndex',index);ti=field.get('responseTargetIndex',0)
   assert request['text'][index]==en,(g,q,f,'Actual input differs')
   assert request['targetLangs']==['MY'] and sum(map(len,request['text']))<5000 and len(request['text'])<=50
   assert len(raw['translations'][ti]['translations'])==len(request['text']),(g,q,f,'Response/request cardinality')
   result=raw['translations'][ti]['translations'][oi]['text'];assert b.text_sha(result)==field['rawDeepLSHA256'],(g,q,f,'Actual output hash mismatch')
   indexfile=field.get('rawDeepLIndexFile')
   ixdata=b.read(folder/indexfile) if indexfile else req.get('fields',[None]*len(request['text']))
   if isinstance(ixdata,dict):ixdata=ixdata['fields']
   ix=ixdata[index]
   if ix:
    if ix.get('text') is not None:assert ix['text']==en,(g,q,f,'Index English differs')
    if ix.get('englishSHA256') is not None:assert ix['englishSHA256']==b.text_sha(en),(g,q,f,'Index source hash differs')
    assert str(ix.get('id',ix.get('questID')))==q and ix['field']==f,(g,q,f,'Input identity changed')
   pair=(inf,index);assert pair not in seen,(g,q,f,'Duplicate provenance mapping');seen.add(pair);n+=1
 total_requests=0
 rejected=prov.get('rejectedCall',{})
 if rejected:
  failure=b.read(folder/rejected['response'])
  payload=failure.get('structuredContent',failure)
  assert 'error' in payload or failure.get('isError') or 'error' in str(failure).lower(),(g,'Rejected call not proven failed')
  assert not payload.get('translations'),(g,'Rejected call has translated outputs requiring accounting')
 for p in folder.glob('deepl-*'):
  if p.name==rejected.get('input'):continue
  if p.suffix!='.json' or not any(s in p.name for s in ['input','request']):continue
  data=b.read(p);rq=data.get('request',data) if isinstance(data,dict) else data
  if isinstance(rq,dict) and 'text' in rq:total_requests+=len(rq['text'])
 alternates=prov.get('alternateHeldFieldProposals',[])
 for a in alternates:
  q=str(a['id']);f=a['field'];assert (q,f) in {(str(h['id']),h['field']) for h in holds}
  assert edited[q][f] is None and a['sourceEnglish']!=english[q]['english'][f]
  assert b.sha(folder/a['sourceHTMLFile'])==a['sourceHTMLSHA256']
  for key in ['Request','Response','Index']:assert b.sha(folder/a['rawDeepL'+key+'File'])==a['rawDeepL'+key+'SHA256']
  req=b.read(folder/a['rawDeepLRequestFile']);req=req.get('request',req)
  raw=b.read(folder/a['rawDeepLResponseFile']);raw=raw.get('structuredContent',raw)
  ix=a['requestIndex'];oi=a['responseIndex'];ti=a['responseTargetIndex']
  assert req['text'][ix]==a['sourceEnglish'] and b.text_sha(a['sourceEnglish'])==a['englishSHA256']
  assert req['targetLangs']==['MY'] and sum(map(len,req['text']))<5000
  out=raw['translations'][ti]['translations'][oi]['text']
  assert out==a['rawDeepLProposal'] and b.text_sha(out)==a['rawDeepLSHA256']
  indexes=b.read(folder/a['rawDeepLIndexFile']);indexes=indexes.get('fields',[]) if isinstance(indexes,dict) else indexes
  identity=indexes[ix];assert str(identity.get('id',identity.get('questID')))==q and identity['field']==f
  assert identity.get('englishSHA256',b.text_sha(identity.get('text',identity.get('english'))))==a['englishSHA256']
  pair=(a['rawDeepLRequestFile'],ix);assert pair not in seen;seen.add(pair)
 assert total_requests==n+len(alternates),(g,total_requests,n,len(alternates),'Unaccounted input fields')
 assert len(edited)*5==sum(bool(v) for fields in edited.values() for v in fields.values())+sum(v is None for fields in edited.values() for v in fields.values())
 checkpoints=b.read(folder/'review-groups.json');checkpoints=checkpoints.get('groups',[]) if isinstance(checkpoints,dict) else checkpoints;assert len(checkpoints)==len(selection['reviewGroups'][g])
 # Only immutable worker JSON evidence is fingerprinted; no raw account data is involved.
 fingerprint={p.name:b.sha(p) for p in folder.glob('*.json')}
 report['partitions'][g]={'result':'PASS','questIDs':len(expected),'sourcedFields':n,'enabledFields':sum(bool(v) for fields in edited.values() for v in fields.values()),'holds':holds,'reviewGroups':len(checkpoints),'additionalActualSourceVariants':len(alternates),'allWorkerJSONSHA256':fingerprint,'checks':'Actual raw input/output/index/hash and all source/edited/review field hashes; current primary reparsed; linguistic lint and validate_fields PASS'}
 report['sourcedFields']+=n;report['enabledFields']+=report['partitions'][g]['enabledFields']
filename='raw-source-proof-audit.json' if len(groups)==3 else 'raw-source-proof-audit-'+groups[0]+'.json'
(W/'independent-review/desolace_routes-review-raw.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({k:v for k,v in report.items() if k!='partitions'},ensure_ascii=False))
