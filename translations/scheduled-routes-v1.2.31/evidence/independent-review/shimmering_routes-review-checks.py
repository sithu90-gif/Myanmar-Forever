import json,hashlib,re,sys,copy,datetime,html
from pathlib import Path
from collections import Counter
W=Path(__file__).resolve().parent.parent;P=W/'shimmering_routes';O=W/'independent-review';R=W.parent/'Myanmar-Forever-v1.2.31'
read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda s:hashlib.sha256(s.encode()).hexdigest() if s is not None else None
write=lambda n,v:(O/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
manifest=read(P/'frozen-artifact-hashes.json');mh='f266908afd98597c7bc19fa18079ab3f4ffcdfe58163ef8cc52a1cb4f227291f'
def freeze():
 assert sha(P/'frozen-artifact-hashes.json')==mh
 for name,h in manifest['sha256'].items():assert sha(P/name)==h,name
freeze();sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
sel=read(W/'selection.json');rows=sel['groups']['shimmering_routes'];ed=read(P/'edited.json');en=read(P/'english-sources.json');audit={str(x['id']):x for x in read(P/'review-audit.json')};prov=read(P/'comparison-provenance.json');san=read(P/'source-sanity.json');shared=read(W/'current-primary-own-id-metadata.json')['records'];installed=read(W/'metadata.json');decoder=json.JSONDecoder();sources=[];allhashes={};noProgress=[]
assert sha(W/'metadata.json')==read(W/'metadata-reference.json')['decodedCatalogSHA256'];assert len(read(W/'maintained-pronunciations.json'))==5740
for row in rows:
 q=str(row['id']);raw=(P/(q+'-wowhead.html')).read_text(encoding='utf8');parsed=parse_wowhead(raw);assert parsed==en[q]['english']
 own=[decoder.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];gather=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  table=decoder.raw_decode(raw[m.end():])[0]
  if q in table:gather.append(table[q])
 assert own and gather and all(x==own[0] for x in own) and all(x==gather[0] for x in gather)
 assert own[0]==shared[q]['ownQuest']==san[q]['ownQuest'];assert gather[0]==shared[q]['ownGatherer']==san[q]['ownGatherer']
 assert row['installedRecord']==installed[q]==san[q]['installedRecord'];assert row['uaVariants']==san[q]['UAvariants'];assert san[q]['UAEnglishAliases']==sorted({v['en'] for v in row['uaVariants'] if v.get('en')})
 assert own[0]['name']==parsed['title'] and own[0]['id']==int(q) and own[0]['level']==row['metadata']['5'] and own[0]['reqlevel']==row['metadata']['4']
 assert gather[0]['reqclass']==0 and gather[0]['reqrace']==0 and own[0]['side']==gather[0]['_side']
 assert not re.search(r'<NYI>|REUSE ME|\bUnused\b',parsed['title'],re.I)
 assert en[q]['references']['sixty']['error']=='HTTP Error 403: Forbidden' and not (P/(q+'-sixty.html')).exists()
 body=raw[raw.index('<h1'):];heads=[html.unescape(re.sub('<[^>]+>','',x)) for x in re.findall(r'<h2[^>]*>(.*?)</h2>',body,re.S)]
 if parsed['progress'] is None:assert 'Progress' not in heads[:5];noProgress.append([int(q),'progress'])
 tables=[]
 for table in re.findall(r'<table class="(?:icon-list|icontab)[^"]*"[^>]*>(.*?)</table>',body,re.S):
  links=[{'type':m[0],'id':int(m[1]),'label':html.unescape(re.sub('<[^>]+>','',m[2]))} for m in re.findall(r'<a href="/forever/(item|npc|object)=(\d+)[^"]*"[^>]*>(.*?)</a>',table,re.S)]
  tables.append({'links':links,'quantities':re.findall(r'data-icon-list-quantity="(\d+)"',table),'provided':'(Provided)' in table})
 assert [x['links'] for x in tables]==[x['links'] for x in san[q]['objectiveProvidedRewardTables']]
 assert [x['quantities'] for x in tables]==[x['quantities'] for x in san[q]['objectiveProvidedRewardTables']]
 b.validate_fields(q,ed[q],en[q],audit[q],set())
 for f in b.FIELDS:
  et=parsed[f];my=ed[q][f];a=audit[q]['fields'][f];pv=prov['fields'][q][f]
  assert a['englishSHA256']==pv['englishSHA256']==ts(et)
  for alias in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[alias]==ts(my)
  assert pv['editedSHA256']==ts(my)
  if et is not None:
   assert et.count('\n\n')==my.count('\n\n');assert Counter(re.findall(r'<(?:name|class|race)>',et))==Counter(re.findall(r'<(?:name|class|race)>',my))
  else:assert my is None
  allhashes[q+'.'+f]={'englishSHA256':ts(et),'reviewedMyanmarSHA256':ts(my)}
 sources.append({'id':int(q),'ownQuest':own[0],'ownGatherer':gather[0],'installedRecord':row['installedRecord'],'sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'headings':heads[:6],'objectiveProvidedRewardTables':tables,'UAEnglishAliases':san[q]['UAEnglishAliases'],'UAvariantsReviewed':len(row['uaVariants'])})
assert sorted(noProgress)==sorted([[1184,'progress'],[1115,'progress'],[1180,'progress'],[1181,'progress'],[1186,'progress']]);assert not lint(ed,read(P/'pronunciations.json'),read(P/'annotation-exceptions.json'))
seen=set();batches=[]
for batch in prov['batchFiles']:
 for k in ['request','response','index']:assert sha(P/batch[k+'File'])==batch[k+'SHA256']
 request=read(P/batch['requestFile']);response=read(P/batch['responseFile']);indexes=read(P/batch['indexFile']);payload=response['structuredContent'];assert not response['isError']
 contentJSON=[json.loads(x['text']) for x in response['content'] if x.get('type')=='text' and x.get('text','').startswith('{')];assert payload in contentJSON
 assert request['targetLangs']==['MY'] and 'sourceLang' not in request and 'customInstructions' not in request and len(request['text'])<=50 and sum(map(len,request['text']))<5000
 assert len(payload['translations'])==1 and payload['translations'][0]['targetLang']=='MY';out=payload['translations'][0]['translations'];assert len(out)==len(request['text'])==len(indexes)
 for i,(text,idx,r) in enumerate(zip(request['text'],indexes,out)):
  q=str(idx['id']);f=idx['field'];field=prov['fields'][q][f];assert idx['text']==text==en[q]['english'][f]
  assert r['detectedSourceLanguage']=='EN' and field['rawDeepLSHA256']==ts(r['text']);assert field['requestIndex']==field['responseIndex']==i and field['responseTargetIndex']==0
  for k in ['Request','Response','Index']:assert field['rawDeepL'+k+'File']==batch[k.lower()+'File'] and field['rawDeepL'+k+'SHA256']==sha(P/field['rawDeepL'+k+'File'])
  assert (q,f) not in seen;seen.add((q,f))
 batches.append({'requestFile':batch['requestFile'],'texts':len(out),'chars':sum(map(len,request['text'])),'requestSHA256':sha(P/batch['requestFile']),'responseSHA256':sha(P/batch['responseFile']),'indexSHA256':sha(P/batch['indexFile']),'contentAndStructuredPayloadEqual':True})
assert len(seen)==95 and len(batches)==5
# Actual root validation, with its sole final report destination redirected.
vp=W/'verify_workers.py';original=vp.read_text(encoding='utf8');old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text(";new="(W/'independent-review/shimmering_routes-review-raw.json').write_text(";assert original.count(old)==1
sys.argv=[str(vp),'shimmering_routes'];exec(compile(original.replace(old,new),str(vp),'exec'),{'__file__':str(vp),'__name__':'__main__'})
# Actual author semantics keep all validation logic, redirect only its final receipt.
cp=P/'check_owned.py';original=cp.read_text(encoding='utf8');old="write('owned-semantic-check-receipt.json',";new="(W/'independent-review/shimmering_routes-review-author-semantics.json').write_text(json.dumps(";assert original.count(old)==1
# Route write function only for the one fixed receipt; no author bytes are written.
oldfn="def write(n,v): (P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')"
newfn="def write(n,v): (W/'independent-review/shimmering_routes-review-author-semantics.json').write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')"
assert original.count(oldfn)==1;sys.argv=[str(cp)];exec(compile(original.replace(oldfn,newfn),str(cp),'exec'),{'__file__':str(cp),'__name__':'__main__'})
# Additional independent controls bind actual source predicates to candidate semantics.
contracts=[('1107','detail',['မာပေမယ့် ကြွပ်ဆတ်လို့ မဖြစ်ဘူး','ဆားကြောင့် တိုက်စားမှုကိုလည်း ခံနိုင်ရမယ်']),('1107','complete',['မတိုက်မိသရွေ့တော့']),('1112','detail',['ထပ်လိုချင်ရင်','အကြွေးစာရင်းကို အရင် ရှင်းရမယ်']),('1116','objective',['Specks of Dream Dust (စပက်ခ်စ် အော့ဗ် ဒရင်းမ် ဒတ်စ်တ်) 10','dragon whelps','Swamp of Sorrows']),('1184','complete',['သူ့မှာ သတင်းရှိရင် ငါ့ဆီ ပြန်လာပါ']),('1186','detail',['ဆယ့်ရှစ်ယောက်မြောက်']),('1187','complete',['ဆယ့်ငါးပေါင်','နှစ်ခါတောင်']),('1188','detail',['လုံခြုံရေးအထိန်းကို ဖွင့်ထားခဲ့တယ်','အဲဒါ ပိတ်ထားချင်တယ်']),('1188','complete',['ပြောမယ့်သူဟာ Razzeric','ပေါက်ကွဲပစ္စည်း ပိုထုတ်လွှတ်နိုင်အောင် ငါ ပြင်ပြီးသား','ဆယ့်တစ်အထိ မတင်ရမချင်း ဘယ်တော့မှ မကျေနပ်ဘူး']),('1189','detail',['ဖောက်လွှတ်တဲ့အခါ','ရှေ့ကို ရွေ့မှာ မဟုတ်ဘူး','ဆယ့်ကိုးယောက်မြောက်']),('5361','detail',['Crossroads (ခရော့စ်ရိုးဒ်စ်) ၏ မြောက်ဘက်ရှိ Stonetalon Mountain','အနောက်ဘက်သို့ ဦးတည်ပြီး Charred Vale','တောင်ဘက်သို့ ဆက်သွားကာ Desolace','Ghost Walker Post သို့ တောင်ဘက်ကို'])]
quant=[('1107','Encrusted Tail Fins',10),('1148','Silithid Heart',1),('1148','Silithid Talons',5),('1148','Intact Silithid Carapaces',3),('1116','Specks of Dream Dust',10)]
def independent(d):
 for q,f,needles in contracts:assert all(n in d[q][f] for n in needles),(q,f)
 for q,term,num in quant:assert re.search(re.escape(term)+r'(?:\s*\([^)]*\))?\s+'+str(num)+r'(?!\d)',d[q]['objective'])
 for q,a,z in [('1187','ထိန်းချုပ်မှုတွေ ဖြေလျှော့တာ','ဘောင်အစိတ်အပိုင်းတွေ ဖြုတ်တာ'),('1183','ပုံစံရေးဆွဲချက်တွေ ဆွဲပြီး','ပစ္စည်းကို တည်ဆောက်')]:assert d[q]['detail' if q=='1187' else 'complete'].find(a)<d[q]['detail' if q=='1187' else 'complete'].find(z)
independent(ed);negative=[]
def bad(q,f,old,new,label):
 d=copy.deepcopy(ed);assert old in d[q][f];d[q][f]=d[q][f].replace(old,new,1);assert d[q][f]!=ed[q][f]
 try:independent(d)
 except AssertionError:negative.append({'case':label,'id':int(q),'field':f,'from':old,'to':new,'rejected':True,'digitsConserved':Counter(re.findall(r'\d+',ed[q][f]))==Counter(re.findall(r'\d+',d[q][f]))})
 else:raise AssertionError(label)
for args in [('1107','detail','မာပေမယ့် ကြွပ်ဆတ်လို့ မဖြစ်ဘူး','မာပြီး ကြွပ်ဆတ်ရမယ်','invert nonbrittle requirement'),('1112','detail','အကြွေးစာရင်းကို အရင် ရှင်းရမယ်','အကြွေးစာရင်းကို ရှင်းဖို့ မလိုဘူး','remove debt prerequisite'),('1116','objective','Specks of Dream Dust','dragon whelps','10 binds to dust not whelps'),('1184','complete','သူ့မှာ သတင်းရှိရင်','သူ့မှာ သတင်းမရှိရင်','invert news condition'),('1186','detail','ဆယ့်ရှစ်ယောက်မြောက်','ရှစ်ယောက်မြောက်','actual raw eighteenth/eighth error'),('1187','complete','ဆယ့်ငါးပေါင်','ခုနစ်ကီလိုဂရမ်','UA unit conversion rejected'),('1187','complete','နှစ်ခါတောင်','တစ်ခါတောင်','twice to once'),('1188','detail','လုံခြုံရေးအထိန်းကို ဖွင့်ထားခဲ့တယ်','လုံခြုံရေးအထိန်းကို ပိတ်ထားခဲ့တယ်','invert present safety state'),('1188','complete','ပြောမယ့်သူဟာ Razzeric','သိသွားတဲ့သူဟာ Razzeric','UA mistaken discovery vs accusation'),('1188','complete','ပိုထုတ်လွှတ်နိုင်အောင်','လျော့ထုတ်လွှတ်နိုင်အောင်','invert payload increase'),('1189','detail','ဖောက်လွှတ်တဲ့အခါ','လုံခြုံရေးအထိန်းကို ပိတ်တဲ့အခါ','UA switch off vs trigger'),('1189','detail','ဆယ့်ကိုးယောက်မြောက်','ဆယ့်ရှစ်ယောက်မြောက်','nineteenth vs eighteenth'),('5361','detail','မြောက်ဘက်ရှိ Stonetalon Mountain','အနောက်ဘက်ရှိ Stonetalon Mountain','UA west substituted for English north')]:bad(*args)
swap=ed['1148']['objective'].replace('1 ခု','5 ခု',1).replace('5 ခုနှင့်','1 ခုနှင့်',1);bad('1148','objective',ed['1148']['objective'],swap,'same digits unequal heart/talon target swap')
for q,f,a,z in [('1187','detail','ထိန်းချုပ်မှုတွေ ဖြေလျှော့တာ','ဘောင်အစိတ်အပိုင်းတွေ ဖြုတ်တာ'),('1183','complete','ပုံစံရေးဆွဲချက်တွေ ဆွဲပြီး','ပစ္စည်းကို တည်ဆောက်')]:bad(q,f,ed[q][f],ed[q][f].replace(a,'TMP_STAGE').replace(z,a).replace('TMP_STAGE',z),'reverse actual ordered stages '+q)
# Independent source-aware dispositions, every shared field and every flagged term.
dispositions={('1101','complete','Well'):('as well','ordinary adverb meaning also; Myanmar လည်း preserves it'),('1107','detail','Tear'):('tear it apart','verb of destruction; Myanmar ပြိုကွဲကုန်မှာ preserves it'),('1116','complete','Well'):('Well, look at that','discourse interjection; Myanmar အော်၊ ကြည့်ပါဦး preserves it'),('1117','progress','Keep'):('keep a secret','secrecy verb; Myanmar လျှို့ဝှက်ထားချင်မယ့် preserves it'),('1117','complete','Well'):('Well well!','discovery interjection; Myanmar အင်း၊ အင်း preserves it'),('1117','complete','Keep'):('keep his secret... a secret','continuing secrecy; Myanmar လျှို့ဝှက်ချက်အဖြစ် ဆက်ထားနိုင်ဖို့ preserves it'),('1148','detail','Hands'):('your hands','ordinary anatomy in inspection narration; Myanmar လက်ထဲတွင် preserves it'),('1184','detail','Well'):('doing his bidding well','manner adverb; Myanmar ကောင်းကောင်း preserves it'),('1186','detail','Well'):('well, our eighteenth pilot','self-correction discourse marker; Myanmar တိတိကျကျ ပြောရရင် preserves it'),('5361','progress','Well'):('Well then','response transition; Myanmar ဒါဆို preserves it'),('5361','progress','Hand'):('hand over the report','delivery verb; Myanmar အစီရင်ခံစာကို ပေးပါဦး preserves it')}
screen=[]
for row in read(W/'maintained-identity-screen.json')['partitions']['shimmering_routes']:
 q=str(row['id']);f=row['field'];terms=[]
 for term in row['missingMaintainedEnglishMatches']:
  phrase,reason=dispositions[(q,f,term)];assert phrase.casefold() in en[q]['english'][f].casefold();terms.append({'term':term,'decision':'ordinary source usage; no English proper identity insertion','reason':reason+'; no named game identity is present in this usage.','sourcePhrase':phrase})
 screen.append(dict(row,englishSHA256=ts(en[q]['english'][f]),reviewedMyanmarSHA256=ts(ed[q][f]),termDispositions=terms))
freeze();write('shimmering_routes-review-checks.json',{'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenFilesBeforeAndAfter':59,'manifestSHA256':mh,'sourceRecords':sources,'fieldHashes':allhashes,'genuineDeepLBatches':batches,'genuineDeepLTexts':95,'unavailableFields':noProgress,'independentSemanticContracts':len(contracts),'independentNumericBindings':len(quant),'independentBadControls':negative,'maintainedIdentityScreenDispositions':screen,'actualRootValidatorSHA256':sha(vp),'actualAuthorCheckerSHA256':sha(cp),'nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested'})
print(json.dumps({'result':'PASS','frozenFiles':59,'sourcedTexts':95,'independentBadControls':len(negative),'maintainedIdentityScreenFields':len(screen),'flaggedTerms':sum(len(x['termDispositions']) for x in screen)}))
