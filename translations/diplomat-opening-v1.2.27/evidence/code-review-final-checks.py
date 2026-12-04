from pathlib import Path
import sys, json, hashlib, subprocess, datetime, zipfile, copy
from lupa.lua51 import LuaRuntime
ROOT=Path(r'C:/Users/edwar/Documents/Codex/2026-11-05/what-is-our-latest-wow-addon')
R=ROOT/'work/Myanmar-Forever-v1.2.27'
W=ROOT/'work/diplomat-opening-2026-12-04'
OUT=W/'independent-review'
BASE='bb5750a69c0fdcd01cff6cd3f230b297ce06a5f6'
sys.path.insert(0,str(R/'tools'))
import build_release as b
import honorific_runtime as h
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
report={'result':'IN_PROGRESS','startedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'scope':'Independent code/integration review; actual Lua5.1 modules with synthetic NPC APIs, not live-client verification.','checks':{}}
def save(name,data):
    (OUT/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def run(args,cwd=R):
    proc=subprocess.run(args,cwd=cwd,capture_output=True,text=True,encoding='utf8')
    return {'command':list(map(str,args)),'cwd':str(cwd),'exitCode':proc.returncode,'stdout':proc.stdout,'stderr':proc.stderr}
freezePath=W/'implementation/implementation-freeze.json'
assert sha(freezePath)=='1466f7e3245fa23e4e9f40ce65dfe0b1089fe6c2220fb51c2b494b10cc8cfc3f'
freeze=read(freezePath)
for section in ('sourceSHA256','releaseInputSHA256'):
    for path,expected in freeze[section].items():assert sha(R/path)==expected,(section,path)
for path,expected in freeze['preservedBASEFiles'].items():assert sha(b.BASE/path)==expected,('BASE',path)
for path,expected in freeze['receipts'].items():assert sha(W/'implementation'/path)==expected,('receipt',path)
diff=run(['git','diff','--name-only',BASE]);assert diff['exitCode']==0
assert set(diff['stdout'].splitlines())=={'tools/build_release.py','tools/test_build_release.py'}
canon=subprocess.check_output(['git','show',BASE+':tools/release_tests.lua'],cwd=R)
assert (R/'tools/release_tests.lua').read_bytes().replace(b'\r\n',b'\n')==canon
report['checks']['freezeAndPreservation']={'result':'PASS','freezeSHA256':sha(freezePath),'sourceSHA256':freeze['sourceSHA256'],'frozenReleaseInputs':len(freeze['releaseInputSHA256']),'preservedBASEFiles':len(freeze['preservedBASEFiles']),'trackedDiff':diff['stdout'].splitlines(),'historicalReleaseTestsCanonicalSHA256':hashlib.sha256(canon).hexdigest(),'historicalReleaseTestsRawSHA256':sha(R/'tools/release_tests.lua')}
manifest=b.read(R/'releases/1.2.27.json');prior=b.read(R/'releases/1.2.26.json')
current=b.compose(manifest);previous=b.compose(prior)
drafts,rows,baseline,overrides,packs,holds=current
old,oldrows,*_=previous
assert set(old)==set(drafts) and oldrows==rows
changes=[{'id':int(qid),'field':field,'beforeSHA256':b.text_sha(text),'afterSHA256':b.text_sha(drafts[qid][field])} for qid,q in old.items() for field,text in q.items() if text!=drafts[qid][field]]
assert changes==[{'id':1274,'field':'detail','beforeSHA256':None,'afterSHA256':h.FINAL_SHA}],changes
assert sum(bool(x) for q in old.values() for x in q.values())==9974
assert sum(bool(x) for q in drafts.values() for x in q.values())==9975
pack=read(R/h.PACK/'pack.json')
assert set(pack['pronunciations'])=={'Bishop DeLavey','Stormwind Keep','Sir','Madam'}
assert set(pack['annotationExceptions'])=={'1274'} and set(pack['annotationExceptions']['1274'])=={'detail'} and set(pack['annotationExceptions']['1274']['detail'])=={'sir','madam'}
labels=h.load_labels(manifest)
report['checks']['composition']={'result':'PASS','questIDs':len(drafts),'identicalRowsAndAliases':len(rows),'comparedPriorFields':sum(len(q) for q in old.values()),'onlyChanges':changes,'translatedFieldsBefore':9974,'translatedFieldsAfter':9975,'honorificLabels':labels,'pronunciationKeys':list(pack['pronunciations'])}
addon=W/'implementation/build-v1.2.27-forward-compatible/Myanmar_Forever_NorthshireTest'
validation=addon.parent/'validation.json';archive=addon.parent/'MyanmarForever_v1.2.27.zip'
assert sha(validation)==freeze['validationSHA256'] and sha(archive)==freeze['zipSHA256']
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert set(z.namelist())==set(freeze['packageEntrySHA256'])
    for name,expected in freeze['packageEntrySHA256'].items():
        body=z.read(name)
        assert hashlib.sha256(body).hexdigest()==expected and body==(addon.parent/name).read_bytes(),name
source=(b.BASE/'QuestBridge.lua').read_text(encoding='utf8')
anchor='  local record=token and labels[token]\n'
patch='''  local record=token and labels[token]
  if not record and kind=="race" then
    local raceID=read(function() local _,_,id=fn("player"); return id end)
    if raceID==95 or raceID==96 then record=labels.Skyborne end
    if not record and (raw=="High Order Skyborne" or raw=="Windshaper Skyborne") then record=labels.Skyborne end
  end
'''
assert source.count(anchor)==1
expectedBridge=h.patched_bridge_source(source.replace(anchor,patch).replace('Myanmar | Draft translation','Myanmar | Translation').encode(),manifest)
assert (addon/'QuestBridge.lua').read_bytes()==expectedBridge
assert (addon/'TermIntroductions.lua').read_bytes()==h.patched_term_source((b.BASE/'TermIntroductions.lua').read_bytes(),manifest)
builder=(b.BASE/'BuildSource/build.py').read_text(encoding='utf8').replace("VERSION='0.6.2-beta-candidate'","VERSION='1.2.27'")
assert (addon/'BuildSource/build.py').read_bytes()==h.patched_builder_source(builder.encode(),manifest)
assert len(h.expected_labels((b.BASE/'BuildSource/build.py').read_bytes(),manifest))==5
report['checks']['candidatePackage']={'result':'PASS','validationSHA256':sha(validation),'zipSHA256':sha(archive),'zipBytes':archive.stat().st_size,'entries':len(freeze['packageEntrySHA256']),'exactGeneratedBuilderAndBridgeAndTermTransforms':True}
unit=run([sys.executable,'-B','-X','utf8','-m','unittest','discover','-s','tools','-p','test_*.py'])
save('code-review-final-python-tests.json',unit)
assert unit['exitCode']==0 and 'Ran 41 tests' in unit['stderr'],unit
report['checks']['pythonUnitTests']={'result':'PASS','receipt':'code-review-final-python-tests.json','stderr':unit['stderr']}
for version,path,values in [('1.2.27',addon,current),('1.2.26',ROOT/'work/morning-2026-11-29/build-v1.2.26/Myanmar_Forever_NorthshireTest',previous)]:
    dd,rr,bb,oo,pp,hh=values
    mm=manifest if version=='1.2.27' else prior
    vv=b.verify(path,dd,bb,oo,mm,pp,hh)
    save('code-review-final-verify-'+version+'.json',vv)
    assert len(vv['luaRegressionGroups'])==(71 if version=='1.2.27' else 66)
    report['checks']['fullVerifier'+version]={'result':vv['result'],'questIDs':vv['questIDs'],'translatedFields':vv['translatedFields'],'dialogueStates':vv['dialogueStates'],'luaRegressionGroups':len(vv['luaRegressionGroups']),'receipt':'code-review-final-verify-'+version+'.json','termRuntimeHashes':vv['termRuntimeHashes']}
# Independently rerun the exact green suite and the three required red cases.
probe=W/'implementation/opening_feature_probe.py'
for label,path,extra in [('green',addon,[]),('red',ROOT/'work/morning-2026-11-29/build-v1.2.26/Myanmar_Forever_NorthshireTest',['--red'])]:
    result=run([sys.executable,'-B','-X','utf8',str(probe),'--addon',str(path),*extra])
    receipt=json.loads(result['stdout'])
    assert result['exitCode']==(0 if label=='green' else 1)
    assert all(x['result']==('PASS' if label=='green' else 'FAIL') for x in receipt['tests'])
    save('code-review-final-feature-'+label+'.json',result)
    report['checks']['feature'+label]={'result':'PASS','observedExitCode':result['exitCode'],'cases':len(receipt['tests']),'receipt':'code-review-final-feature-'+label+'.json'}
# Extra integration probes intentionally differ from author fixtures.
harness=(b.BASE/'BuildSource/tests.lua').read_text(encoding='utf8').split('-- Simulate a cold client')[0]
extra='''
coldLayout=false
local function reset()
  command('hide');fire('QUEST_FINISHED');flush();questID=1274
  MMNorthshireTermSeen={version=1,seen={}};A.TermIntroductions.Invalidate()
  titleOverride=nil;titleUnavailable=false;titleError=false;issecretvalue=nil
end
local function failClosed()
  assert(not A.window:IsShown(),'Unsafe extra-probe reader displayed')
  assert(MMNorthshireCaptures[1274].states.detail.translationFallback=='identity_unavailable','Extra-probe missing sanitized refusal')
  assert(next(MMNorthshireTermSeen.seen)==nil,'Extra-probe consumed history')
end
-- Unavailable first identity stays refused even if a second getter call would succeed.
reset();local calls=0;UnitSex=function() calls=calls+1;if calls>1 then return 2 end end
fire('QUEST_DETAIL');flush();failClosed();assert(calls==1,'Refused event reread identity')
-- Available first identity remains one consistent event snapshot.
reset();calls=0;UnitSex=function() calls=calls+1;if calls==1 then return 3 end end
fire('QUEST_DETAIL');flush();assert(calls==1 and A.window:IsShown())
assert(shown.text:find(A.labels.madam,1,true),'Snapshot lost known female honorific')
-- Each missing generated label must refuse safely, for its corresponding identity.
local sir,madam=A.labels.sir,A.labels.madam
reset();A.labels.sir=nil;UnitSex=function() return 2 end;fire('QUEST_DETAIL');flush();failClosed();A.labels.sir=sir
reset();A.labels.madam=nil;UnitSex=function() return 3 end;fire('QUEST_DETAIL');flush();failClosed();A.labels.madam=madam
-- Source-state/title precedence remains higher than runtime identity in manual capture.
reset();UnitSex=function() return nil end;titleOverride='The Missing Diplomat?';fire('QUEST_DETAIL');flush();command('capture')
assert(MMNorthshireCaptures[1274].states.detail.translationFallback=='title_mismatch')
questID=1267;titleOverride=nil;command('capture')
assert(MMNorthshireCaptures[1267].states.detail.translationFallback=='state_absent_or_held')
print('PASS: independent nil-to-known/known-to-nil one-read snapshots; missing label refusal; manual title/held-state precedence.')
'''
lua=LuaRuntime(unpack_returned_tuples=True,register_eval=False,register_builtins=False)
lua.globals().ADDON_DIR=str(addon);logs=[];lua.globals().print=lambda *s:logs.append(' '.join(map(str,s)))
lua.execute(harness+'\n'+extra)
save('code-review-final-extra-integration.json',{'result':'PASS','logs':logs,'probeSourceSHA256':hashlib.sha256(extra.encode()).hexdigest()})
report['checks']['independentNegativeIntegration']={'result':'PASS','receipt':'code-review-final-extra-integration.json','cases':['unavailable-to-known identity snapshot','known-to-unavailable identity snapshot','missing male label refusal','missing female label refusal','manual title precedence','manual held-field precedence']}
# Ensure independent review did not mutate any frozen input.
for section in ('sourceSHA256','releaseInputSHA256'):
    for path,expected in freeze[section].items():assert sha(R/path)==expected,(section,path)
assert sha(freezePath)=='1466f7e3245fa23e4e9f40ce65dfe0b1089fe6c2220fb51c2b494b10cc8cfc3f'
# The compatibility correction must preserve its entire original source/review/package evidence.
history=W/'implementation/history/initial-candidate-a0068577289b'
assert sha(history/'implementation-freeze.json')=='a0068577289b9e7930ef62b57810b711dd84e8469f6e2e7c2156954072acc123'
initial=read(history/'implementation-freeze.json')
assert initial['releaseInputSHA256']==freeze['releaseInputSHA256']
assert sha(history/'history-manifest.json')==freeze['historyManifestSHA256']
for relative,expected in read(history/'history-manifest.json')['filesSHA256'].items():assert sha(history/relative)==expected,relative
assert sha(OUT/'code.json')=='59a37638693b738b57adc02daac8082545780d76b1319c96ed7e0519f7930d0d'
assert sha(OUT/'code-review-forward-compatibility.json')=='8616ecf951e6030c3d4b9bf2e27576f84a871b6ea2c92be717beae67245ce742'
oldAddon=Path(initial['candidatePath'])/b.BASE.name
for relative,expected in freeze['runtimeAndCatalogBytesUnchangedFromInitialCandidate'].items():
    assert sha(addon/relative)==sha(oldAddon/relative)==expected
assert sha(Path(initial['candidatePath'])/'MyanmarForever_v1.2.27.zip')==initial['zipSHA256']
assert sha(Path(initial['candidatePath'])/'validation.json')==initial['validationSHA256']
import difflib
sourceDiff={}
for relative in ('tools/build_release.py','tools/test_build_release.py','tools/honorific_runtime.py','tools/honorific_tests.lua'):
    before=(history/'source'/relative).read_text(encoding='utf8');after=(R/relative).read_text(encoding='utf8')
    if before!=after:sourceDiff[relative]=''.join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile='initial/'+relative,tofile='corrected/'+relative))
assert set(sourceDiff)=={'tools/test_build_release.py','tools/honorific_runtime.py'}
save('code-review-final-correction-diff.json',sourceDiff)
from fontTools.ttLib import TTFont
oldFont=TTFont(oldAddon/'fonts/NorthshireShaped.ttf');newFont=TTFont(addon/'fonts/NorthshireShaped.ttf')
assert set(oldFont.keys())==set(newFont.keys())
changedTables=[tag for tag in oldFont.keys() if tag!='GlyphOrder' and oldFont.getTableData(tag)!=newFont.getTableData(tag)]
assert changedTables==['head'],changedTables
oldHead=vars(oldFont['head']);newHead=vars(newFont['head'])
changedHead=[key for key in set(oldHead)|set(newHead) if oldHead.get(key)!=newHead.get(key)]
assert set(changedHead)<={'modified','created','checkSumAdjustment'},changedHead
report['checks']['correctionPreservation']={'result':'PASS','frozenReleaseInputsUnchanged':19,'historicalEvidenceFiles':len(read(history/'history-manifest.json')['filesSHA256']),'initialCodeReviewSHA256':sha(OUT/'code.json'),'historicalP1FindingSHA256':sha(OUT/'code-review-forward-compatibility.json'),'onlyChangedImplementationFiles':list(sourceDiff),'runtimeAndCatalogBytesUnchanged':freeze['runtimeAndCatalogBytesUnchangedFromInitialCandidate'],'rebuiltFontChangedTables':changedTables,'rebuiltFontChangedHeadFields':changedHead,'fontGlyphAndCmapTablesUnchanged':True}

report['result']='PASS';report['finishedAtUTC']=datetime.datetime.now(datetime.timezone.utc).isoformat()
save('code-review-final-checks.json',report)
print(json.dumps({'result':report['result'],'checks':report['checks'],'receipt':str(OUT/'code-review-final-checks.json')},ensure_ascii=False,indent=2))