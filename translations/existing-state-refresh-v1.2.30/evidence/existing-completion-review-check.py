"""Independent existing-state/upstream review. Only this review's artifacts are writable."""
from pathlib import Path
import json,sys,re,hashlib,zipfile,copy,datetime,urllib.request
from collections import Counter
P=Path(__file__).resolve().parents[3]
W=P/'work/morning-2026-12-05';R=P/'work/Myanmar-Forever-v1.2.30';F=W/'existing-completion';O=W/'independent-review'
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead,clean
from audit_coverage import load_ua
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
read=b.read;sha=b.sha;ts=b.text_sha
EXPECTED_FREEZE='3ea07778bf9346741d4416721d5030f23a91f48868169a10eaa2fed3eebe236d'
EXPECTED_ROOT='93e02798d47d218618b76bc06e0a88596146f930a6f3d3b0c470ac5f5b879a00'
ENHASH='40cce5a6e0d895ec9bafd30e6b1ea1406ed62d7cea59cc82fa61649741d9a8e6'
MYHASH='7a82b96b0965e7be0e56cc1fcda1587bf158636c0a8de5b4faa1dd892b976362'
def frozen():
 assert sha(F/'frozen-artifact-hashes.json')==EXPECTED_FREEZE
 m=read(F/'frozen-artifact-hashes.json')['sha256'];assert len(m)==34
 assert {str(p.relative_to(F)).replace('\\','/') for p in F.rglob('*') if p.is_file() and p.name!='frozen-artifact-hashes.json'}==set(m)
 for n,h in m.items():assert sha(F/n)==h,n
 assert sha(W/'upstream-source-review.json')==EXPECTED_ROOT
 return {'result':'PASS','listedFiles':len(m),'manifestSHA256':EXPECTED_FREEZE,'rootReportSHA256':EXPECTED_ROOT,'fileSHA256':m}
before=frozen();alljson={str(p.relative_to(F)):read(p) for p in F.rglob('*.json')}
pack=read(F/'pack.json');sources=read(F/'english-sources.json');audit=read(F/'review-audit.json');context=read(F/'context-review.json');root=read(W/'upstream-source-review.json');pin=read(F/'upstream-reference.json');mdpin=read(F/'metadata-reference.json');metadata=read(W/'metadata.json')
assert pin==read(W/'upstream-reference.json') and mdpin==read(W/'metadata-reference.json')
assert sha(W/'metadata.json')==mdpin['decodedCatalogSHA256']==mdpin['decodedInstalledRecordsSHA256']
assert sha(W/'installed-records.json')==mdpin['decodedInstalledRecordsSHA256'] and len(metadata)==6098
assert sha(W/'summary-metadata.json')==mdpin['summaryMetadataSHA256']
manifest=read(R/'releases/1.2.29.json');old,rows,baseline,overrides,packreports,holds=b.compose(manifest)
assert len(old)==len(rows)==2286 and sum(len(x) for x in old.values())==11430 and old['470']['complete'] is None
oldsrc={}
for n in manifest['packs']:oldsrc.update(read(R/n/'english-sources.json'))
assert pack['rows']==[] and pack['drafts']=={} and pack['heldFields']==[] and pack['pronunciations']=={} and pack['annotationExceptions']=={}
assert set(pack['overrides'])=={'470'} and set(pack['overrides']['470'])=={'complete'}
my=pack['overrides']['470']['complete'];en=sources['470']['english']['complete'];assert ts(en)==ENHASH and ts(my)==MYHASH
assert read(F/'edited.json')==pack['overrides']
b.validate_fields('470',pack['overrides']['470'],sources['470'],audit[0],set());assert lint(pack['overrides'],{},{} )==[]
new=copy.deepcopy(old);new['470']['complete']=my
assert [(q,f) for q,fs in old.items() for f,t in fs.items() if new[q][f]!=t]==[('470','complete')]
originalhold=next(h for h in read(R/'translations/scheduled-routes-v1.2.16/pack.json')['heldFields'] if h['id']==470 and h['field']=='complete')
assert context['priorHistoricalHold']==originalhold
recorded=read(R/'Myanmar_Forever_NorthshireTest/BuildSource/release-spec.json')['heldFields']+holds
olda,oldr=b.classify_source_holds(old,recorded);newa,newr=b.classify_source_holds(new,recorded)
assert len({(h['id'],h['field']) for h in olda})==96
assert originalhold in olda and originalhold not in newa and originalhold in newr
assert {(h['id'],h['field']) for h in olda}-{(h['id'],h['field']) for h in newa}=={(470,'complete')}
assert old['463']['detail'] is None and new['463']['detail'] is None
assert len(context['contextsActuallyRead'])==25
contexts=[]
fetched=read(F/'sources/fetched.json');retry=read(F/'secondary-retry/fetched.json')
for x in context['contextsActuallyRead']:
 q=str(x['id']);field=x['field'];assert x['currentEnglish']==fetched[q]['references']['wowhead']['english'][field]
 assert x['currentMyanmar']==old[q][field] and x['priorMyanmarSHA256']==ts(old[q][field])
 assert oldsrc[q]['english'][field]==x['currentEnglish']
 contexts.append({'id':int(q),'field':field,'englishSHA256':ts(x['currentEnglish']),'myanmarSHA256':ts(x['currentMyanmar']),'readAgainstEnglish':True,'priorValuePreserved':field!='complete' or q!='470'})
# Independently reparse every frozen HTML, inspect exact own-ID metadata and state boundaries.
dec=json.JSONDecoder();sourcechecks=[];ownchecks={}
for folder,data in [('sources',fetched),('secondary-retry',retry)]:
 for q,rec in data.items():
  for name,ref in rec['references'].items():
   if 'error' in ref:
    assert not (F/folder/f'{q}-{name}.html').exists();sourcechecks.append({'id':int(q),'reference':name,'folder':folder,'state':'fetch failure explicitly preserved','error':ref['error']});continue
   path=F/folder/f'{q}-{name}.html';raw=path.read_text(encoding='utf8');assert sha(path)==ref['sha256']
   if name=='wowhead':
    parsed=parse_wowhead(raw)
    own=[dec.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];g=[]
    for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
     v=dec.raw_decode(raw[m.end():])[0]
     if q in v:g.append(v[q])
    assert own and g and all(v==own[0] for v in own) and all(v==g[0] for v in g)
    assert own[0]['id']==int(q) and own[0]['name']==parsed['title']==g[0]['name_enus']==metadata[q]['S']['1']
    assert root['ownIDMetadata'][q]['ownQuest']==own[0] and root['ownIDMetadata'][q]['ownGatherer']==g[0]
    assert root['ownIDMetadata'][q]['installedRecord']==metadata[q]
    body=re.sub(r'<script\b[^>]*>.*?</script>','',raw,flags=re.S|re.I);bound={}
    for field,heading in [('detail','Description'),('progress','Progress'),('complete','Completion')]:
     hidden=re.search(r'<div id="lknlksndgg-'+heading.lower()+r'"[^>]*>(.*?)</div>',body,re.S)
     headings=[m for m in re.finditer(r'<h2\b[^>]*>(.*?)</h2>',body,re.S|re.I) if clean(m[1])==heading]
     bound[field]={'hiddenBodyPresent':bool(hidden),'matchingHeadingCount':len(headings),'parsedPresent':bool(parsed[field]),'hiddenBRCount':len(re.findall(r'<br\s*/?>',hidden[1])) if hidden else None}
    ownchecks[q]={'id':int(q),'sourceHTMLSHA256':sha(path),'ownQuest':own[0],'ownGatherer':g[0],'installedRecord':metadata[q],'boundaries':bound,'allFieldEnglishSHA256':{k:ts(parsed[k]) for k in b.FIELDS}}
   else:
    patterns={'title':r'<h1[^>]*>(.*?)</h1>','objective':r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
    patterns.update({field:rf'<h2>{heading}</h2>\s*<p class="preserve-lines">(.*?)</p>' for field,heading in [('detail','Description'),('progress','Progress'),('complete','Completion')]})
    parsed={k:clean(m[1]) or None if (m:=re.search(pt,raw,re.S)) else None for k,pt in patterns.items()}
   assert parsed==ref['english']
   sourcechecks.append({'id':int(q),'reference':name,'folder':folder,'HTMLSHA256':sha(path),'fieldEnglishSHA256':{k:ts(v) for k,v in parsed.items()},'reparsedEqualsFrozen':True})
assert ownchecks['470']['boundaries']['complete']['hiddenBRCount']==4
assert ownchecks['4904']['boundaries']['progress']['hiddenBodyPresent']==False and ownchecks['4904']['boundaries']['progress']['matchingHeadingCount']==0
primary=fetched['470']['references']['wowhead']['english']['complete'];secondary=retry['470']['references']['sixty']['english']['complete']
assert ts(primary)=='748acd899f752f6173d7a673e98f510fe1f62b87724abe9918af0d64516a04f9' and secondary==en and '<She ' not in primary
assert sources['470']['fieldSourceOverrides']['complete']['reference']=='sixty' and sources['470']['references']['sixty']==retry['470']['references']['sixty']
# Both genuine request/response/index chains, including service text/structured parity.
draftchecks=[]
for suffix,expected in [('',primary),('-stage',secondary)]:
 req=read(F/f'deepl{suffix}-request.json');res=read(F/f'deepl{suffix}-response.json');idx=read(F/f'deepl{suffix}-index.json')
 assert req['text']==[expected] and req['targetLangs']==['MY'] and not res['isError']
 assert len(idx)==1 and idx[0]['id']==470 and idx[0]['field']=='complete' and idx[0]['text']==expected and idx[0]['englishSHA256']==ts(expected)
 assert idx[0]['requestIndex']==idx[0]['responseIndex']==idx[0]['responseTargetIndex']==0
 structured=res['structuredContent'];payloads=[]
 for x in res['content']:
  if x['type']=='text':
   try:payloads.append(json.loads(x['text']))
   except ValueError:pass
 assert structured in payloads and structured['ignoredParameters']==['context']
 target=structured['translations'][0];assert target['targetLang']=='MY' and len(target['translations'])==1 and target['translations'][0]['detectedSourceLanguage']=='EN'
 raw=target['translations'][0]['text']
 draftchecks.append({'variant':'historical primary without stage' if not suffix else 'active secondary with stage','requestFile':f'deepl{suffix}-request.json','responseFile':f'deepl{suffix}-response.json','indexFile':f'deepl{suffix}-index.json','requestSHA256':sha(F/f'deepl{suffix}-request.json'),'responseSHA256':sha(F/f'deepl{suffix}-response.json'),'indexSHA256':sha(F/f'deepl{suffix}-index.json'),'englishSHA256':ts(expected),'rawMyanmarSHA256':ts(raw),'serviceTextEqualsStructured':True,'indicesVerified':True,'contextIgnoredByFreePlan':True})
prov=read(F/'comparison-provenance.json');assert prov['englishSHA256']==ENHASH and prov['finalEditedSHA256']==MYHASH and prov['priorComposedValue'] is None
assert prov['rawDeepLSHA256']==draftchecks[1]['rawMyanmarSHA256'] and prov['historicalPrimaryProposal']['rawDeepLSHA256']==draftchecks[0]['rawMyanmarSHA256']
for k in ['requestSHA256','responseSHA256','indexSHA256']:assert prov[k]==draftchecks[1][k]
assert ts(context['originalRawDraft'])==draftchecks[1]['rawMyanmarSHA256']
# Private saved capture: exact whole normalized source equality after one bounded literal marker substitution.
# No private path, account, character, name, substituted text, or arbitrary Lua errors are exported.
from lupa.lua51 import LuaRuntime
norm=lambda s:' '.join(re.sub(r'\|c[0-9a-fA-F]{8}|\|r','',s).replace('’',"'").split()).casefold()
def private_comparison():
 expectedfile='a1fec5c443dc6a7a361fd04e4fdb3b73195719f83a82d265d4be49798647911f';found=[]
 for p in Path('C:/Program Files (x86)/World of Warcraft/_forever_/WTF/Account').glob('*/SavedVariables/Myanmar_Forever_NorthshireTest.lua'):
  data=p.read_bytes()
  if hashlib.sha256(data).hexdigest()!=expectedfile:continue
  try:
   lua=LuaRuntime(register_eval=False,register_builtins=False)
   reader=lua.eval('function(code)local e={};local f=assert(loadstring(code));setfenv(f,e);local n=0;debug.sethook(function()n=n+10000;if n>10000000 then error("limit")end end,"",10000);local ok,x=pcall(f);debug.sethook();assert(ok);return e end')
   env=reader(data.decode('utf-8-sig'));s=env.MMNorthshireCaptures[470].states.complete;body=s.complete;title=s.title
   normalized=norm(body);pieces=norm(en).split('<name>');assert len(pieces)==2
   match=re.fullmatch(re.escape(pieces[0])+r'([^<>\s,!]{1,24})'+re.escape(pieces[1]),normalized)
   assert match is not None
   literal=match[1]
   secondarymatch=norm(en.replace('<name>',literal))==normalized
   primarymatch=norm(primary.replace('<name>',literal))==normalized
   found.append({'id':470,'state':'complete','titleMatchesCanonical':norm(title)==norm(sources['470']['english']['title']),'wholeSecondaryMatchesAfterSingleLiteralNameSubstitution':secondarymatch,'wholePrimaryMatchesAfterSingleLiteralNameSubstitution':primarymatch,'boundedSingleMarkerSegment':True,'canonicalSecondaryEnglishSHA256':ts(en),'canonicalPrimaryEnglishSHA256':ts(primary),'privateCapturedBodySHA256':ts(body),'savedVariablesSHA256':expectedfile})
  except Exception:
   raise RuntimeError('Private capture comparison failed; no private values exported') from None
 assert len(found)==1 and found[0]['titleMatchesCanonical'] and found[0]['wholeSecondaryMatchesAfterSingleLiteralNameSubstitution'] and not found[0]['wholePrimaryMatchesAfterSingleLiteralNameSubstitution']
 return found[0]
private=private_comparison();saved=read(F/'sanitized-470-source-comparison.json')['fields'][0]
for k in ['privateCapturedBodySHA256','savedVariablesSHA256','canonicalPrimaryEnglishSHA256','canonicalSecondaryEnglishSHA256']:assert saved[k]==private[k]
assert saved['titleMatchesCanonical'] and saved['historicalSecondaryWithStageMatchesAfterSupportedSubstitution'] and not saved['currentPrimaryMatchesAfterSupportedSubstitution']
# Exact old/new UA catalogs, package entries, all affected variants, changed fields, and deferred metadata.
oldpin=read(R/'translations/scheduled-routes-v1.2.29/evidence/upstream-reference.json');pins=[];uc={}
for v,p in [('1.1.4',oldpin),('1.2.1',pin)]:
 cat=P/f'work/upstream/{v}/UA_Forever/entries/forever/cliend_db/quests.lua';zp=P/f'work/upstream/UA_Forever-{v}.zip'
 assert sha(cat)==p['catalogSHA256'] and sha(zp)==p['assetSHA256']
 with zipfile.ZipFile(zp) as z:assert z.read('UA_Forever/entries/forever/cliend_db/quests.lua')==cat.read_bytes()
 uc[v],_=load_ua(cat);pins.append(p)
u0,u1=uc['1.1.4'],uc['1.2.1'];changed=[q for q in sorted(set(u0)&set(u1)) if u0[q]!=u1[q]];added=sorted(set(u1)-set(u0));assert changed==[4904,94219,98298] and len(added)==16 and not set(u0)-set(u1)
changeby={x['id']:x for x in root['changedUpstreamRecords']};uaaffected=[]
for q in [470,463,464,465,469,4904,98298,94219]:
 assert len(u0[q])==len(u1[q])==1
 uaaffected.append({'id':q,'previousVariants':u0[q],'currentVariants':u1[q],'allCurrentFieldSHA256':[{k:ts(v.get(k)) for k in b.FIELDS} for v in u1[q]],'EnglishTitleMatch':sources['470']['en'] in {v['en'] for v in u1[q]} if q==470 else fetched[str(q)]['en'] in {v['en'] for v in u1[q]}})
 assert uaaffected[-1]['EnglishTitleMatch']
 if q in changeby:
  c=changeby[q];field=c['field'];assert c['oldUA']==u0[q][0][field] and c['newUA']==u1[q][0][field]
  assert [f for f in b.FIELDS if u0[q][0][f]!=u1[q][0][f]]==[field]
assert u0[4904][0]['progress'] is None and re.fullmatch(r'[^:\n]+:',u1[4904][0]['progress'])
assert u0[98298][0]['objective'].casefold()==u1[98298][0]['objective'].casefold()
assert u0[98298][0]['objective']!=u1[98298][0]['objective']
overlap=[]
for q in ['4904','98298']:
 current=fetched[q]['references']['wowhead']['english'];assert current==oldsrc[q]['english']==root['ownIDMetadata'][q]['english']
 assert root['ownIDMetadata'][q]['priorMyanmar']==old[q]
 for field in b.FIELDS:overlap.append({'id':int(q),'field':field,'englishSHA256':ts(current[field]),'myanmarSHA256':ts(old[q][field]),'currentEnglishExactlyMatchesPrior':True,'EnglishMyanmarRead':True,'decision':'preserve supported prior value'})
assert len(overlap)==10 and old['4904']['progress'] is None
assert fetched['4904']['references']['wowhead']['english']['progress'] is None and fetched['4904']['references']['sixty']['english']['progress'] is None
assert fetched['98298']['references']['wowhead']['english']['objective']=='Bring 6 Worgen Bits to Dalar Dawnweaver in The Sepulcher.'
assert '၆ ခု' in old['98298']['objective'] and 'Dalar Dawnweaver' in old['98298']['objective'] and 'Sepulcher' in old['98298']['objective']
assert '94219' not in old and '1 Draught of Water Breathing' in fetched['94219']['references']['wowhead']['english']['detail'] and 'writ is transferable' in fetched['94219']['references']['wowhead']['english']['detail']
assert root['existingTextChanges']==[] and root['existingFieldSlotsReadAgainstCurrentEnglish']==10
assert set(added)=={x['id'] for x in root['newUARecordsDeferred']};deferred=[]
for d in root['newUARecordsDeferred']:
 q=d['id'];s=metadata[str(q)]['S'];variants=u1[q]
 assert q not in u0 and 55<=s['5']<=60
 assert [v['en'] for v in variants]==d['uaEnglishTitles']
 assert (s.get('4'),s.get('5'),s.get('6'),s.get('7'))==(d['installedRequiredLevel'],d['installedQuestLevel'],d['installedRace'],d['installedClass'])
 assert ts(json.dumps(variants,ensure_ascii=False,sort_keys=True))==d['uaRecordSHA256']
 assert {str(i):[k for k,v in row.items() if k in b.FIELDS and v] for i,row in enumerate(variants)}==d['uaAvailableFields']
 deferred.append(dict(d,uaFieldSHA256=[{f:ts(v.get(f)) for f in b.FIELDS} for v in variants],installedRecordSHA256=ts(json.dumps(metadata[str(q)],ensure_ascii=False,sort_keys=True)),EnglishEligibilityClaimed=False))
selection=read(W/'selection.json');assert 540 in selection['selectedQuestIDs'] and not set(added)&set(selection['selectedQuestIDs']) and selection['existingFieldFillCandidate']['countAsNewQuest']==False
# Fresh official endpoint avoids stale cached web release redirect.
req=urllib.request.Request('https://api.github.com/repos/sysrover/UA_Forever/releases/latest',headers={'User-Agent':'MyanmarForever-independent-source-review','Cache-Control':'no-cache','Accept':'application/vnd.github+json'})
with urllib.request.urlopen(req,timeout=30) as r:release=json.load(r)
assert release['tag_name']==pin['version'] and release['published_at']==pin['publishedAtUTC']
asset=next(x for x in release['assets'] if x['name']=='UA_Forever-1.2.1.zip');assert asset['digest']=='sha256:'+pin['assetSHA256']
req=urllib.request.Request('https://api.github.com/repos/sysrover/UA_Forever/git/ref/tags/1.2.1',headers={'User-Agent':'MyanmarForever-independent-source-review','Cache-Control':'no-cache'})
with urllib.request.urlopen(req,timeout=30) as r:ref=json.load(r)
obj=ref['object']
if obj['type']=='tag':
 req=urllib.request.Request(obj['url'],headers={'User-Agent':'MyanmarForever-independent-source-review','Cache-Control':'no-cache'})
 with urllib.request.urlopen(req,timeout=30) as r:tag=json.load(r)
 obj=tag['object']
assert obj['type']=='commit' and obj['sha']==pin['commit']
online={'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'latestReleaseURL':release['html_url'],'tag':release['tag_name'],'publishedAtUTC':release['published_at'],'assetSHA256':asset['digest'].split(':',1)[1],'peeledCommit':obj['sha'],'result':'PASS','cachedWebRedirectDisposition':'Stale releases/latest crawl showed1.1.4; independent fresh official API confirms1.2.1.'}
# These supplementary source-bound checks cannot replace the complete English/Myanmar reread above.
def semantic470(text):
 p=text.split('\n\n');assert len(p)==3
 assert text.count('<name>')==1 and text.count('<')==2 and text.count('>')==2
 assert 'ကျေးဇူးတင်ပါတယ်' in p[0] and 'ငါ' in p[0] and 'အပြီးတိုင် ပျောက်' in p[0] and 'စိုးရိမ်နေခဲ့' in p[0]
 stage=p[1];assert stage.startswith('<သူမက ') and stage.endswith('>')
 assert all(t in stage for t in ['အချွဲတွေပေကျံနေတဲ့ အိတ်ထဲက ပစ္စည်းတွေကို','မြေပေါ်','အမြန်သွန်ချ','ပြီးနောက်','ပြန်ကောက်ယူ'])
 assert stage.index('ပစ္စည်းတွေကို')<stage.index('မြေပေါ်')<stage.index('အမြန်သွန်ချ')<stage.index('ပြီးနောက်')<stage.index('ပြန်ကောက်ယူ')
 assert 'သိပ်အသုံးမလိုတော့ဘူး' in p[2] and 'ဆေးကြောလိုက်ပါ' in p[2] and 'မင်းအတွက် အသုံးတည့်မှာ သေချာပါတယ်' in p[2]
 assert p[2].index('ဆေးကြောလိုက်ပါ')<p[2].index('မင်းအတွက် အသုံးတည့်မှာ သေချာပါတယ်')
 assert 'ပြန်ထည့်' not in stage
 return True
semantic470(my)
controls=[]
def reject_semantic(label,text):
 assert text!=my
 try:semantic470(text)
 except AssertionError:controls.append({'name':label,'checker':'source-bound470semantic','rejected':True,'mutatedMyanmarSHA256':ts(text)});return
 raise AssertionError('semantic control escaped: '+label)
for label,text in [
 ('missing entire stage','\n\n'.join([my.split('\n\n')[0],'<သူမက စောင့်ကြည့်နေသည်။>',my.split('\n\n')[2]])),
 ('bag emptied instead of its contents',my.replace('အိတ်ထဲက ပစ္စည်းတွေကို','အိတ်ကို')),
 ('ground omitted',my.replace('မြေပေါ် ','')),
 ('quickness omitted',my.replace('အမြန်သွန်ချ','သွန်ချ')),
 ('actions reversed',my.replace('အမြန်သွန်ချပြီးနောက် ပြန်ကောက်ယူ','ပြန်ကောက်ယူပြီးနောက် အမြန်သွန်ချ')),
 ('contents put back into bag',my.replace('ပြန်ကောက်ယူ','အိတ်ထဲ ပြန်ထည့်')),
 ('fear omitted',my.replace('စိုးရိမ်နေခဲ့','ထင်နေခဲ့')),
 ('permanence omitted',my.replace('အပြီးတိုင် ','')),
 ('little use negation reversed',my.replace('သိပ်အသုံးမလိုတော့ဘူး','အရမ်းအသုံးလိုနေသေးတယ်')),
 ('gratitude omitted',my.replace('ကျေးဇူးတင်ပါတယ်','မင်္ဂလာပါ')),
 ('wash instruction omitted',my.replace('ဆေးကြောလိုက်ပါ','ယူသွားပါ')),
 ('certainty weakened to thought',my.replace('အသုံးတည့်မှာ သေချာပါတယ်','အသုံးတည့်မယ်လို့ ထင်တယ်')),
 ('missing name marker',my.replace('<name>','')),
 ('duplicate name marker',my.replace('<name>','<name> <name>')),
 ('stage brackets stripped',my.replace('<သူမက','သူမက').replace('သည်။>','သည်။'))]:reject_semantic(label,text)
def validate_candidate(text,english=en):
 fields={'complete':text};src=copy.deepcopy(sources['470']);src['english']['complete']=english;review={'fields':{'complete':{'englishSHA256':ts(english),'myanmarSHA256':ts(text)}}}
 b.validate_fields('470',fields,src,review,set())
for label,text in [('wrong supported marker',my.replace('<name>','<race>')),('added numeric quantity',my+' ၂')]:
 try:validate_candidate(text)
 except AssertionError:controls.append({'name':label,'checker':'actual validate_fields with refreshed review hashes','rejected':True,'mutatedMyanmarSHA256':ts(text)})
 else:raise AssertionError('structural badcontrol escaped')
assert lint({'470':{'complete':my+' Sida'}},{},{})
controls.append({'name':'unannotated identifying proper name','checker':'actual linguistic_lint','rejected':True})
validate_candidate(my);assert lint({'470':{'complete':my}},{},{})==[]
after=frozen()
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'frozenBefore':before,'frozenAfter':after,'actualValidateFields':'PASS','actualLinguisticLint':'PASS','sourceBoundPositive':'PASS','negativeControls':controls,'draftChains':draftchecks,'sourceBoundaryAndHashChecks':sourcechecks,'ownIDMetadataChecks':ownchecks,'privateSavedCaptureComparison':private,'currentOfficialReleaseCheck':online,'upstreamPackageCatalogPins':pins,'allAffectedUAVariants':uaaffected,'newUpstreamRecordMetadataAndUAFieldHashes':deferred,'priorCatalog':{'quests':2286,'slots':11430,'prior470Completion':None,'onlyInMemoryChange':'470.complete','other11429SlotsPreserved':True,'oldActiveUniqueHolds':96,'inMemoryActiveUniqueHoldsAfterReviewedFill':95,'originalHistoricalHoldPreserved':True},'nativeMyanmarProofreading':'pending','currentLivePlaytest':'not performed','controllerHardware':'not tested'}
receiptpath=O/'existing-completion-review-checks.json';receiptpath.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
report={'result':'PASS','reviewer':'fresh different independent assisted reviewer; root authored frozen completion and upstream report','checkedAtUTC':receipt['checkedAtUTC'],'scope':'Existing470.complete fill and actual UA1.1.4 to1.2.1 source changes; no new quest records and no runtime expansion','authorFrozenManifestSHA256':EXPECTED_FREEZE,'rootUpstreamSourceReviewSHA256':EXPECTED_ROOT,'frozenBeforeAfter':'PASS all34listed files; manifest/rootreport unchanged','evidenceFile':receiptpath.name,'evidenceSHA256':sha(receiptpath),'checkerFile':Path(__file__).name,'checkerSHA256':sha(Path(__file__)),'sourcePins':pins,'currentOfficialReleaseCheck':online,'quests':[{'id':470,'reviewedFields':['complete'],'englishSHA256':ENHASH,'myanmarSHA256':MYHASH,'priorValue':None,'issues':[],'semanticReview':{'gratitudeInformalVoice':'Grateful Oh/thanks and informal first-personငါ/playerမင်း match existing470.detail/progress; no invented cultural/register change.','fearPermanentLoss':'အပြီးတိုင် ပျောက်သွားပြီလားလို့ ငါ စိုးရိမ်နေခဲ့တာ preserves fear of irreversible loss, correcting raw draft thought-only wording.','stage':'သူမက is the speaker; the ooze-covered bag is the container and ပစ္စည်းတွေ is its contents. မြေပေါ် အမြန်သွန်ချပြီးနောက် ပြန်ကောက်ယူ empties contents quickly onto ground before gathering them; no picking up the bag or putting contents back.','reward':'သိပ်အသုံးမလိုတော့ဘူး preserves little use anymore; ဆေးကြောလိုက်ပါ commands washing, followed by certainty player can use it. Genericဒီပစ္စည်း does not invent a named reward.','format':'One exact<name>, three paragraphs, one bracketed stage, no digits or unsupported substitutions.','translationProvenance':'Both actual DeepL MY drafts/index/request/response chains read and verified. Raw fear/quickness/ooze/ground/action/reward-certainty errors corrected by author. DeepL Free ignored context; no cloud glossary or pronunciation changes.'},'sourceVariantDisposition':'Current primary omits entire four-BR stage. Current secondary with full stage matches whole normalized saved completion after one bounded literal name substitution; primary does not. Secondary override explicitly pinned.','historicalHoldDisposition':'Original v1.2.16 reason and raw proposals remain historical; after guarded reviewed fill classify_source_holds moves only470.complete from active to resolved. Nearby463 unsupported his/her offer remains null.'}],
'contextSlotsRead':contexts,'contextMeaningReview':{'470':'All five primary/prior Myanmar slots read; only complete previously null; title/task/ooze-bag direction/northeast/timing/gratitude and question unchanged.','463':'All five slots read including missing progress and held offer with unsupported<his/her>; completed Rethiel/healing context preserved.','464':'All five slots read; 8 banners recipient Captain Stoutfist, northeastern camp, fatherNekros/sonNekrosh and revenge direction preserved.','465':'All five slots read; catapult tinder then ignition, destroy catapults then killNekrosh, blocked reinforcements and stages remain separate.','469':'All five slots read; Einar sends skin bundle to James, Menethil location, spouse delay joke and Sida connection preserved; class marker retained.'},
'upstreamReview':{'result':'PASS','actualChangedQuestIDs':changed,'existingOverlapSlotsRead':overlap,'94219EnglishFieldsRead':{f:ts(fetched['94219']['references']['wowhead']['english'][f]) for f in b.FIELDS},'4904':'UA adds only Thalia speaker label ending colon. No Progress heading/body in current primary or secondary; preserve null. All other English exactly unchanged and all five current English/Myanmar slots read.','98298':'Only UkrainianWorgen capitalization changes. Fresh full English exactly matches prior; all five English/Myanmar slots read. Preserve sixWorgenBits toDalar atSepulcher, negative bind/notcreate premise, south direction and completion remedyworthnothing.','94219':'All five primary English fields and secondary source read; current primary explicitly asks1Draught and says transferable. Secondary oa typo/missing states and UAquantity token do not override primary. Uncovered level60 writ remains outside this batch.','newUpstreamDeferred':{'questIDs':added,'count':16,'installedQuestLevelRange':[55,60],'distinctInstalledQuestLevels':[55,59,60],'allVariantFieldsAndMetadataHashes':'verified in receipt','EnglishEligibilityClaimed':False,'coverageClaim':'Deferred higher-level/PvP/endgame or repeatable records; not counted covered, not assumed missing early routes; captured540 retained.'},'existingTextChanges':[]},
'checks':{'actualValidateFields':'PASS','actualLinguisticLint':'PASS','negativeControlCount':len(controls),'negativeControlsAllRejected':True,'rawDrafts':2,'allFrozenHTMLReparsed':True,'ownIDMetadata':8,'allSourceAndFieldHashesVerified':True,'privateCaptureMethod':'Bounded empty-environment Lua; exact full normalized equality after single bounded literal name substitution. Only fixedIDs/state, booleans/hashes exported. No raw capture/account/character or substituted dialogue.'},'requiredFindings':[],'issues':[],'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending; no new pronunciation in470.complete','currentLiveVerification':'not tested by agent; saved player capture comparison only','controllerHardwareVerification':'not tested','integrationStatus':'Reviewer inspected guarded single-field candidate and in-memory conservation/hold classification; root still owns integration, final build and publication.'}
reportpath=O/'existing-completion.json';reportpath.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
frozen()
print(json.dumps({'result':report['result'],'report':str(reportpath),'reportSHA256':sha(reportpath),'receiptSHA256':sha(receiptpath),'negativeControls':len(controls),'frozenFiles':34,'EnglishSHA256':ENHASH,'MyanmarSHA256':MYHASH,'privateCaptureComparison':'PASS sanitized only','sourcePins':'UA1.2.1 latest independently confirmed'},ensure_ascii=False))
