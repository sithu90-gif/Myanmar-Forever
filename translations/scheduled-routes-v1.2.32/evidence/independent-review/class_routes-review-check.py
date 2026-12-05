import json,re,sys,hashlib,copy,datetime
from pathlib import Path
W=Path(__file__).resolve().parent.parent;P=W/'class_routes';R=W.parent/'Myanmar-Forever-v1.2.32';O=Path(__file__).resolve().parent
L=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda v:None if v is None else hashlib.sha256(v.encode()).hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
manifest=L(P/'frozen-artifact-hashes.json');assert sha(P/'frozen-artifact-hashes.json')=='e5d143a890a63626bd7de835557536a0f3f98dd4d5c8cf812b1b8de32b41eb5a'
def frozen():
 bad=[n for n,h in manifest['sha256'].items() if sha(P/n)!=h];assert not bad,bad
 return {'result':'PASS','files':len(manifest['sha256']),'manifestSHA256':sha(P/'frozen-artifact-hashes.json')}
before=frozen();sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
s=L(W/'selection.json');en=L(P/'english-sources.json');my=L(P/'edited.json');audit={str(x['id']):x for x in L(P/'review-audit.json')};prov=L(P/'comparison-provenance.json');meta=L(W/'metadata.json');summary=L(W/'summary-metadata.json');rr=L(W/'current-primary-own-id-metadata.json')['records'];rr={str(x['ownQuest']['id']):x for x in rr.values()} if isinstance(rr,dict) else {str(x['ownQuest']['id']):x for x in rr}
inspection=L(P/'source-inspection.json');sanity=L(P/'source-sanity.json');bound=L(P/'source-boundaries.json');selection={str(x['id']):x for x in s['groups']['class_routes']};pn=L(P/'pronunciations.json');maint=L(W/'maintained-pronunciations.json');assert all(pn[k]==v for k,v in maint.items())
assert sha(W/'metadata.json')==L(W/'metadata-reference.json')['decodedCatalogSHA256'];assert sha(W/'summary-metadata.json')==L(W/'metadata-reference.json')['summaryMetadataSHA256']
results=[];rawrows=[];dec=json.JSONDecoder();count=0
for q in en:
 html=(P/(q+'-wowhead.html')).read_text(encoding='utf-8');primary=parse_wowhead(html);own=[dec.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',html)]
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',html):
  table=dec.raw_decode(html[m.end():])[0]
  if q in table:gathers.append(table[q])
 assert own and gathers and all(x==own[0] for x in own) and all(x==gathers[0] for x in gathers)
 assert own[0]==inspection[q]['ownQuest']==sanity[q]['ownQuest']==rr[q]['ownQuest'];assert gathers[0]==inspection[q]['ownGatherer']==sanity[q]['ownGatherer']==rr[q]['ownGatherer'];assert meta[q]==selection[q]['installedRecord']==inspection[q]['installed'];assert summary[q]==sanity[q]['installedSummary']==rr[q]['installedSummary']
 assert not re.search(r'This quest is (?:no longer|not) available|This quest was removed|<NYI>|REUSE ME|\bUnused\b',clean(html),re.I)
 assert en[q]['english']=={f:primary[f] for f in ['title','detail','objective','progress','complete']};assert en[q]['sourceHTMLSHA256']==sha(P/(q+'-wowhead.html'))
 tables=[clean(x) for x in re.findall(r'<table\b.*?</table>',html,re.S)];links=[{'type':x[0],'id':int(x[1]),'label':clean(x[2])} for x in re.findall(r'<a[^>]*href="/(?:forever/)?(npc|item|spell|object|quest|faction|zone)[=/](\d+)[^"]*"[^>]*>(.*?)</a>',html,re.S)]
 assert tables==inspection[q]['tables'] and links==inspection[q]['links'];assert selection[q]['uaVariants']==inspection[q]['uaVariants'];assert set(x['en'] for x in selection[q]['uaVariants'])==set(sanity[q]['UAEnglishAliases'])
 for f,t in en[q]['english'].items():
  a=audit[q]['fields'][f];m=my[q][f];p=prov['fields'][q][f]
  assert a['englishSHA256']==p['englishSHA256']==ts(t)
  assert a['myanmarSHA256']==a['editedSHA256']==a['finalEditedSHA256']==p['editedSHA256']==ts(m)
  assert bound[q]['states'][f]['englishSHA256']==ts(t)
  if m:
   assert len(t.split('\n\n'))==len(m.split('\n\n')),(q,f,'paragraphs')
   assert re.findall(r'<(?:name|race|class)>',t)==re.findall(r'<(?:name|race|class)>',m),(q,f,'tokens')
   assert t.count('<')==m.count('<') and t.count('>')==m.count('>'),(q,f,'stages')
  if t is not None:
   rq=L(P/p['rawDeepLRequestFile']);rq=rq.get('request',rq);out=L(P/p['rawDeepLResponseFile']);out=out.get('structuredContent',out);ix=L(P/p['rawDeepLIndexFile']);ix=ix.get('fields',[]) if isinstance(ix,dict) else ix;i=p['requestIndex'];j=p['responseIndex'];ti=p['responseTargetIndex'];item=ix[i]
   assert rq['text'][i]==t and rq['targetLangs']==['MY'] and not rq.get('sourceLang') and not rq.get('customInstructions');assert sum(map(len,rq['text']))<5000 and len(rq['text'])<=50
   assert any(rq['context'] in x for v in en.values() for x in v['english'].values() if x)
   assert str(item['id'])==q and item['field']==f;assert item.get('englishSHA256',ts(item.get('text')))==ts(t)
   raw=out['translations'][ti]['translations'][j]['text'];assert ts(raw)==p['rawDeepLSHA256'];count+=1
   rawrows.append({'id':int(q),'field':f,'englishSHA256':ts(t),'rawDeepLSHA256':ts(raw),'request':p['rawDeepLRequestFile'],'requestIndex':i,'response':p['rawDeepLResponseFile'],'responseIndex':j,'editedSHA256':ts(m)})
 results.append({'id':int(q),'htmlSHA256':sha(P/(q+'-wowhead.html')),'ownQuest':own[0],'ownGatherer':gathers[0],'installedRecord':meta[q],'tables':tables,'linkedEntities':links,'allUAVariants':selection[q]['uaVariants'],'rawHTMLHeadings':[clean(x) for x in re.findall(r'<h[12][^>]*>(.*?)</h[12]>',html,re.S)],'sourceStates':{f:bool(t) for f,t in en[q]['english'].items()}})
assert count==84 and len({(x['request'],x['requestIndex']) for x in rawrows})==84
for b in prov['batchFiles']:
 for k in ['request','response','index']:assert sha(P/b[k+'File'])==b[k+'SHA256']
assert sum(len(L(p).get('request',L(p))['text']) for p in P.glob('deepl-*-request.json'))==84
# Execute the actual validator, changing only its terminal write destination.
script=W/'verify_workers.py';source=script.read_text(encoding='utf-8-sig');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')";new="(W/'independent-review'/'class_routes-review-raw.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')";assert source.count(old)==1
sys.argv=[str(script),'class_routes'];ns={'__name__':'__main__','__file__':str(script)};exec(compile(source.replace(old,new),str(script),'exec'),ns);assert ns['report']['result']=='PASS'
receipt={'result':'PASS','frozenBefore':before,'metadata':{'decodedSHA256':sha(W/'metadata.json'),'summarySHA256':sha(W/'summary-metadata.json'),'maintainedTerms':len(maint),'unchangedMaintainedPhonetics':True},'sourceRecords':results,'rawDeepLFields':rawrows,'executedActualValidatorSHA256':sha(script),'onlyValidatorChange':'Terminal report WRITE redirected to independent-review/class_routes-review-raw.json; every validation statement unchanged.','rawReportSHA256':sha(O/'class_routes-review-raw.json'),'frozenAfter':frozen()}
write(O/'class_routes-review-integrity.json',receipt)
print(json.dumps({'result':'PASS','quests':len(results),'sourceFields':count,'allSlots':105,'frozenFiles':80,'rawReportSHA256':receipt['rawReportSHA256'],'receiptSHA256':sha(O/'class_routes-review-integrity.json')}))

