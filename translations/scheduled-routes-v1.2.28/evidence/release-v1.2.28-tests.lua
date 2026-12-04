
-- 4December morning: exact new-ID state and source-identity regressions.
if A.quests[538] and A.quests[92489] and A.quests[1361] then
  debugCommand('on')
  if A.debugButtons.auto.text=='Auto: OFF' then clickDebug('auto') end
  debugCommand('off');titleOverride=nil;titleUnavailable=false;titleError=false;titleSecret=false
  logTitleOverride=nil;logTitleUnavailable=false;fontFailure=false;coldLayout=false
  for _,id in ipairs({538,635,655,671,672,674,675,676,677,681,503,506,510,511,514,525,533,657,658,659,92489,92432,92456,92457,92458,92459,92434,96984,96986,96987,96988,97287,1370,1371,5741,92754,92755,92814,92817,92818,97265,1361,1362,1367,1368,1369,1382,1384,1385,1386}) do
    local q=assert(A.quests[id]);assert(q.title and q.en,'4December quest identity missing:'..id)
    questID=id
    for event,field in pairs({QUEST_DETAIL='detail',QUEST_PROGRESS='progress',QUEST_COMPLETE='complete'}) do
      fire(event);flush()
      assert(A.window:IsShown()==(q[field]~=nil),'4December exactID/state routing:'..id..'/'..field)
      local state=assert(MMNorthshireCaptures[id].states[field])
      assert(state.title==q.en and state.titleMatch==true,'4December exact title capture:'..id)
      if q[field]==nil then assert(state.translationFallback=='state_absent_or_held','4December null state fallback:'..id..'/'..field) end
    end
    titleOverride=q.en..' [UNMATCHED SOURCE TITLE]';fire('QUEST_DETAIL');flush()
    assert(not A.window:IsShown(),'4December wrongtitle accepted:'..id)
    assert(MMNorthshireCaptures[id].states.detail.translationFallback=='title_mismatch','4December wrongtitle fallback:'..id)
    titleOverride=nil
  end
  questID=0;fire('QUEST_FINISHED')
  print('PASS:4DecemberMorning50 records,150 exact dialogue states and50 wrong-title controls.')
end
if A.quests[538] and A.quests[92489] and A.quests[1361] then
  for _,c in ipairs({{538,"objective",{"Loremaster Dibbs","Southshore"}},{681,"objective",{"Syndicate Highwaymen","Syndicate Mercenaries","Captain Nials","Refuge Pointe"}},{676,"objective",{"Boulderfist Ogres","Boulderfist Enforcers","Drum Fel","Hammerfall","Arathi Highlands"}},{677,"objective",{"Witherbark Axe Throwers","Headhunters","Witch Doctors","Drum Fel","Hammerfall"}},{671,"objective",{"Bloodstone Amulets","Tor'gan","Hammerfall"}},{635,"detail",{"Arathi"}},{655,"objective",{"Tor'gan","Hammerfall"}},{672,"objective",{"Highland Raptor Eyes","Highland Striders","Highland Thrashers","Tor'gan","Hammerfall"}},{674,"objective",{"Raptor Talon Amulet","Gor'mul"}},{675,"objective",{"Tor'gan"}},{659,"objective",{"Quae","Kinelory","Go'Shek Farm","Arathi Highlands"}},{658,"objective",{"Forsaken Courier","Sealed Folder","Quae","Go'Shek Farm"}},{657,"objective",{"Kinelory"}},{533,"objective",{"Gol'dir","Krusk","Tarren Mill"}},{503,"objective",{"Gol'dir","Krusk","Tarren Mill"}},{506,"objective",{"Gol'dir","Krusk","Tarren Mill"}},{510,"objective",{"Foreboding Plans","Magistrate Maleb","Southshore"}},{511,"objective",{"Encrypted Letter","Loremaster Dibbs","Southshore"}},{514,"objective",{"Cleverly Encrypted Letter","Prospector Stormpike","Ironforge"}},{525,"objective",{"Decrypted Letter","Magistrate Maleb","Southshore"}},{92489,"objective",{"Mana Elemental","City of Dalaran","High Sorcerer Andromath","Stormwind City"}},{92432,"objective",{"Image of Archmage Modera","City of Dalaran"}},{92456,"objective",{"Fel Infused Blossom","City of Dalaran","Shylamiir","Stormwind City"}},{92457,"objective",{"Seeking Remnants","Saturated Remnants","Mana Echoes","Archmage Modera","City of Dalaran","Dalaran"}},{92458,"objective",{"Arcane Mote","Image of Archmage Modera","City of Dalaran"}},{92459,"objective",{"Archmage Celindra","City of Dalaran"}},{92434,"objective",{"Dalaran","Lordamere Lake"}},{96984,"objective",{"Arcane Mote","City of Dalaran","Magus Wordeen Voidglare","Tarren Mill"}},{96986,"objective",{"Atrexis the Grave Knight","City of Dalaran","Melisara","Tarren Mill"}},{96987,"objective",{"The Founding of Dalaran","City of Dalaran","Rexxie Copperclutch"}},{96988,"objective",{"Cracked Sentry Cores","City of Dalaran","Doctor Martin Felben","Undercity"}},{97287,"objective",{"Image of Archmage Modera","Dalaran"}},{1361,"objective",{"Regthar Deathgate"}},{1362,"objective",{"Felgur Twocuts","Ghost Walker Post","Desolace"}},{1367,"objective",{"Magram","Friendly","Warug"}},{1368,"objective",{"Gelkis","Friendly","Uthek the Wise"}},{1369,"objective",{"Magram","Warug","Broken Tears"}},{1382,"objective",{"Gelkis","Uthek the Wise"}},{1384,"objective",{"Gelkis","Uthek the Wise","Crude Charms"}},{1385,"objective",{"Magram","Warug"}},{1386,"objective",{"Kolkar Centaurs","Kolkar Scouts","Kolkar Maulers","Warug"}},{1370,"objective",{"Crudely Dried Meat","Uthek the Wise","Gelkis Village"}},{1371,"objective",{"Advanced Target Dummy","Warug","Magram"}},{5741,"objective",{"Sceptre of Light","Azore Aldamort","Ethel Rethor"}},{92754,"objective",{"Greater Shadow Protection Potions","Mirda","Magram"}},{92755,"objective",{"Greater Mystic Essences","Halea","Gelkis"}},{92814,"objective",{"White Bandit Mask","Molkar","Gelkis"}},{92817,"objective",{"Barbaric Harness","Talra","Gelkis"}},{92818,"objective",{"Massive Iron Axes","Grolkar","Magram"}},{97265,"objective",{"Hatefury satyr","Sargeron","Aka'rai","Shadowprey Village"}}}) do
    local t=assert(A.quests[c[1]][c[2]],'4December source contract field missing'):lower()
    for _,term in ipairs(c[3]) do assert(t:find(term:lower(),1,true),'4December source target lost:'..c[1]..'/'..term) end
  end
  for _,r in ipairs({{538,"progress"},{635,"progress"},{655,"progress"},{675,"progress"},{659,"progress"},{657,"progress"},{506,"progress"},{92489,"progress"},{92432,"progress"},{96986,"progress"},{96987,"progress"},{96987,"complete"},{1361,"progress"},{1362,"progress"},{97265,"progress"}}) do assert(not A.quests[r[1]][r[2]],'4December invented source state:'..r[1]..'/'..r[2]) end
  for _,r in ipairs({{511,"progress"}}) do assert(not A.quests[r[1]][r[2]],'4December held source field enabled:'..r[1]..'/'..r[2]) end
  assert(A.quests[92458].en==A.quests[96984].en and A.quests[92458].objective~=A.quests[96984].objective,'Faction Heart of Disruption variants collapsed')
  assert(A.quests[672].en==A.quests[674].en and A.quests[674].en==A.quests[675].en,'Raising Spirits IDs changed')
  assert(A.quests[659].en==A.quests[658].en and A.quests[658].en==A.quests[657].en,'New Plague IDs changed')
  assert(A.quests[1367].detail~=A.quests[1368].detail and A.quests[1367].objective~=A.quests[1368].objective,'Opposed centaur allegiances collapsed')
  assert(A.quests[1274].detail and not A.quests[1267].detail,'Existing Diplomat restored/held scope changed')
  questID=0;titleOverride=nil;fire('QUEST_FINISHED')
  print('PASS:4December source targets,distinct faction/chain steps,unavailable states and preserved Diplomat scope.')
end
