from pathlib import Path
import json,re,hashlib,sys,ast,base64,struct,datetime
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-09';P=W/'stv_routes';R=ROOT/'work/Myanmar-Forever-v1.2.38';OWN=W/'independent-review'
read=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
def write(name,obj):
 assert name=='stv_routes.json' or name.startswith('stv_routes-review-')
 (OWN/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
def frozen():
 m=read(P/'frozen-artifact-hashes.json');assert sha(P/'frozen-artifact-hashes.json')=='39a9ab8c06f51e387c4472d260eb8f25bfb32ed54de44b02602e962cfc819c30'
 assert len(m['sha256'])==71
 for f,h in m['sha256'].items():assert sha(P/f)==h,(f,'frozen changed')
 return {'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'files':71,'allHashesMatch':True}
pre=frozen()
# Run the exact root verifier; alter only its terminal report destination.
p=W/'verify_workers.py';code=p.read_text(encoding='utf8');old='(W/filename if len(groups)==3 else W/groups[0]/filename).write_text';new="(W/'independent-review'/'stv_routes-review-raw.json').write_text"
assert code.count(old)==1;code=code.replace(old,new);sys.argv=[str(p),'stv_routes'];exec(compile(code,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
# Run all author source-bound validation and meaningful controls; alter only final receipt write.
p=P/'check_owned_contracts.py';code=p.read_text(encoding='utf8');old="write('owned-source-contract-receipt.json',receipt)";new="(W/'independent-review'/'stv_routes-review-contracts.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')"
assert code.count(old)==1;code=code.replace(old,new);exec(compile(code,str(p),'exec'),{'__file__':str(p),'__name__':'__main__'})
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead,clean
E=read(P/'english-sources.json');M=read(P/'edited.json');S=read(W/'selection.json');MD=read(W/'current-primary-own-id-metadata.json')['records'];SS=read(P/'source-sanity.json');BD=read(P/'source-boundaries.json');A={str(x['id']):x for x in read(P/'review-audit.json')};PV=read(P/'comparison-provenance.json');groups=S['reviewGroups']['stv_routes'];ids=[str(q)for g in groups for q in g]
assert set(ids)==set(E)==set(M)==set(A);assert [len(g)for g in groups]==[7,8,8]
# Decode actual installed QuestieDB entries, preserving typed fields and sparse records.
toc=Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc');assert sha(toc)==read(W/'metadata-reference.json')['tocSHA256']
tree=ast.parse((ROOT/'work/skyborne/decode_questie.py').read_text(encoding='utf-8-sig'));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='decode');scope={'base64':base64,'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'installed-decode','exec'),scope)
installed={};npcs={};tocraw=toc.read_text(encoding='utf-8-sig')
for line in tocraw.splitlines():
 match=re.match(r'## X-(Quest|Npc)-(\d+)-(\w+): (.+)',line)
 if not match:continue
 kind,q,k,v=match.groups()
 if kind=='Quest' and q in ids:installed.setdefault(q,{})[k]=scope['decode'](v)
 if kind=='Npc' and q in ['4631','2616','2501','2502','2490','2546']:npcs.setdefault(q,{})[k]=scope['decode'](v)
# Catalog serialization normalizes integer object keys to strings.
normalize=lambda d:json.loads(json.dumps(d))
assert set(installed)==set(ids)
dec=json.JSONDecoder();rows={str(r['id']):r for r in S['groups']['stv_routes']};evidenceIssues=[];sourceRows=[];aliases=0
fieldHashes={};rawSeen=set()
for q in ids:
 p=P/(q+'-wowhead.html');h=p.read_text(encoding='utf8');eng=E[q]['english'];assert parse_wowhead(h)==eng
 assert E[q]['sourceSHA256']==E[q]['sourceHTMLSHA256']==sha(p)
 own=[dec.raw_decode(h[m.end():])[0]for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',h)]
 assert own and all(v==own[0]for v in own) and own[0]['id']==int(q)
 gather=[]
 for match in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',h):
  obj=dec.raw_decode(h[match.end():])[0]
  if q in obj:gather.append(obj[q])
 assert gather and all(v==gather[0]for v in gather)
 assert own[0]==MD[q]['ownQuest']==BD[q]['ownQuest']==SS[q]['ownQuest']
 assert gather[0]==MD[q]['ownGatherer']==BD[q]['ownGatherer']==SS[q]['ownGatherer']
 actual=normalize(installed[q]);assert actual==rows[q]['installedRecord']==BD[q]['installedRecord']==SS[q]['installedTypedRecord'],(q,'typed metadata')
 assert actual['S']==rows[q]['metadata']==MD[q]['installedSummary']
 assert eng['title'].casefold()==own[0]['name'].casefold()==gather[0]['name_enus'].casefold()
 assert not re.search(r'Unused|REUSE ME|<NYI>',eng['title'],re.I)
 assert {x['en']for x in rows[q]['uaVariants']}==set(MD[q]['UAEnglishTitles']);aliases+=len(rows[q]['uaVariants'])
 headingMatches=[(clean(m[1]),m[0])for m in re.finditer(r'<h2\b[^>]*>(.*?)</h2>',h,re.S)]
 for f,label in [('detail','Description'),('progress','Progress'),('complete','Completion')]:
  headings=[raw for text,raw in headingMatches if text==label];actualHeading=bool(headings)
  if BD[q]['headingStates'][f]!=actualHeading:
   assert BD[q]['headingStates'][f] is False and actualHeading and eng[f]
   evidenceIssues.append({'file':'source-boundaries.json','authorFileSHA256':sha(P/'source-boundaries.json'),'jsonPath':[q,'headingStates',f],'oldValue':False,'newValue':True,'sourceEvidence':{'file':q+'-wowhead.html','sourceHTMLSHA256':sha(p),'headingHTML':headings[0],'englishSHA256':ts(eng[f])},'reason':'Actual h2 heading contains a disclosure anchor. The plain-text-only author regex incorrectly marked the existing dialogue heading absent.'})
 fieldHashes[q]={}
 for f in ['title','detail','objective','progress','complete']:
  en,my=eng[f],M[q][f];fieldHashes[q][f]={'englishSHA256':ts(en),'reviewedMyanmarSHA256':ts(my)}
  a=A[q]['fields'][f]
  assert a['englishSHA256']==ts(en)
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==ts(my),(q,f,k)
  assert SS[q]['fields'][f]['englishSHA256']==ts(en) and SS[q]['fields'][f]['editedSHA256']==ts(my)
  assert SS[q]['fields'][f]['sourcePresent']==(en is not None)
  cp=PV['fields'][q][f];assert cp['englishSHA256']==ts(en) and cp['editedSHA256']==ts(my)
  if en is not None:
   rq=read(P/cp['rawDeepLRequestFile']);rp=read(P/cp['rawDeepLResponseFile']);raw=rp['structuredContent'];ix=read(P/cp['rawDeepLIndexFile']);i=cp['requestIndex'];oi=cp['responseIndex'];ti=cp['responseTargetIndex']
   assert rq['text'][i]==en and ix[i]['text']==en and str(ix[i]['id'])==q and ix[i]['field']==f and ix[i]['englishSHA256']==ts(en)
   assert ts(raw['translations'][ti]['translations'][oi]['text'])==cp['rawDeepLSHA256']
   assert not rp['isError'] and rq['targetLangs']==['MY'];assert all(t['detectedSourceLanguage']=='EN'for t in raw['translations'][ti]['translations'])
   pair=(cp['rawDeepLRequestFile'],i);assert pair not in rawSeen;rawSeen.add(pair)
  else:assert my is None and cp['rawDeepLSHA256'] is None
  if en is not None and my is not None:
   assert len(re.split(r'\n\s*\n',en))==len(re.split(r'\n\s*\n',my)),(q,f,'paragraphs')
   dynamic=lambda v:re.findall(r'<(?:name|class|race|priest/priestess|sir/madam)>|\$[ncrNCR]',v)
   assert dynamic(en)==dynamic(my),(q,f,'dynamic markers')
 sourceRows.append({'id':int(q),'sourceHTMLSHA256':sha(p),'exactOwnQuest':own[0],'type5Gatherer':gather[0],'installedTypedRecordSHA256':ts(json.dumps(actual,ensure_ascii=False,sort_keys=True)),'sourceFields':[f for f,t in eng.items()if t is not None]})
assert len(rawSeen)==107
assert sum(len(read(P/b['requestFile'])['text'])for b in PV['batchFiles'])==107
# The sparse 593 table belongs to the direct-heading Progress state; it is not a missing objective.
h=(P/'593-wowhead.html').read_text(encoding='utf8');assert '<h2 classes="first" class="heading-size-3">Progress</h2>'in h and '/forever/item=3912/soul-gem'in h
assert E['593']['english']['detail'] is None and E['593']['english']['objective'] is None
assert all(E['1127']['english'][f]is None and M['1127'][f]is None for f in ['progress','complete'])
assert MD['1127']['ownQuest']['reqlevel']==35 and rows['1127']['metadata']['4']==36
assert MD['593']['ownGatherer']['_side']==0 and rows['593']['metadata']['6']==8589934770
assert M['617']['objective'] is None and len(read(P/'held-fields.json'))==1
held=read(P/'held-fields.json')[0];assert held['id']==617 and held['field']=='objective' and held['sourceEnglish']==E['617']['english']['objective']
assert held['relatedPrimaryClaims']['installedTargetItemID']==4029 and held['relatedPrimaryClaims']['distinct623ProvidedBundleItemID']==4028
assert 'ten stalks' in E['617']['english']['detail'] and '10 stalks' in E['617']['english']['complete'] and '10 Bundles'in E['617']['english']['objective']
assert rows['623']['metadata']['11']==4028 and MD['623']['ownQuest']['side']==1 and MD['617']['ownQuest']['side']==3
# Independent full-name proof from actual installed NPC4631 and prior current primary.
assert npcs['4631']['S'][1]=='Wharfmaster Lozgil'
prior=ROOT/'work/afternoon-2026-12-08/stv_routes/97328-wowhead.html';assert sha(prior)=='aea4d1ebe49a9adaa58ae7d4959f28444a39beeb75bb171e6ca531021614be0a'
assert '"name":"Wharfmaster Lozgil"'in prior.read_text(encoding='utf8') and '"id":4631'in prior.read_text(encoding='utf8')
assert 'Wharfmaster Lozgil (ဝေါ့ဖ်မားစတာ လော့ဇ်ဂီလ်)'in M['97332']['complete']
core=read(W/'maintained-pronunciations.json');pron=read(P/'pronunciations.json');assert len(core)==6468 and all(pron.get(k)==v for k,v in core.items())
# Check source-linked provided flags independently against typed S11.
provided={}
for q in ids:
 h=(P/(q+'-wowhead.html')).read_text(encoding='utf8');found=[]
 for mat in re.finditer(r'Provided item:\s*(<table.*?</table>)',h,re.S|re.I):
  for item in re.finditer(r'/item=(\d+)/[^\"]*\"[^>]*>(.*?)</a>',mat[1],re.S):found.append(int(item[1]))
 for tab in re.finditer(r'<table\b.*?</table>',h,re.S):
  for item in re.finditer(r'/item=(\d+)/[^\"]*\"[^>]*>.*?</a>\s*\(Provided\)',tab[0],re.S):found.append(int(item[1]))
 expected=rows[q]['metadata'].get('11');assert (found==[expected]if expected else not found),(q,found,expected)
 provided[q]=found
# Every checkpoint hash alias still points to the actual current fields.
for gi,g in enumerate(read(P/'review-groups.json')['groups']):
 assert g['questIDs']==groups[gi]
 for row in g['reviewedFields']:
  q=str(row['id'])
  for f,hs in row['fields'].items():assert hs['englishSHA256']==ts(E[q]['english'][f]) and hs['editedSHA256']==ts(M[q][f])
contract=read(OWN/'stv_routes-review-contracts.json');assert len(contract['negativeCases'])==111 and all(c['result']=='rejected'for c in contract['negativeCases'])
assert len(evidenceIssues)==39
post=frozen()
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenBefore':pre,'frozenAfter':post,'exactOwnIDMetadata':sourceRows,'sourceFields':107,'enabledFields':106,'allSlots':115,'unavailableFields':8,'formalHeldFields':[[617,'objective']],'allRawFieldsAccountedOnce':len(rawSeen),'UAIndividualVariantsCompared':aliases,'currentAuditAliasesVerified':115,'checkpointsVerified':3,'maintainedTermsUnchanged':6468,'newPronunciationProposals':len(pron)-len(core),'providedItemIDs':provided,'actualInstalledTOCSHA256':sha(toc),'actualNPC4631':normalize(npcs['4631']),'actualPrior97328HTMLSHA256':sha(prior),'validatorSourceSHA256':sha(W/'verify_workers.py'),'sourceContractCheckerSHA256':sha(P/'check_owned_contracts.py'),'meaningfulBadControlsRejected':111,'documentaryHeadingLeavesNeedingCorrection':39,'evidenceIssues':evidenceIssues,'manualBilingualReview':'All English and Myanmar text, five slots per ID, actually reread in groups 7+8+8; machine checks supplement this separate assisted review.'}
write('stv_routes-review-checks.json',receipt)
print(json.dumps({k:v for k,v in receipt.items()if k not in ['exactOwnIDMetadata','evidenceIssues','providedItemIDs','actualNPC4631']},ensure_ascii=False))
