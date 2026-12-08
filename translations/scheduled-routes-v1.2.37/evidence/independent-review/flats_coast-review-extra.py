from pathlib import Path
import json,hashlib,re,sys,copy,datetime
W=Path(__file__).resolve().parent.parent
P=W/'flats_coast';O=W/'independent-review';R=W.parent/'Myanmar-Forever-v1.2.37'
rd=lambda p:json.loads(p.read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda s:hashlib.sha256(s.encode('utf8')).hexdigest() if s is not None else None
wr=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=rd(P/'frozen-artifact-hashes.json');registered=rd(W/'frozen-author-manifests.json')['partitions']['flats_coast']
assert sha(P/'frozen-artifact-hashes.json')==registered['manifestSHA256']=='08cffc3e14203dc5c666a14bc0ea052139468833f25cba3689550804a02a3919'
before={n:sha(P/n) for n in manifest['sha256']};assert before==manifest['sha256']==registered['sha256'];assert len(before)==56
E=rd(P/'english-sources.json');M=rd(P/'edited.json');A=rd(P/'review-audit.json');V=rd(P/'comparison-provenance.json');F=rd(P/'source-boundaries.json');S=rd(W/'selection.json');I=rd(W/'metadata.json');C=rd(W/'current-primary-own-id-metadata.json')['records'];PN=rd(P/'pronunciations.json');core=rd(W/'maintained-pronunciations.json')
fields=['title','detail','objective','progress','complete'];ids=[x['id'] for x in S['groups']['flats_coast']]
assert len(ids)==14 and set(map(str,ids))==set(E)==set(M)
sys.path.insert(0,str(R/'tools'));from fetch_quest_sources import parse_wowhead
# Independently decode exact own-ID data, every Gatherer type5 record and the complete mapper object.
dec=json.JSONDecoder();meta=[];providedMismatches=[]
for row in S['groups']['flats_coast']:
 q=str(row['id']);html=(P/(q+'-wowhead.html')).read_text('utf8')
 own=[dec.raw_decode(html[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',html)];g=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',html):
  data=dec.raw_decode(html[m.end():])[0]
  if q in data:g.append(data[q])
 mapper=dec.raw_decode(html[html.index('new Mapper(')+11:])[0]
 assert own and all(x==own[0] for x in own) and own[0]==F[q]['ownQuest']==C[q]['ownQuest']
 assert g and all(x==g[0] for x in g) and g==F[q]['ownGathererRecords'] and g[0]==C[q]['ownGatherer']
 assert mapper==F[q]['structuredMapper'] and row['installedRecord']==F[q]['installedRecord']==I[q]
 assert parse_wowhead(html)==E[q]['english']==rd(P/'fetched.json')[q]['references']['wowhead']['english']
 assert sha(P/(q+'-wowhead.html'))==E[q]['sourceSHA256']==E[q]['sourceHTMLSHA256']==F[q]['sourceHTMLSHA256']==C[q]['sourceHTMLSHA256']
 assert F[q]['uaVariants']==row['uaVariants'];assert F[q]['UAEnglishAliases']==sorted({v['en'] for v in row['uaVariants']})
 assert own[0]['name']==E[q]['english']['title'] and g[0]['name_enus']==own[0]['name']
 assert not re.search(r'<NYI>|REUSE ME|\bUnused\b',own[0]['name'],re.I)
 # The current icon table is interpreted with both inline (Provided) and preceding Provided item: layouts.
 body=html[html.index('<h1 class="heading-size-1"'):]
 end=re.search(r'<h2\b[^>]*>(?:Description|Completion|Rewards|Gains)',body)
 body=body[:end.start()] if end else body
 actual=[]
 for t in re.finditer(r'<table class="icon-list">.*?</table>',body,re.S):
  table=t[0];flag='(Provided)' in table or bool(re.search(r'Provided item:\s*$',body[:t.start()]))
  for rowmatch in re.finditer(r'<tr\b[^>]*data-icon-list-quantity="(\d+)"[^>]*>.*?</tr>',table,re.S):
   link=re.search(r'<a href="/forever/item=(\d+)/[^\"]+"[^>]*>(.*?)</a>',rowmatch[0],re.S)
   if link:actual.append({'itemID':int(link[1]),'label':re.sub('<[^>]*>','',link[2]),'quantity':int(rowmatch[1]),'provided':flag})
 assert len(actual)==len(F[q]['currentObjectiveOrProvidedItemRows'])
 for j,(a,b) in enumerate(zip(actual,F[q]['currentObjectiveOrProvidedItemRows'])):
  assert {k:v for k,v in a.items() if k!='provided'}=={k:v for k,v in b.items() if k!='provided'}
  if a['provided']!=b['provided']:providedMismatches.append({'id':int(q),'row':j,'actual':a,'recorded':b,'sourceHTMLSHA256':sha(P/(q+'-wowhead.html'))})
  if a['provided']:assert I[q]['S']['11']==a['itemID'] and a['quantity']==1
 meta.append({'id':int(q),'ownQuest':own[0],'allOwnGathererRecords':g,'installedSummary':I[q]['S'],'mapperObjectEqual':True,'tableRows':actual})
assert {x['id'] for x in providedMismatches}=={1194,93443,94930}
for q,ref in rd(P/'additional-english-corroboration.json').items():
 assert sha(P/(q+'-classic-corroboration.html'))==ref['sha256']
 assert parse_wowhead((P/(q+'-classic-corroboration.html')).read_text('utf8'))==ref['english']==E[q]['english']
# Every current canonical hash alias and every actual request/response/index identity is checked independently.
for a in A:
 q=str(a['id'])
 for f,d in a['fields'].items():
  assert d['englishSHA256']==ts(E[q]['english'][f])
  for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert d[k]==ts(M[q][f])
seen=set();batches=[]
for b in V['batchFiles']:
 request=rd(P/b['requestFile']);ix=rd(P/b['indexFile']);response=rd(P/b['responseFile']);s=response['structuredContent']
 assert [json.loads(x['text']) for x in response['content'] if x['type']=='text' and x['text'].startswith('{')]==[s]
 assert not response['isError'] and s['translations'][0]['targetLang']=='MY';assert request['targetLangs']==['MY'] and 'sourceLang' not in request
 assert len(request['text'])==len(ix)==len(s['translations'][0]['translations'])<=50 and sum(map(len,request['text']))<5000
 for k,h in [('requestFile','requestSHA256'),('responseFile','responseSHA256'),('indexFile','indexSHA256')]:assert sha(P/b[k])==b[h]
 for i,(x,raw) in enumerate(zip(ix,s['translations'][0]['translations'])):
  q=str(x['id']);f=x['field'];p=V['fields'][q][f];en=E[q]['english'][f]
  assert request['text'][i]==x['text']==en and x['englishSHA256']==ts(en)==p['englishSHA256'] and p['editedSHA256']==ts(M[q][f])
  assert p['requestIndex']==i==p['responseIndex'] and p['responseTargetIndex']==0
  for k,bk in [('rawDeepLRequestFile','requestFile'),('rawDeepLResponseFile','responseFile'),('rawDeepLIndexFile','indexFile')]:assert p[k]==b[bk]
  assert p['rawDeepLSHA256']==ts(raw['text']) and p['detectedSourceLanguage']==raw['detectedSourceLanguage'] and (q,f) not in seen;seen.add((q,f))
 batches.append({'requestFile':b['requestFile'],'inputs':len(ix),'characters':sum(map(len,request['text'])),'ignoredParameters':s.get('ignoredParameters'),'responseContentEqualsStructuredContent':True})
assert len(seen)==60
for q,entry in E.items():
 for f,en in entry['english'].items():
  if en is None:assert M[q][f] is None and V['fields'][q][f]=={'englishSHA256':None,'editedSHA256':None,'rawDeepLSHA256':None}
for name in ['edited-g1.json','edited-g2.json']:
 for q,v in rd(P/name).items():assert v==M[q]
fold={k.casefold():v for k,v in core.items()}
for term,pn in PN.items():
 if term.casefold() in fold:assert pn==fold[term.casefold()]
# Manual per-field identity selections from the actual independent bilingual/source reread.
guards={
'1108':{'title':['Indurium'],'detail':['Badlands','Indurium','Fizzle Brassbolts','Indurium Ore','Uldaman','Stonevault troggs'],'objective':['Indurium Flakes','Badlands','Martek the Exiled'],'progress':['Indurium Flakes']},
'1137':{'title':['Fizzle Brassbolts'],'detail':['Indurium','Fizzle Brassbolts','Indurium Ore','Badlands','Uldaman'],'objective':['Shimmering Flats','Fizzle Brassbolts'],'complete':['Martek the Exiled']},
'1190':{'detail':['Brassbolts','Rizzle Brassbolts','Zamek'],'objective':['Zamek','Shimmering Flats','Pozzik','Rizzle Brassbolts']},
'1191':{'title':['Zamek']},
'1194':{'title':['Rizzle Brassbolts'],'detail':['Rizzle Brassbolts','Indurium Ore','Badlands','dwarven','Uldaman'],'objective':['Sample of Indurium Ore','Shimmering Flats','Pozzik'],'complete':['Indurium','gnomes']},
'1192':{'title':['Indurium Ore'],'progress':['Indurium','Khaz Modan','Badlands','Uldaman','Indurium Ore','gnomes']},
'621':{'title':['Zanzil the Outcast'],'detail':['Zanzil the Outcast','Booty Bay','Jubuwai Ruins','Aboraz Ruins'],'objective':["Zanzil's Mixture",'Booty Bay','Crank Fizzlebub'],'progress':["Zanzil's Mixture"]},
'1118':{'title':['Booty Bay'],'detail':['Booty Bay','Crank Fizzlebub'],'objective':["Kravel's Scheme",'Booty Bay','Crank Fizzlebub'],'progress':['Booty Bay'],'complete':['Kravel Koalbeard','Zanzil the Outcast']},
'1119':{'title':["Zanzil's Mixture","Fool's Stout"],'detail':["Zanzil's Mixture","Fool's Stout",'Kravel Koalbeard'],'objective':["Fool's Stout",'Shimmering Flats','Kravel Koalbeard'],'progress':['Crank Fizzlebub'],'complete':['Crank Fizzlebub']},
'1120':{'title':['Gnomes'],'detail':["Fool's Stout",'gnomes','Gnome Pit Boss'],'objective':["Fool's Stout",'Gnome Pit Boss']},
'1121':{'title':['goblins'],'detail':["Fool's Stout",'goblins','Goblin Pit Boss'],'objective':["Fool's Stout",'Goblin Pit Boss']},
'1122':{'title':['Crank Fizzlebub'],'detail':["Fool's Stout",'Booty Bay','Crank Fizzlebub'],'objective':["Fool's Stout Report",'Booty Bay','Crank Fizzlebub'],'progress':["Fool's Stout"],'complete':["Fool's Stout","Zanzil's Mixture"]}}
for q in ['93443','94930']:guards[q]={'title':['Lost Shipping Crate'],'detail':['FRIZ FRAZZLESPARK','POWDERFUSE PORT','Riverglades'],'objective':['Lost Shipping Crate','Riverglades','Powderfuse Port','Friz Frazzlespark']}
aliases={'Fizzle Brassbolts':('Fizzle','1137','Fizzle Brassbolts'),'Martek the Exiled':('Martek','1137','Martek the Exiled'),'Rizzle Brassbolts':('Rizzle','1190','Rizzle Brassbolts'),'Zanzil the Outcast':('Zanzil','621','Zanzil the Outcast'),'Jubuwai Ruins':('Jubuwai and Aboraz Ruins','621','Jubuwai and Aboraz Ruins'),'Kravel Koalbeard':('Kravel','1119','Kravel Koalbeard'),'Crank Fizzlebub':('Fizzlebub','1122','Crank Fizzlebub'),"Fool's Stout":('stout','1122',"Fool's Stout")}
identityRows=[];negative=[]
for q,fs in guards.items():
 for f,terms in fs.items():
  en=E[q]['english'][f];t=M[q][f]
  for term in terms:
   if term.casefold() not in en.casefold():
    a,p,proof=aliases[term];assert a.casefold() in en.casefold() and proof in (P/(p+'-wowhead.html')).read_text('utf8')
   pair=term+' ('+PN[term]+')';assert pair in t,(q,f,pair)
   bad=t.replace(pair,'UNRELATED_ENTITY ('+PN[term]+')')
   assert bad!=t and pair not in bad
   negative.append({'id':int(q),'field':f,'term':term,'case':'replace complete actual identifying label with unrelated identity','result':'rejected'})
  identityRows.append({'id':int(q),'field':f,'terms':terms,'englishSHA256':ts(en),'reviewedMyanmarSHA256':ts(t),'wholePronunciations':'PASS'})
old=M['1192']['progress'];new=old.replace('ကိုယ်ပိုင်အထောက်အပံ့','ကိုယ်ပိုင် Indurium');assert new!=old and old.count('ကိုယ်ပိုင်အထောက်အပံ့')==1
supply={'id':1192,'field':'progress','englishSHA256':ts(E['1192']['english']['progress']),'proposedMyanmarSHA256':ts(new),'englishTerms':['The gnomes are getting their own supply of it'],'terms':['ကိုယ်ပိုင် Indurium ရနေကြပြီ'],'forbidden':['ကိုယ်ပိုင်အထောက်အပံ့'],'sourceHTMLFile':'flats_coast/1192-wowhead.html','sourceHTMLSHA256':sha(P/'1192-wowhead.html'),'meaning':'The gnomes are obtaining their own indurium supply; not receiving unspecified assistance.','meaningfulBadControl':'Restore the original assistance phrase ကိုယ်ပိုင်အထောက်အပံ့ in place of material Indurium; reject.'}
checkSupply=lambda t:all(x in t for x in supply['terms']) and not any(x in t for x in supply['forbidden'])
assert checkSupply(new) and not checkSupply(old)
sem=rd(P/'semantic-contracts.json');assert not any('ကိုယ်ပိုင်အထောက်အပံ့' in str(x) for x in sem.values())
# Inspect all unchanged semantic needles against the proposed full field, without writing a candidate.
for category in ['actions','written']:
 for c in sem[category]:
  if c['id']==1192 and c['field']=='progress':assert all(n in new for n in c['needles'])
after={n:sha(P/n) for n in before};assert after==before
receipt={'result':'PASS_WITH_REQUIRED_FINDINGS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'sourceEligibilityAndMetadata':meta,'providedFlagMismatches':providedMismatches,'rawDeepLFieldChains':len(seen),'rawBatches':batches,'reviewHashAliasSlots':70,'fieldIdentityChecks':identityRows,'identityNegativeCases':negative,'identityPairCount':len(negative),'supplyProposalPositiveControl':'PASS','oldAssistanceNegativeControl':'rejected','supplementalSourceBoundSemanticProposal':supply,'frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'frozenFileCount':len(before),'allFrozenSHA256Before':before,'allFrozenSHA256After':after,'authorMutations':[],'scope':'Actual independent source/bilingual review plus integrity checks; native Myanmar/new pronunciations/current live/controller proof pending.'}
wr(O/'flats_coast-review-extra.json',receipt)
print(json.dumps({'extraChecks':'PASS_WITH_REQUIRED_FINDINGS','sourceIDs':len(meta),'rawFieldChains':len(seen),'identityPairs':len(negative),'identityBadControls':len(negative),'providedFlagCorrections':len(providedMismatches),'proposed1192SHA256':ts(new),'frozenUnchanged':len(after)},ensure_ascii=False))
