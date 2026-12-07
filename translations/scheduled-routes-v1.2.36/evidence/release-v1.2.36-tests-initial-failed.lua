
-- 8December morning: new exact-ID/state and distinct race/branch steps.
if A.quests[2951] and A.quests[495] and A.quests[1102] then
  debugCommand('on')
  if A.debugButtons.auto.text=='Auto: OFF' then clickDebug('auto') end
  debugCommand('off');titleOverride=nil;titleUnavailable=false;titleError=false;titleSecret=false
  logTitleOverride=nil;logTitleUnavailable=false;fontFailure=false;coldLayout=false
  for _,id in ipairs({2951,4601,4602,2952,4605,4606,2953,4603,4604,2945,2947,2948,2949,2950,98300,1051,1049,1050,1113,96800,78676,78699,508,522,564,565,566,660,661,1136,1164,95534,495,518,519,520,521,1102,1109,2751,2752,2753,2754,2755,3523,3525,6521,6522,6626,97985}) do
    local q=assert(A.quests[id]);assert(q.title and q.en,'8DecemberMorning new identity missing:'..id)
    questID=id
    for event,field in pairs({QUEST_DETAIL='detail',QUEST_PROGRESS='progress',QUEST_COMPLETE='complete'}) do
      fire(event);flush()
      assert(A.window:IsShown()==(q[field]~=nil),'8DecemberMorning exactID/state:'..id..'/'..field)
      local state=assert(MMNorthshireCaptures[id].states[field])
      assert(state.title==q.en and state.titleMatch==true,'8DecemberMorning exact title capture:'..id)
      if q[field]==nil then assert(state.translationFallback=='state_absent_or_held','8DecemberMorning null fallback:'..id..'/'..field) end
    end
    titleOverride=q.en..' [UNMATCHED SOURCE TITLE]';fire('QUEST_DETAIL');flush()
    assert(not A.window:IsShown() and MMNorthshireCaptures[id].states.detail.translationFallback=='title_mismatch','8DecemberMorning wrongtitle accepted:'..id)
    titleOverride=nil
  end
  questID=0;fire('QUEST_FINISHED')
  print('PASS:8DecemberMorning50 records,150 dialogue states and50 wrong-title controls.')
end
if A.quests[2951] and A.quests[495] and A.quests[1102] then
  for _,c in ipairs({{2951,"objective",{"Grime-Encrusted Item","Sparklematic 5200"}},{4601,"objective",{"Grime-Encrusted Item","Sparklematic 5200"}},{4602,"objective",{"Grime-Encrusted Item","Sparklematic 5200"}},{2952,"complete",{"Sparklematic 5200"}},{4605,"complete",{"Sparklematic 5200"}},{4606,"complete",{"Sparklematic 5200"}},{2953,"progress",{"Sparklematic 5200","Grime-Encrusted Object"}},{4603,"progress",{"Sparklematic 5200","Grime-Encrusted Object"}},{4604,"progress",{"Sparklematic 5200","Grime-Encrusted Object"}},{2945,"objective",{"Grime-Encrusted Ring"}},{2947,"detail",{"Sparklematic 5200","Ironforge","TdK"}},{2948,"objective",{"Brilliant Gold Ring","Silver Bar","Moss Agate","Talvash del Kissel","Ironforge"}},{2949,"detail",{"Sparklematic 5200","Orgrimmar","NOG"}},{2950,"objective",{"Brilliant Gold Ring","Silver Bar","Moss Agate","Nogg","Orgrimmar"}},{98300,"objective",{"Howin's Missive","King Magni Bronzebeard","Ironforge"}},{1051,"objective",{"Vorrel Sengutz","Monika Sengutz","Tarren Mill"}},{1049,"objective",{"Compendium of the Fallen","Tirisfal Glades","Sage Truthseeker","Thunder Bluff"}},{1050,"objective",{"Mythology of the Titans","Librarian Mae Paledust","Ironforge"}},{1113,"objective",{"Master Apothecary Faranell","Undercity","Hearts of Zeal"}},{96800,"objective",{"The Lost Magic of the Runemasters","Scarlet Monastery"}},{78676,"objective",{"Eye of Bhossca","Scarlet Monastery","C","dead drop","Pyrewood Village"}},{78699,"title",{"Eye of Bhossca"}},{564,"objective",{"Darren Malvew","Southshore","Mountain Lions","Hulking Mountain Lions"}},{565,"objective",{"Bartolo Ginsetti","Southshore","Bolt of Woolen Cloth","Hillman's Cloak","Fine Thread","Yeti Fur"}},{1164,"objective",{"Kenata Dabyrie","Fardel Dabyrie","Marcel Dabyrie","Genavie Callow","Undercity"}},{1136,"objective",{"Frostmaw's Mane","Melor Stonehoof","Thunder Bluff"}},{95534,"objective",{"Strahnbrad","Hillsbrad"}},{660,"objective",{"Kinelory","Quae"}},{661,"objective",{"Phin Odelic","Southshore"}},{522,"objective",{"Assassin's Contract","Magistrate Henry Maleb","Southshore"}},{566,"objective",{"Baron Vardus","High Executor Darthalia","Tarren Mill"}},{508,"objective",{"Taretha's Necklace","Krusk","Tarren Mill"}},{495,"objective",{"Melisara","Tarren Mill","Hillsbrad Foothills"}},{518,"detail",{"Mug'Thol","Crushridge","Alterac"}},{519,"objective",{"Targ","Muckrake","Glommus","Melisara","Tarren Mill"}},{520,"objective",{"Mug'Thol","Crown of Will","Melisara","Tarren Mill"}},{521,"objective",{"Crown of Will","Sharlindra","Undercity"}},{1102,"objective",{"Razorflank's Heart","Auld Stonespire","Thunder Bluff"}},{1109,"objective",{"Kraul Guano","Master Apothecary Faranell","Undercity"}},{6626,"objective",{"Razorfen Battleguard","Razorfen Thornweavers","Death's Head Cultists","Myriam Moonsinger","Razorfen Downs"}},{6522,"objective",{"Small Scroll","Varimathras","Undercity"}},{6521,"objective",{"Ambassador Malcin's Head","Varimathras","Undercity"}},{3523,"objective",{"Belnistrasz","Belnistrasz's Oathstone"}},{3525,"objective",{"Belnistrasz","Quilboar","Razorfen Downs"}},{97985,"objective",{"Stormheart","Thousand Needles","Stormheart's Still-beating Heart"}},{2751,"objective",{"Patterned Bronze Bracers","Bronze Greatsword","Sharp Claw","Orokk Omosh","Orgrimmar"}},{2752,"objective",{"Bronze Battle Axe","Bronze Warhammer","Orokk Omosh","Orgrimmar"}},{2753,"objective",{"Green Iron Helm","Green Iron Bracers","Green Iron Leggings","Orokk Omosh","Orgrimmar"}},{2754,"objective",{"Solid Iron Maul","Silvered Bronze Boots","Silvered Bronze Gauntlets","Orokk Omosh","Orgrimmar"}},{2755,"objective",{"Omosh Dance of Joy"}},{98300,"complete",{"Howin Kindfeather"}}}) do
    local t=assert(A.quests[c[1]][c[2]],'8DecemberMorning source contract field missing'):lower()
    for _,term in ipairs(c[3]) do assert(t:find(term:lower(),1,true),'8DecemberMorning source identity lost:'..c[1]..'/'..term) end
  end
  for _,r in ipairs({{2952,"detail"},{2952,"objective"},{2952,"progress"},{4605,"detail"},{4605,"objective"},{4605,"progress"},{4606,"detail"},{4606,"objective"},{4606,"progress"},{2953,"detail"},{2953,"objective"},{4603,"detail"},{4603,"objective"},{4604,"detail"},{4604,"objective"},{78699,"progress"},{564,"progress"},{95534,"progress"},{661,"progress"},{495,"progress"},{3525,"progress"},{2755,"progress"}}) do assert(not A.quests[r[1]][r[2]],'8DecemberMorning invented source state:'..r[1]..'/'..r[2]) end
  for _,r in ipairs({{2945,"complete"},{78699,"detail"},{78699,"objective"},{518,"objective"}}) do assert(not A.quests[r[1]][r[2]],'8DecemberMorning unsupported field enabled:'..r[1]..'/'..r[2]) end
  assert(A.quests[2951].en==A.quests[2952].en and A.quests[2951].detail and not A.quests[2952].detail,'Sparklematic stages collapsed')
  assert(A.quests[2951]~=A.quests[4601] and A.quests[4601]~=A.quests[4602] and A.quests[2953]~=A.quests[4603] and A.quests[4603]~=A.quests[4604],'Physical machine records collapsed')
  assert(A.quests[2947].en==A.quests[2949].en and A.quests[2947].objective~=A.quests[2949].objective,'Ring faction handoffs collapsed')
  assert(A.quests[78676].en==A.quests[78699].en and A.quests[78676].detail and not A.quests[78699].detail and not A.quests[78699].objective and A.quests[78699].complete,'Eye reward-step placeholders enabled')
  assert(A.quests[495].en==A.quests[518].en and A.quests[518].en==A.quests[519].en and A.quests[519].en==A.quests[520].en and A.quests[520].en==A.quests[521].en and A.quests[495].objective~=A.quests[519].objective,'Crown of Will steps collapsed')
  assert(A.quests[6522].en==A.quests[6521].en and A.quests[6522].objective~=A.quests[6521].objective,'Unholy Alliance scroll/response collapsed')
  assert(A.quests[470].complete and A.quests[1274].detail and not A.quests[679].objective and not A.quests[511].progress and not A.quests[92743].detail and not A.quests[92743].objective and not A.quests[96018].objective and not A.quests[97821].complete,'Prior reviewed fields/source holds changed')
  questID=0;titleOverride=nil;fire('QUEST_FINISHED')
  print('PASS:8December morning source identities,distinct race/branch stages,source absences and unsupported selector holds.')
end
