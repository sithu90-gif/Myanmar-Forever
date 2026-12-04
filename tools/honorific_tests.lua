-- Feature-only NPC-pipeline tests; synthetic APIs are not live verification.
-- Appended to the preserved mocks; no production translation or identity data.
do
  local T=A.TermIntroductions
  local oldSex,oldName,oldSecret=UnitSex,UnitName,issecretvalue
  local old7=A.quests[7]
  local function fresh()
    debugCommand('on')
    if A.debugButtons.auto.text=='Auto: OFF' then clickDebug('auto') end
    debugCommand('off');command('hide');fire('QUEST_FINISHED');flush()
    titleOverride=nil;titleUnavailable=false;titleError=false;titleSecret=false
    logTitleOverride=nil;logTitleUnavailable=false;fontFailure=false;coldLayout=false
    UnitName=function() return 'Test%Hero' end
    UnitSex=function() return 2 end
    issecretvalue=function(value) return titleSecret and type(value)=='string' and value==GetTitleText() end
    MMNorthshireTermSeen={version=1,seen={}};T.Invalidate()
    shown={}
  end
  local function liveShow(id,event)
    questID=id;fire(event or 'QUEST_DETAIL');flush()
  end
  local function emptySeen()
    assert(next(MMNorthshireTermSeen.seen)==nil,'Honorific refusal/preview consumed term history')
  end
  local function savedState(id,stage)
    return MMNorthshireCaptures[id].states[stage or 'detail']
  end
  local function refused(reason)
    assert(not A.window:IsShown(),'Unsafe honorific reader displayed')
    assert(savedState(1274).translationFallback==reason,'Missing sanitized honorific fallback')
    emptySeen()
  end
  local function opening(sex,expected,opposite)
    fresh();UnitSex=function() return sex end
    liveShow(1274)
    assert(A.window:IsShown(),'Quest1274 opening reader remains hidden because detail is held/nil')
    assert(shown.text:find(expected,1,true),'Correct encoded honorific missing from actual NPC offer path')
    assert(not shown.text:find(opposite,1,true),'Opposite honorific leaked into opening')
    assert(not shown.text:lower():find('<sir/madam>',1,true),'Unsupported honorific marker remains unexpanded in actual offer path')
    assert(not shown.text:find('?',1,true),'Honorific was replaced with unknown identity')
    assert(shown.title==A.quests[1274].en and shown.text:find(A.quests[1274].title,1,true),'Opening title missing')
    if A.quests[1274].objective then assert(shown.text:find(A.quests[1274].objective,1,true),'Opening objective missing') end
    local state=savedState(1274)
    assert(state.title==A.quests[1274].en and state.titleMatch==true and state.translationFallback==nil,'Opening capture identity/state differs')
    assert(state.detail=='Live English detail','Original English capture was changed')
    assert(not state.sex and not state.honorific and not state.name,'Identity persisted in capture')
    assert(not MMNorthshireTermSeen.sex and not MMNorthshireTermSeen.honorific and not MMNorthshireTermSeen.name,'Identity persisted in history')
  end
  if HONORIFIC_PROBE_MODE=='marker_male' or HONORIFIC_PROBE_MODE=='marker_female' then
    -- Isolated in-memory test fixture only, never written into any catalog.
    A.quests[1274].detail='<sir/madam>'
    A.labels.sir='Sir (TEST)';A.labels.madam='Madam (TEST)'
  end
  if HONORIFIC_PROBE_MODE=='marker_female' then opening(3,A.labels.madam,A.labels.sir)
  else opening(2,A.labels.sir or 'Sir (TEST)',A.labels.madam or 'Madam (TEST)') end
  if not HONORIFIC_PROBE_MODE then
    opening(3,A.labels.madam,A.labels.sir)
    print('PASS: honorific male/female actual1274 offer/title/objective/capture, encoded labels and original English preservation.')
    for _,case in ipairs({
      {name='nil',fn=function() return nil end},{name='1',fn=function() return 1 end},
      {name='0',fn=function() return 0 end},{name='unknown number',fn=function() return 71 end},
      {name='string',fn=function() return '2' end},{name='table',fn=function() return {} end},
      {name='throwing',fn=function() error('UnitSex unavailable') end},{name='missing'}
    }) do
      fresh();UnitSex=case.fn;liveShow(1274);refused('identity_unavailable')
    end
    for _,mode in ipairs({'secret','checker_error'}) do
      fresh()
      local sentinel=setmetatable({},{__tostring=function() error('Secret identity stringified') end,__concat=function() error('Secret identity concatenated') end})
      UnitSex=function() return sentinel end
      issecretvalue=function(v)
        if rawequal(v,sentinel) then if mode=='checker_error' then error('Secret checker unavailable') end;return true end
        return false
      end
      liveShow(1274);refused('identity_unavailable')
    end
    fresh();MMNorthshireCaptures[1274]=nil;local unsafeCalls=0
    UnitSex=function() unsafeCalls=unsafeCalls+1;return 2 end
    issecretvalue=function() error('Secret checker globally unavailable') end
    liveShow(1274)
    assert(not A.window:IsShown() and MMNorthshireCaptures[1274]==nil and unsafeCalls==0,'Globally throwing secret guard must reject unreadable quest ID before capture/identity')
    emptySeen()
    fresh();UnitSex=nil;MMNorthshireTermSeen='unrestored'
    local result,commit,reason=T.Prepare(1274,'detail',false,{{field='detail',text='<sir/madam>'}},{})
    assert(result==nil and commit==nil and reason=='identity_unavailable' and MMNorthshireTermSeen=='unrestored','Prepare preflight must precede Restore/history')
    result,commit,reason=T.Prepare(7,'detail',false,{{field='detail',text='<sir/madam>'}},{honorific=A.labels.sir})
    assert(result==nil and reason=='unsupported_runtime_marker' and MMNorthshireTermSeen=='unrestored','Unscoped marker must fail before history')
    result,commit,reason=T.Prepare(1274,'detail',true,{{field='title',text='<sir/madam>'}},{honorific=A.labels.sir})
    assert(result==nil and reason=='unsupported_runtime_marker','Wrong field marker accepted')
    print('PASS: nil/unknown/missing/error/secret identity fail closed; preflight precedes history/cache; scoped marker only.')
    fresh();local calls=0
    UnitSex=function() calls=calls+1;return calls%2==1 and 2 or 3 end
    liveShow(1274);assert(calls==1 and shown.text:find(A.labels.sir,1,true) and not savedState(1274).translationFallback,'One event did not share one identity snapshot')
    fire('QUEST_DETAIL');flush();assert(calls==2 and shown.text:find(A.labels.madam,1,true),'Independent event did not refresh identity')
    fresh();UnitSex=nil;liveShow(7);assert(A.window:IsShown(),'Unknown sex blocked an unrelated quest')
    liveShow(1274,'QUEST_COMPLETE');assert(A.window:IsShown() and shown.text:find('Test%Hero',1,true),'Existing1274 name completion changed')
    liveShow(1274,'QUEST_PROGRESS');assert(not A.window:IsShown() and savedState(1274,'progress').translationFallback=='state_absent_or_held','1274 progress invented')
    liveShow(1267);assert(not A.window:IsShown() and savedState(1267).translationFallback=='state_absent_or_held','1267 held offer changed')
    print('PASS: one identity read per event, independent-event refresh and unchanged unrelated/held/completion behavior.')
    for _,mode in ipairs({'mismatch','punctuation','missing','error','secret'}) do
      fresh();UnitSex=nil
      titleOverride=mode=='mismatch' and 'Unrelated quest' or mode=='punctuation' and 'The Missing Diplomat?' or nil
      titleUnavailable=mode=='missing';titleError=mode=='error';titleSecret=mode=='secret'
      liveShow(1274);refused((mode=='mismatch' or mode=='punctuation') and 'title_mismatch' or 'title_unavailable')
    end
    fresh();questID=999999;titleOverride='The Missing Diplomat';fire('QUEST_DETAIL');flush()
    assert(not A.window:IsShown() and savedState(999999).translationFallback=='quest_not_in_catalog','Same title bypassed quest ID')
    fresh();UnitSex=nil;liveShow(1241)
    assert(A.window:IsShown() and savedState(1241).titleMatch and savedState(1241).translationFallback==nil,'Legitimate later same-title ID was forced into1274 honorific policy')
    assert(shown.text:find(A.quests[1241].objective,1,true) and not shown.text:find(A.labels.sir,1,true),'Later same-title quest rendered opening content')
    fresh();questID=1274;fire('QUEST_DETAIL');fire('QUEST_FINISHED');flush();assert(not A.window:IsShown());emptySeen()
    fresh();questID=1274;fire('QUEST_DETAIL');questID=7;fire('QUEST_DETAIL');flush();assert(shown.title==A.quests[7].en,'Superseded callback displayed1274')
    fresh();questID=1274;fire('QUEST_DETAIL');command('hide');flush();assert(not A.window:IsShown());emptySeen()
    fresh();UnitSex=nil;debugCommand('on');clickDebug('auto');debugCommand('off');liveShow(1274);refused('identity_unavailable')
    command('capture');refused('identity_unavailable')
    UnitSex=function() return 3 end;command('toggle')
    assert(A.window:IsShown() and shown.text:find(A.labels.madam,1,true) and savedState(1274).translationFallback==nil,'Current dialogue toggle failed to clear only stale identity refusal')
    fresh();UnitSex=nil;command('1274');assert(not A.window:IsShown());emptySeen()
    UnitSex=function() return 2 end;command('1274');assert(A.window:IsShown());emptySeen()
    fresh();UnitSex=nil;liveShow(1274);titleOverride='Different quest';command('capture');UnitSex=function() return 2 end;command('toggle')
    assert(not A.window:IsShown() and savedState(1274).translationFallback=='title_mismatch','Recovery cleared title failure')
    print('PASS: title/ID/unavailable guards, callback supersession/close, auto-off/manual capture and stateless preview/toggle recovery.')
    fresh();UnitName=function() return 'Hero%|<sir/madam><class>' end
    liveShow(1274,'QUEST_COMPLETE')
    assert(shown.text:find('Hero%||<sir/madam><class>',1,true),'Literal player name was rescanned or escaped unsafely')
    fresh();local original=A.quests[1274].detail
    A.quests[1274].detail=original..' '..A.termGlossary['faction.horde'].short
    fontFailure=true;liveShow(1274);emptySeen()
    fontFailure=false;coldLayout=true;fire('QUEST_DETAIL');flush();emptySeen()
    coldLayout=false;flush();assert(MMNorthshireTermSeen.seen['faction.horde'],'Delayed visible render did not commit existing term lifecycle')
    A.quests[1274].detail=original
    fresh();local bodies,missing=0,0
    for _,id in ipairs({1274,1241,1242,1243,1244,1245,1246,1447,1247,1248,1249,1250,1264,1265,1266,1324,1267}) do
      for event,stage in pairs({QUEST_DETAIL='detail',QUEST_PROGRESS='progress',QUEST_COMPLETE='complete'}) do
        liveShow(id,event);local available=A.quests[id][stage]~=nil
        assert(A.window:IsShown()==available,'Chain fixture routing differs:'..id..'/'..stage)
        if available then bodies=bodies+1 else missing=missing+1 end
        local state=savedState(id,stage)
        assert(state.titleMatch and ((available and state.translationFallback==nil) or (not available and state.translationFallback=='state_absent_or_held')),'Chain fixture capture state differs:'..id..'/'..stage)
      end
    end
    assert(bodies==42 and missing==9,'Expected exactly42 shown+9 absent/held chain fixture states')
    print('PASS: literal percent/pipe/marker-looking names, font/cold-layout history lifecycle;17 chain IDs route42 shown+9 absent/held states (synthetic fixtures only).')
  end
  A.quests[7]=old7;UnitSex,UnitName,issecretvalue=oldSex,oldName,oldSecret
  debugCommand('off');command('hide');fire('QUEST_FINISHED');flush();questID=0;titleOverride=nil;coldLayout=false;fontFailure=false
end
