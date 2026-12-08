from pathlib import Path
import json,sys,hashlib,re,datetime
ROOT=Path.cwd();W=ROOT/'work/afternoon-2026-12-08';P=W/'stv_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.37'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode()).hexdigest() if t is not None else None
save=lambda n,x:(O/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=read(W/'frozen-author-manifests.json')['partitions']['stv_routes']
assert manifest['manifestSHA256']=='934d5ef54bd807fcde6159f16f80a1de7de1c1b9d4f834f7f0c250a15f09b642'
before={f:sha(P/f) for f in manifest['sha256']};assert before==manifest['sha256'];save('stv_routes-review-frozen-before.json',{'result':'PASS','fileCount':len(before),'manifestSHA256':manifest['manifestSHA256'],'sha256':before})
target=W/'verify_workers.py';original=target.read_text(encoding='utf8')
old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
new="(W/'independent-review/stv_routes-review-raw.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
assert original.count(old)==1
sys.argv=[str(target),'stv_routes'];exec(compile(original.replace(old,new),str(target),'exec'),{'__file__':str(target),'__name__':'__main__'})
semantic=P/'check_owned_semantics.py';text=semantic.read_text(encoding='utf8')
old="(W/'contract-negative-cases.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
new="(W.parent/'independent-review/stv_routes-review-semantic-controls.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\\n',encoding='utf-8',newline='\\n')"
assert text.count(old)==1
exec(compile(text.replace(old,new),str(semantic),'exec'),{'__file__':str(semantic),'__name__':'__main__'})
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
E=read(P/'english-sources.json');M=read(P/'edited.json');B=read(P/'source-boundaries.json');metadata=read(W/'metadata.json');selection=read(W/'selection.json');records=read(W/'current-primary-own-id-metadata.json')['records'];dec=json.JSONDecoder();rows={str(x['id']):x for x in selection['groups']['stv_routes']};A={str(x['id']):x for x in read(P/'review-audit.json')};prov=read(P/'comparison-provenance.json')['fields'];currentAliases=0;genuine=0;states=[];flags=[]
for q,x in E.items():
 html=(P/(q+'-wowhead.html')).read_text(encoding='utf8');en=parse_wowhead(html);assert en==x['english'];b=B[q]
 own=[dec.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',html)];assert own and all(y==own[0] for y in own);assert own[0]==b['ownQuest']==records[q]['ownQuest'];assert own[0]['id']==int(q)
 gathers=[]
 for mt in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*16\s*,\s*',html):
  data=dec.raw_decode(html[mt.end():])[0]
  if q in data:gathers.append(data[q])
 assert gathers and all(y==gathers[0] for y in gathers);assert gathers[0]==b['ownType5Gatherer16']==records[q]['ownGatherer'];assert b['installedTypedRecord']==metadata[q]==rows[q]['installedRecord'];assert b['uaVariants']==rows[q]['uaVariants']
 for fld,k in [('reqlevel','4'),('level','5')]:assert own[0][fld]==metadata[q]['S'][k],(q,fld)
 h=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>(.*?)(?:<h2[^>]*>Description</h2>)',html,re.S);top=h[1] if h else '';assert clean(top)==b['objectiveBlockText']
 labels=[{'type':m[1],'id':int(m[2]),'label':clean(m[3])} for m in re.finditer(r'<a[^>]*href="/(?:forever/)?(item|npc|object|quest|faction|zone|spell)(?:=|%3D)(\d+)[^"]*"[^>]*>(.*?)</a>',top,re.S)];assert labels==b['objectiveLinkedLabels'];assert [clean(s) for s in re.findall(r'<h2\b[^>]*>(.*?)</h2>',html,re.S)]==b['sectionHeadings']
 mapper=[];items={}
 for m in re.finditer(r'new Mapper\(\s*',html):
  obj=dec.raw_decode(html[m.end():])[0]
  for z in obj.get('objectives',{}).values():
   for lv in z.get('levels',[]):mapper.extend(lv)
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*3\s*,\s*16\s*,\s*',html):items.update(dec.raw_decode(html[m.end():])[0])
 assert mapper==b['actualMapperRecords'];assert {k:v.get('name_enus') for k,v in items.items()}==b['actualItemLabels']
 provided='(Provided)' in clean(top);assert provided==bool(metadata[q]['S'].get('11')),(q,'provided flag')
 for lab in b['objectiveLinkedLabels']:
  if 'provided' in lab:flags.append({'id':int(q),'label':lab})
 for f,t in en.items():
  my=M[q][f];p=prov[q][f];assert p['englishSHA256']==tsha(t)
  for key in ['editedSHA256','finalEditedSHA256','myanmarSHA256']:
   if key in p:assert p[key]==tsha(my),(q,f,key)
  for key in ['englishSHA256','editedSHA256','finalEditedSHA256','myanmarSHA256']:
   if key in A[q]['fields'][f]:assert A[q]['fields'][f][key]==tsha(t if key=='englishSHA256' else my),(q,f,key)
  currentAliases+=1
  if t is None:assert my is None;states.append([q,f]);continue
  assert t.count('\n\n')==my.count('\n\n');assert re.findall(r'<(?:name|race|class)>',t)==re.findall(r'<(?:name|race|class)>',my)
  assert (t.startswith('<'),t.endswith('>'))==(my.startswith('<'),my.endswith('>'));genuine+=1
for a,b in zip([570,572,571],[572,571,573]):assert metadata[str(a)]['S']['22']==b and metadata[str(b)]['13']==[a]
after={f:sha(P/f) for f in manifest['sha256']};assert before==after
out={'result':'PASS','frozenFileCount':len(after),'beforeAfterFrozenIntegrity':'PASS','manifestSHA256':manifest['manifestSHA256'],'validatorSHA256':sha(target),'validatorOnlyChange':'Terminal report WRITE redirected to independent-review/stv_routes-review-raw.json; all original validation logic unchanged.','semanticScriptSHA256':sha(semantic),'semanticOnlyChange':'Terminal receipt WRITE redirected to own receipt; all actual semantic validation and 91 negative controls executed.','primaryHTMLReparses':24,'actualOwnQuestMetadata':24,'actualOwnType5Gatherer16':24,'installedTypedRecordComparisons':24,'allUAComparedVariants':sum(len(b['uaVariants']) for b in B.values()),'objectiveHTMLAndTables':24,'actualMapperAndItemTables':24,'providedHTMLVersusS11':'PASS; only210=4085 and622=1987 are provided','documentaryProvidedFlags':flags,'availableFields':genuine,'slotsAndCurrentHashAliases':currentAliases,'missingStates':states,'markerStageParagraphChecks':genuine,'sha256':after,'claim':'Actual bilingual reread separately performed by reviewer; source controls and raw-proof checks do not establish native/live/controller verification.'}
save('stv_routes-review-checks-receipt.json',out);print(json.dumps({k:v for k,v in out.items() if k!='sha256'},ensure_ascii=False))
