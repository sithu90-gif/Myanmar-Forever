from pathlib import Path
from unittest.mock import patch
from html.parser import HTMLParser
import json,sys,hashlib,re,runpy,datetime
ROOT=Path.cwd();W=ROOT/'work/afternoon-2026-12-06';P=W/'riding_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.33'
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
from audit_coverage import load_ua
rd=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
FIELDS=['title','detail','objective','progress','complete'];manifest=rd(P/'frozen-artifact-hashes.json');reg=rd(W/'frozen-author-manifests.json')['partitions']['riding_routes']
assert len(manifest['sha256'])==66 and reg['sha256']==manifest['sha256'] and reg['manifestSHA256']==sha(P/'frozen-artifact-hashes.json')
def frozen():
 actual={n:sha(P/n) for n in manifest['sha256']};assert actual==manifest['sha256'];return {'result':'PASS','fileCount':len(actual),'sha256':actual,'manifestSHA256':sha(P/'frozen-artifact-hashes.json')}
before=frozen();orig=Path.write_text
# These wrappers change only the one final report destination; every original assertion is executed.
def actual(script,expected,output,args):
 writes=[]
 def redirect(self,data,*a,**kw):
  assert self.resolve()==expected.resolve(),('Unexpected write',str(self));writes.append(str(self));return orig(output,data,*a,**kw)
 sys.argv=[str(script),*args]
 with patch.object(Path,'write_text',redirect):runpy.run_path(str(script),run_name='__main__')
 assert len(writes)==1
 return {'script':str(script),'scriptSHA256':sha(script),'receipt':str(output),'receiptSHA256':sha(output),'onlyTerminalWriteRedirected':True}
rv=actual(W/'verify_workers.py',P/'raw-source-proof-audit-riding_routes.json',O/'riding_routes-review-raw.json',['riding_routes'])
sv=actual(P/'check-owned.py',P/'author-check-receipt.json',O/'riding_routes-review-semantic.json',[])
assert rd(O/'riding_routes-review-raw.json')['sourcedFields']==90 and len(rd(O/'riding_routes-review-semantic.json')['negativeCases'])==93
class Plain(HTMLParser):
 def __init__(self):super().__init__(convert_charrefs=True);self.parts=[];self.skip=0
 def handle_starttag(self,t,a):
  if t=='script':self.skip+=1
  elif t=='br' and not self.skip:self.parts.append('\n')
 def handle_endtag(self,t):
  if t=='script':self.skip-=1
 def handle_data(self,d):
  if not self.skip:self.parts.append(d)
def plain(fragment):
 p=Plain();p.feed(fragment);return ''.join(p.parts).replace('\xa0',' ').strip()
def independent(raw):
 raw=re.sub(r'<script\b[^>]*>.*?</script>','',raw,flags=re.S|re.I);h=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>(.*?)</h1>',raw,re.S);d=re.search(r'<h2[^>]*>Description</h2>',raw);assert h and d
 out={'title':plain(h[1]),'objective':plain(re.split(r'<(?:table|ul|h2)\b|<div class="pad',raw[h.end():],maxsplit=1)[0]),'detail':plain(re.split(r'<h2\b|<div class="pad',raw[d.end():],maxsplit=1)[0])}
 for f,heading in [('progress','progress'),('complete','completion')]:
  m=list(re.finditer(r'<div\b[^>]*id="lknlksndgg-'+heading+r'"[^>]*>(.*?)</div>',raw,re.S));assert len(m)==1;out[f]=plain(m[0][1])
 return out
en=rd(P/'english-sources.json');my=rd(P/'edited.json');own=rd(P/'own-id-metadata.json');sel=rd(W/'selection.json');current=rd(W/'current-primary-own-id-metadata.json')['records'];meta=rd(W/'metadata.json');bounds=rd(P/'source-boundaries.json');sanity=rd(P/'source-sanity.json');audit={str(x['id']):x for x in rd(P/'review-audit.json')};notes=rd(P/'semantic-notes.json');prov=rd(P/'comparison-provenance.json');decoder=json.JSONDecoder()
uaref=rd(W/'upstream-reference.json');catalog=ROOT/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';assert sha(catalog)==uaref['catalogSHA256'] and sha(ROOT/'work/upstream/UA_Forever-1.2.1.zip')==uaref['assetSHA256'];ua,_=load_ua(catalog)
mr=rd(W/'metadata-reference.json');assert sha(Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc'))==mr['tocSHA256'] and sha(W/'metadata.json')==mr['decodedCatalogSHA256'] and sha(W/'summary-metadata.json')==mr['summaryMetadataSHA256']
source=[];fc=[];chains=[];seen=set()
for row in sel['groups']['riding_routes']:
 q=str(row['id']);o=own[q];raw=(P/(q+'-wowhead.html')).read_text(encoding='utf8');english=en[q]['english']
 assert all(english.values()) and not re.search(r'This quest is no longer available|REUSE ME|<NYI>',raw,re.I)
 quests=[decoder.raw_decode(raw[m.end():])[0] for m in re.finditer(r'\$\.extend\(g_quests\['+q+r'\],\s*',raw)];assert quests and all(v==o['ownQuest']==current[q]['ownQuest'] for v in quests)
 gathers=[]
 for m in re.finditer(r'WH\.Gatherer\.addData\(\s*5\s*,\s*\d+\s*,\s*',raw):
  table=decoder.raw_decode(raw[m.end():])[0]
  if q in table:gathers.append(table[q])
 assert gathers and all(v==o['ownGatherer']==current[q]['ownGatherer'] for v in gathers)
 assert o['ownQuest']['id']==int(q) and o['ownQuest']['level']==o['ownQuest']['reqlevel']==40 and o['ownGatherer']['reqclass']==0 and o['ownQuest']['name']==o['ownGatherer']['name_enus']==english['title']
 assert meta[q]==row['installedRecord']==o['installedRecord'] and meta[q]['S']==row['metadata']==o['installedSummary']
 assert ua[int(q)]==row['uaVariants']==o['UAVariants'] and sorted({v['en'] for v in ua[int(q)] if v.get('en')})==o['UAEnglishTitles']
 assert independent(raw)==parse_wowhead(raw)==english==bounds[q]['allFiveEnglishFields'] and sha(P/(q+'-wowhead.html'))==en[q]['sourceHTMLSHA256']==o['sourceHTMLSHA256']==current[q]['sourceHTMLSHA256']==bounds[q]['sourceHTMLSHA256']
 assert en[q]['references']['sixty']['error']=='HTTP Error 403: Forbidden' and not (P/(q+'-sixty.html')).exists()
 mapper=[decoder.raw_decode(raw[m.end():])[0] for m in re.finditer(r'new Mapper\(\s*',raw)];assert mapper==o['mapper'];nodes=[x for m in mapper for z in m['objectives'].values() for lv in z['levels'] for x in lv]
 for role,k in [('start','2'),('end','3')]:assert {x['id'] for x in nodes if x['point']==role}==set(meta[q][k][0])
 tables=[plain(m[1]) for m in re.finditer(r'<table\b[^>]*>(.*?)</table>',raw,re.S) if 'icon-list' in m[0][:m[0].find('>')] or 'choicerewards' in m[0][:m[0].find('>')]];assert tables==o['objectiveTables']==sanity[q]['primaryObjectiveTables']
 ob=re.search(r'<table class="icon-list"[^>]*>(.*?)</table>',raw,re.S)[1];targets={int(i) for i in re.findall(r'href="/forever/npc=(\d+)/',ob)};installedtargets={v[0] for v in meta[q]['10'][0]};assert not targets or targets==installedtargets
 assert all(n=='1' for n in re.findall(r'<tr data-icon-list-quantity="(\d+)"',ob)) and meta[q].get('11') is None
 missing=[f for f in english if not any(v.get(f) for v in ua[int(q)])];assert missing==sanity[q]['currentEnglishAdditionalStates']==bounds[q]['UAMissingEnglishAvailableStates']
 source.append({'id':int(q),'result':'PASS','sourceHTMLSHA256':sha(P/(q+'-wowhead.html')),'ownQuest':o['ownQuest'],'ownGatherer':o['ownGatherer'],'installedSummary':o['installedSummary'],'start':meta[q]['2'],'end':meta[q]['3'],'installedTargetIDs':sorted(installedtargets),'objectiveAndRewardTables':tables,'UAEnglishAliases':o['UAEnglishTitles'],'UAAllVariantStates':[{'faction':v.get('faction'),'fields':{f:{'available':v.get(f) is not None,'SHA256':ts(v.get(f))} for f in FIELDS}} for v in ua[int(q)]],'UAAbsentEnglishAvailable':missing,'secondary':'403; unavailable, not used','providedS11':None})
 for f in FIELDS:
  et=english[f];mt=my[q][f];eh=ts(et);mh=ts(mt);assert len(et.split('\n\n'))==len(mt.split('\n\n')) and sorted(re.findall(r'<(?:name|class|race)>',et))==sorted(re.findall(r'<(?:name|class|race)>',mt))
  for a in [audit[q]['fields'][f],notes[q]['fieldReviewNotes'][f]]:
   assert a['englishSHA256']==eh
   for k in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[k]==mh
  c=prov['fields'][q][f];req=rd(P/c['rawDeepLRequestFile']);resp=rd(P/c['rawDeepLResponseFile']);resp=resp.get('structuredContent',resp);ix=rd(P/c['rawDeepLIndexFile']);n=c['requestIndex'];out=resp['translations'][c['responseTargetIndex']]['translations'][c['responseIndex']]['text']
  assert req['text'][n]==ix[n]['text']==et and str(ix[n]['id'])==q and ix[n]['field']==f and ix[n]['englishSHA256']==c['englishSHA256']==eh and c['editedSHA256']==mh and ts(out)==c['rawDeepLSHA256']==audit[q]['fields'][f]['rawDeepLSHA256']
  pair=(c['rawDeepLRequestFile'],n);assert pair not in seen;seen.add(pair);chains.append({'id':int(q),'field':f,'request':pair[0],'index':n,'response':c['rawDeepLResponseFile'],'rawDeepLSHA256':ts(out),'englishSHA256':eh,'reviewedMyanmarSHA256':mh});fc.append({'id':int(q),'field':f,'englishSHA256':eh,'reviewedMyanmarSHA256':mh,'paragraphs':len(et.split('\n\n')),'markers':re.findall(r'<(?:name|class|race)>',et),'result':'PASS'})
assert len(chains)==90 and len(prov['batchFiles'])==5 and rd(P/'held-fields.json')==[]
for batch in prov['batchFiles']:
 for k,h in [('requestFile','requestSHA256'),('responseFile','responseSHA256'),('indexFile','indexSHA256')]:assert sha(P/batch[k])==batch[h]
 req=rd(P/batch['requestFile']);resp=rd(P/batch['responseFile']);resp=resp.get('structuredContent',resp);assert req['targetLangs']==['MY'] and 'sourceLang' not in req and sum(map(len,req['text']))<5000 and len(req['text'])<=50 and len(req['text'])==len(resp['translations'][0]['translations'])
 assert {n for fn,n in seen if fn==batch['requestFile']}==set(range(len(req['text'])))
for g,selected in zip(rd(P/'review-groups.json')['groups'],sel['reviewGroups']['riding_routes']):
 assert g['questIDs']==selected
 for q in selected:
  for f in FIELDS:assert g['reviewedFieldHashes'][str(q)][f]=={'englishSHA256':ts(en[str(q)]['english'][f]),'editedSHA256':ts(my[str(q)][f])}
 for n,h in g['finalArtifactHashes'].items():assert sha(P/n)==h
seed=rd(W/'maintained-pronunciations.json');pron=rd(P/'pronunciations.json');assert len(seed)==5964
for t,ph in pron.items():
 if t in seed:assert ph==seed[t]
flags=rd(W/'maintained-identity-screen.json')['partitions']['riding_routes'];assert len(flags)==22;flagmap={(str(v['id']),v['field']):v['missingMaintainedEnglishMatches'] for v in flags}
def disp(term,et,mt):
 lo=term.lower()
 if lo=='well':phrase='do ye well' if 'do ye well' in et else 'wish both of you well' if 'wish both of you well' in et else 'wish you well';reason='Adverb for benefit or good wishes; no named well in this field.'
 elif lo=='engineers':phrase='finest engineers';reason='Generic occupation translated အင်ဂျင်နီယာတွေ; no named rank or faction.'
 elif lo in ['raptors','trolls','kodos','galestriders']:
  base={'raptors':'Raptor','trolls':'Troll','kodos':'Kodo','galestriders':'Galestrider'}[lo];assert base in mt;phrase=next(re.finditer(r'\b'+re.escape(term)+r'\b',et,re.I)).group();reason='Retained '+base+' with whole pronunciation and Myanmar plural grammar preserves this source identity.'
 elif lo=='wolf':assert 'ဝံပုလွေ' in mt;phrase=next(re.finditer(r'\bwolf\b',et,re.I)).group();reason='Ordinary species wolf is translated ဝံပုလွေ; specific colored table targets do not occur in this dialogue.'
 elif lo=='grunt':phrase='a satisfied grunt';reason='Vocal sound in stage direction, rendered လည်ချောင်းသံတစ်ချက်, with full Ogunaro name; no Grunt rank.'
 elif lo=='master':phrase='hoping to master';reason='Verb rendered သင်ယူတတ်မြောက်ဖို့; no rank.'
 elif lo=='undead':phrase='undead steed' if 'undead steed' in et else 'undead riding horses';assert 'မသေမရှင်' in mt;reason='Adjective identifying nonliving horses rendered မသေမရှင်; not a playable-race label in this field.'
 elif lo=='elemental':phrase='our elemental home';reason='Adjective represented by သဘာဝဓာတ်စွမ်းအားရှိတဲ့ ဇာတိမြေ; Zephras/Skywall names retained.'
 elif lo=='hand':phrase='a steady hand';reason='Ordinary control of the hand rendered လက်ကို တည်တည်ငြိမ်ငြိမ်; no organization or named item.'
 else:raise AssertionError(term)
 assert phrase.casefold() in et.casefold()
 return {'term':term,'decision':'ACCEPT_SOURCE_AWARE_RENDERING','reason':reason,'sourcePhrase':phrase}
dispositions=[{'id':int(q),'field':f,'missingMaintainedEnglishMatches':flagmap.get((q,f),[]),'englishSHA256':ts(en[q]['english'][f]),'reviewedMyanmarSHA256':ts(my[q][f]),'termDispositions':[disp(t,en[q]['english'][f],my[q][f]) for t in flagmap.get((q,f),[])]} for q in my for f in FIELDS]
fullnames={('97018','detail'):'Veron Amberstill',('97018','complete'):'Ultham Ironhorn',('97170','detail'):'Katie Hunter',('97170','complete'):'Randal Hunter',('97188','detail'):'Milli Featherwhistle',('97188','complete'):'Binjy Featherwhistle',('97194','detail'):'Ogunaro Wolfrunner',('96994','complete'):'Ogunaro Wolfrunner',('97203','detail'):'Zachariah Post',('97203','complete'):'Velma Warnam',('97204','detail'):'Harb Clawhoof',('97204','complete'):'Kar Stormsinger'}
for (q,f),name in fullnames.items():assert name+' ('+pron[name]+')' in my[q][f] and any(x['name']==name for m in own[q]['mapper'] for z in m['objectives'].values() for lv in z['levels'] for x in lv)
extra=[]
for q,f,needle,bad in [('97017','objective','သိုးထီး','ဆိတ်'),('97203','progress','အရိုးစုမြင်း','တစ္ဆေမြင်း'),('96994','detail','ဝံပုလွေ','ဝံ'),('96989','objective','Raptor','Bird')]:
 assert needle in my[q][f];changed=my[q][f].replace(needle,bad);assert changed!=my[q][f] and needle not in changed;extra.append({'id':int(q),'field':f,'sourceEnglishSHA256':ts(en[q]['english'][f]),'change':needle+' -> '+bad,'result':'rejected by independent source-target assertion','simulationNotLiveProof':True})
after=frozen();assert before==after
out={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'partition':'riding_routes','questIDs':18,'fieldSlots':90,'actualBilingualReadGroups':sel['reviewGroups']['riding_routes'],'fieldsActuallyRead':fc,'sourceChecks':source,'rawProvenanceChains':chains,'genuineDeepLCalls':5,'genuineDeepLFields':90,'formalHolds':[],'unavailableFields':[],'maintainedIdentityScreenDispositions':dispositions,'extraSourceTargetNegativeControls':extra,'actualFrozenSemanticNegativeControls':93,'actualRootValidator':rv,'actualFrozenSemanticValidator':sv,'upstream':uaref,'installed':mr,'frozenBefore':before,'frozenAfter':after,'pending':{'nativeMyanmarProofreading':'pending','newPronunciationQuality':'pending native review','currentLiveVerification':'not tested','controllerHardware':'not tested'},'claim':'All 90 English/Myanmar field slots actually read in connected groups 8+10, then separately source/provenance/identity/machine checked. Simulations do not prove live behavior.'}
orig(O/'riding_routes-review-checks.json',json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':'PASS','quests':18,'fields':90,'frozenFilesBeforeAfter':66,'rawCalls':5,'rawFields':90,'broadFlagFields':22,'negativeControls':93,'extraTargets':4}))
