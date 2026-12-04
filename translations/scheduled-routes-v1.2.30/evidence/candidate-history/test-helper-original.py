from pathlib import Path
import json,hashlib
W=Path(__file__).resolve().parent;R=W.parent/'Myanmar-Forever-v1.2.30';read=lambda p:json.loads(p.read_text(encoding='utf8'))
pack=read(R/'translations/scheduled-routes-v1.2.30/pack.json');source=read(R/'translations/scheduled-routes-v1.2.30/english-sources.json');primaryContracts=read(W/'identity-contracts.json')['contracts'];assert len(primaryContracts)==50;contracts=primaryContracts+read(W/'identity-contracts.json').get('additionalContracts',[])
rows=[];unicodeContracts=[]
for c in contracts:
 q=str(c['id']);f=c['field'];en=source[q]['english'][f];my=pack['drafts'][q][f]
 assert en and my and all(t.casefold() in en.casefold() for t in c.get('englishTerms',c['terms'])) and all(t.casefold() in my.casefold() for t in c['terms'])
 terms=[t for t in c['terms'] if t.isascii()] or [t for t in c.get('englishTerms',[]) if t.isascii() and t.casefold() in my.casefold()]
 if not terms:terms=[t for t,v in pack['pronunciations'].items() if t.isascii() and t.casefold() in en.casefold() and (t+' ('+v+')') in my]
 if terms:rows.append([c['id'],f,terms])
 else:unicodeContracts.append(c)
# Unicode-only clue contracts are checked before encoding, and actual per-ID renderer
# state checks below still cover them. Do not demand an unexpanded marker string.
j=lambda v:json.dumps(v,ensure_ascii=False)
ids=','.join(pack['drafts']);matrix=','.join('{'+str(q)+','+j(f)+',{'+','.join(j(t) for t in ts)+'}}' for q,f,ts in rows)
absent=','.join('{'+q+','+j(f)+'}' for q,fs in source.items() for f,t in fs['english'].items() if f!='title' and t is None)
holds=','.join('{'+str(h['id'])+','+j(h['field'])+'}' for h in pack['heldFields'])
suite=r'''
-- 5December morning: exact new-ID state and source-identity regressions.
if A.quests[540] and A.quests[1218] and A.quests[581] then
  debugCommand('on')
  if A.debugButtons.auto.text=='Auto: OFF' then clickDebug('auto') end
  debugCommand('off');titleOverride=nil;titleUnavailable=false;titleError=false;titleSecret=false
  logTitleOverride=nil;logTitleUnavailable=false;fontFailure=false;coldLayout=false
  for _,id in ipairs({IDS}) do
    local q=assert(A.quests[id]);assert(q.title and q.en,'5December quest identity missing:'..id)
    questID=id
    for event,field in pairs({QUEST_DETAIL='detail',QUEST_PROGRESS='progress',QUEST_COMPLETE='complete'}) do
      fire(event);flush()
      assert(A.window:IsShown()==(q[field]~=nil),'5December exactID/state routing:'..id..'/'..field)
      local state=assert(MMNorthshireCaptures[id].states[field])
      assert(state.title==q.en and state.titleMatch==true,'5December exact title capture:'..id)
      if q[field]==nil then assert(state.translationFallback=='state_absent_or_held','5December null state fallback:'..id..'/'..field) end
    end
    titleOverride=q.en..' [UNMATCHED SOURCE TITLE]';fire('QUEST_DETAIL');flush()
    assert(not A.window:IsShown(),'5December wrongtitle accepted:'..id)
    assert(MMNorthshireCaptures[id].states.detail.translationFallback=='title_mismatch','5December wrongtitle fallback:'..id)
    titleOverride=nil
  end
  questID=0;fire('QUEST_FINISHED')
  print('PASS:5DecemberMorning50 records,150 exact dialogue states and50 wrong-title controls.')
end
if A.quests[540] and A.quests[1218] and A.quests[581] then
  for _,c in ipairs({MATRIX}) do
    local t=assert(A.quests[c[1]][c[2]],'5December source contract field missing'):lower()
    for _,term in ipairs(c[3]) do assert(t:find(term:lower(),1,true),'5December source target lost:'..c[1]..'/'..term) end
  end
  for _,r in ipairs({ABSENT}) do assert(not A.quests[r[1]][r[2]],'5December invented source state:'..r[1]..'/'..r[2]) end
  for _,r in ipairs({HOLDS}) do assert(not A.quests[r[1]][r[2]],'5December held source field enabled:'..r[1]..'/'..r[2]) end
  assert(A.quests[540].en=='Preserving Knowledge' and A.quests[542].en=='Return to Milton','Captured knowledge handoff IDs changed')
  assert(A.quests[1286].en==A.quests[1287].en and A.quests[1286].objective~=A.quests[1287].objective,'Deserters same-title task steps collapsed')
  assert(A.quests[1222].en==A.quests[1270].en and not A.quests[1222].detail and not A.quests[1270].detail,'Stinky faction identities/unsupported buddy-lady holds changed')
  assert(A.quests[1222].progress,'Supported secondary Stinky progress absent')
  assert(A.quests[1274].detail and not A.quests[1267].detail and not A.quests[679].objective and not A.quests[511].progress,'Existing source/runtime hold scope changed')
  local q=assert(A.quests[470]);assert(q.complete and q.progress,'Wetlands completion fill or prior progress changed')
  local originalName=UnitName;UnitName=function() return 'Test%Hero' end
  local prefix=assert(q.complete:match('^(.-)<name>'));assert(#prefix>0,'Wetlands source prefix missing')
  local _,nameEnd=q.complete:find('<name>',1,true)
  local stage=assert(q.complete:match('(<[^>]+>)',nameEnd+1),'Resolved bag-emptying stage absent')
  questID=470;fire('QUEST_COMPLETE');flush()
  assert(A.window:IsShown() and shown.text:find(prefix,1,true) and shown.text:find('Test%Hero',1,true),'Wetlands completion literal player name failed')
  assert(shown.text:find(stage,1,true),'Resolved bag-emptying stage not rendered')
  assert(not shown.text:find('<name>',1,true) and MMNorthshireCaptures[470].states.complete.titleMatch and not MMNorthshireCaptures[470].states.complete.translationFallback,'Wetlands marker/capture mismatch')
  questID=470;fire('QUEST_PROGRESS');flush();assert(A.window:IsShown(),'Existing Wetlands progress hidden after fill')
  UnitName=originalName
  questID=0;titleOverride=nil;fire('QUEST_FINISHED')
  print('PASS:5December morning source targets,distinct faction/chain steps,source absences and source-resolved Wetlands completion.')
end
'''.replace('IDS',ids).replace('MATRIX',matrix).replace('ABSENT',absent).replace('HOLDS',holds)
p=R/'tools/release_tests.lua';original=p.read_text(encoding='utf8');assert 'PASS:5DecemberMorning50 records' not in original
historical=(W.parent/'Myanmar-Forever-v1.2.29/tools/release_tests.lua').read_text(encoding='utf8');assert original==historical
# Preserve historical470-null behavior on older catalogs; allow only the new reviewed540+470 route composition.
old1="    assert(not A.window:IsShown() and MMNorthshireCaptures[h[1]].states[h[2]].translationFallback~=nil,'Held branch lost English fallback/capture')"
new1="    if h[1]==470 and h[2]=='complete' and A.quests[540] then assert(A.window:IsShown() and not MMNorthshireCaptures[470].states.complete.translationFallback,'Resolved470completion lost live routing') else \n"+old1+" end"
old2="for _,h in ipairs({{874,\"detail\"},{455,\"progress\"},{470,\"complete\"},{484,\"objective\"},{541,\"objective\"}}) do assert(not A.quests[h[1]][h[2]],'Source-conflicting state refilled:'..h[1]..'/'..h[2]) end"
new2="for _,h in ipairs({{874,\"detail\"},{455,\"progress\"},{470,\"complete\"},{484,\"objective\"},{541,\"objective\"}}) do if h[1]==470 and h[2]=='complete' and A.quests[540] then assert(A.quests[470].complete,'Reviewed470completion missing') else assert(not A.quests[h[1]][h[2]],'Source-conflicting state refilled:'..h[1]..'/'..h[2]) end end"
assert original.count(old1)==original.count(old2)==1
updated=original.replace(old1,new1).replace(old2,new2)
assert updated.replace(new1,old1).replace(new2,old2)==historical
p.write_text(updated+suite,encoding='utf8',newline='\n');(W/'release-v1.2.30-tests.lua').write_text(suite,encoding='utf8',newline='\n')
(W/'new-routing-test-source.json').write_text(json.dumps({'result':'Prepared; actual build verifier must run','priorNormalizedSHA256':hashlib.sha256(historical.encode()).hexdigest(),'newSourceSHA256':hashlib.sha256(p.read_bytes()).hexdigest(),'newSuiteSHA256':hashlib.sha256(suite.encode()).hexdigest(),'newIDs':50,'dialogueCases':150,'wrongTitleControls':50,'runtimeASCIIIdentityContracts':len(rows),'unicodePreencodingContracts':len(unicodeContracts),'priorAssertionsPreservedExceptTwoGuarded470SourceResolutionProbes':True,'historical470ProbeGuards':{'condition':'only470.complete when newlyreviewed540exists','allOtherHolds':'unchanged'},'old1274holdProbeStillSingleExactAnchor':original.count('for _,r in ipairs({{1274,"detail"}}) do')==1},indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'newLuaGroups':2,'newDialogueStateCases':150,'wrongTitleControls':50,'runtimeIdentityContracts':len(rows),'UnicodePreencodingContracts':len(unicodeContracts)}))