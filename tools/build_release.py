"""Compose source-reviewed translation packs into a manifest-selected release.

The checked-in 0.6.2 folder remains a released snapshot. Release composition is
explicit: additions cannot replace an existing quest. Overrides fill unavailable
fields, correct reviewed text, or disable an unsupported state under an exact prior
hash and documented hold. Private
SavedVariables are never packaged.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
import zipfile

from honorific_runtime import (enabled as honorific_enabled, load_labels as load_honorific_labels,
    validate_composition as validate_honorific_composition, patched_builder_source,
    patched_bridge_source, patched_term_source, expected_labels,
    reviewed_honorific_release_test_source)

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'Myanmar_Forever_NorthshireTest'
FIELDS={'title','detail','objective','progress','complete'}
TOKENS=re.compile(r'<(?:name|class|race|priest/priestess|sir/madam)>',re.I)

def release_version(manifest):
    version=manifest['version']
    if not isinstance(version,str) or not re.fullmatch(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)',version):
        raise ValueError('Manifest version must be a stable numeric major.minor.patch release')
    release_date=manifest['date']
    if not isinstance(release_date,str) or date.fromisoformat(release_date).isoformat()!=release_date:
        raise ValueError('Manifest date must use YYYY-MM-DD')
    return version


def release_document(relative):
    path=(ROOT/relative).resolve()
    if not path.is_relative_to((ROOT/'releases').resolve()):
        raise ValueError('Release documents must be inside releases/')
    if not path.is_file():
        raise FileNotFoundError(f'Missing release document: {path}')
    return path


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8')


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text_sha(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest() if text is not None else None


def validate_fields(qid,fields,source,review,holds):
    for field,text in fields.items():
        assert field in FIELDS,(qid,'Unexpected field',field)
        english=source['english'].get(field)
        evidence=review['fields'][field]
        assert evidence['englishSHA256']==text_sha(english),(qid,field,'English review stale')
        assert evidence['myanmarSHA256']==text_sha(text),(qid,field,'Myanmar review stale')
        if (qid,field) in holds:
            assert english and text is None,(qid,field,'Invalid hold')
        elif english:
            assert text,(qid,field,'Missing translation')
        else:
            assert text is None,(qid,field,'Invented source state')
        if text:
            assert Counter(TOKENS.findall(text))==Counter(TOKENS.findall(english)),(qid,field,'Changed placeholder')
            assert Counter(map(int,re.findall(r'\d+',text)))==Counter(map(int,re.findall(r'\d+',english))),(qid,field,'Changed quantity')
            assert not re.search(r'[\u0400-\u04ff\ufffd\ue000-\uf8ff]',text),(qid,field,'Encoding/script issue')


def compose(manifest):
    honorific_enabled(manifest)
    baseline=read(BASE/'BuildSource/drafts.json')
    drafts=json.loads(json.dumps(baseline))
    rows=read(BASE/'BuildSource/worklist.json')
    pack_reports=[];overrides={};additions={};all_holds=[]
    sys.path.insert(0,str(BASE/'BuildSource'))
    from linguistic_lint import lint
    for relative in manifest['packs']:
        directory=(ROOT/relative).resolve()
        assert directory.is_relative_to(ROOT)
        pack=read(directory/'pack.json')
        sources=read(directory/'english-sources.json')
        reviews={str(r['id']):r for r in read(directory/'review-audit.json')}
        added=pack.get('drafts',{})
        changed=pack.get('overrides',{})
        prior_hashes=pack.get('overridePriorSHA256',{})
        for qid,fields in prior_hashes.items():
            assert fields and fields.keys()<=changed.get(qid,{}).keys(),(qid,'Unused prior override hash')
        assert not set(added)&set(drafts),('Duplicate/addition collision',relative,set(added)&set(drafts))
        assert len(pack['rows'])==len(added)==len({str(r['id']) for r in pack['rows']})
        assert set(added)=={str(r['id']) for r in pack['rows']}
        assert set(added)|set(changed)==set(sources)==set(reviews),('Missing source/review record',relative)
        holds={(str(h['id']),h['field']) for h in pack.get('heldFields',[])}
        hold_reasons={(str(h['id']),h['field']):h.get('reason') for h in pack.get('heldFields',[])}
        for row in pack['rows']:
            assert row['en']==sources[str(row['id'])]['english']['title']
        for qid,q in added.items():
            assert set(q)==FIELDS,(qid,'Incomplete field schema')
            validate_fields(qid,q,sources[qid],reviews[qid],holds)
        for qid,fields in changed.items():
            assert qid in drafts and fields,(qid,'Invalid field override')
            assert sources[qid]['english']['title']==next(r['en'] for r in rows if str(r['id'])==qid)
            for field,text in fields.items():
                assert (qid,field) not in overrides,(qid,field,'Duplicate override')
                assert field in drafts[qid],(qid,field,'Invalid override field')
                previous=drafts[qid][field]
                if text is None:
                    assert previous is not None and (qid,field) in holds,(qid,field,'Disabling requires an enabled prior field and documented hold')
                    reason=hold_reasons.get((qid,field))
                    assert isinstance(reason,str) and reason.strip(),(qid,field,'Disabling requires a nonblank hold reason')
                else:
                    assert text,(qid,field,'Invalid override field')
                expected_hash=prior_hashes.get(qid,{}).get(field)
                if previous is None:
                    assert expected_hash is None,(qid,field,'Expected prior translation is missing')
                else:
                    assert expected_hash==text_sha(previous),(qid,field,'Override requires the exact prior translation hash')
                overrides[(qid,field)]=text
            validate_fields(qid,fields,sources[qid],reviews[qid],holds)
        issues=lint(added|changed,pack['pronunciations'],pack.get('annotationExceptions',{}))
        assert not issues,(relative,issues[:20])
        assert not set(added)&{str(q['id']) for q in pack.get('excludedQuestIDs',[])}
        drafts.update(added);additions.update(added);rows.extend(pack['rows'])
        for qid,fields in changed.items():drafts[qid].update(fields)
        all_holds.extend(pack.get('heldFields',[]))
        pack_reports.append({'path':relative,'questAdditions':len(added),'fieldAdditions':sum(bool(t) for q in added.values() for t in q.values()),'fieldOverrides':sum(len(q) for q in changed.values()),'packSHA256':sha(directory/'pack.json')})
    assert len(rows)==len(drafts)==len({r['id'] for r in rows})
    for qid,q in baseline.items():
        for field,text in q.items():
            assert drafts[qid][field]==overrides.get((qid,field),text),(qid,field,'Unexpected baseline edit')
    if manifest.get('expectedSkyborneQuestIDs'):
        inventory=read(ROOT/'translations/skyborne-inventory-v1.json')
        expected=set(map(str,inventory['includedQuestIDs']))
        assert len(expected)==manifest['expectedSkyborneQuestIDs']
        assert expected<=set(additions),'Skyborne starter inventory is incomplete'
        assert not set(map(str,(q['id'] for q in inventory['exclusions'])))&set(drafts),'Unused/disabled Skyborne record enabled'
    if manifest.get('expectedNewLiveCaptureQuestIDs'):
        captured=next(r for r in pack_reports if r['path']=='translations/live-fixes-v1')
        assert captured['questAdditions']==manifest['expectedNewLiveCaptureQuestIDs']
    if manifest.get('expectedUndeadTirisfalQuestIDs'):
        directory=ROOT/'translations/undead-tirisfal-v1.1.0'
        inventory=read(directory/'inventory.json')
        expected=set(map(str,inventory['includedQuestIDs']))
        pack=read(directory/'pack.json')
        assert len(expected)==inventory['includedCount']==manifest['expectedUndeadTirisfalQuestIDs']
        assert expected==set(pack['drafts']),'Tirisfal inventory differs from the translated pack'
        sources=read(directory/'english-sources.json')
        counts={field:sum(bool(sources[qid]['english'].get(field)) for qid in expected) for field in FIELDS}
        assert counts==inventory['englishFieldCounts'],'Tirisfal English inventory is stale'
        assert sum(counts.values())==inventory['englishFieldsTotal']
    validate_honorific_composition(manifest,drafts,rows,compose)
    return drafts,rows,baseline,overrides,pack_reports,all_holds


def classify_source_holds(drafts, recorded_holds):
    # Keep the historical reason as evidence, but a later reviewed field override
    # must no longer be reported as an active runtime hold.
    active=[];resolved=[]
    for hold in recorded_holds:
        target=resolved if drafts.get(str(hold['id']),{}).get(hold['field']) else active
        target.append(hold)
    return active,resolved


def reviewed_hold_test_source(source_text, drafts):
    cases=[
        ('98021','complete',
         "command('98021 complete');assert(not A.window:IsShown(),'Unverified elf-specific completion released')",
         "command('98021 complete');assert(A.window:IsShown(),'Source-reviewed Skyborne completion missing')"),
        ('97924','complete',
         "command('97924 complete');assert(not A.window:IsShown())",
         "command('97924 complete');assert(A.window:IsShown(),'Source-reviewed camping completion missing')"),
        ('97279','progress',
         "assert(not A.window:IsShown() and MMNorthshireCaptures[97279].states.progress,'Absent custom progress fallback failed')",
         "assert(A.window:IsShown() and MMNorthshireCaptures[97279].states.progress,'Source-reviewed custom progress or capture missing')")]
    for qid,field,old,new in cases:
        if drafts.get(qid,{}).get(field):
            assert source_text.count(old)==1, 'Historical source-state assertion changed; review the test update'
            source_text=source_text.replace(old,new)
    if drafts.get('98021',{}).get('complete'):
        source_text=source_text.replace('unverified elf branch and placeholder held.','reviewed source holds and placeholder protections.')
    # The preserved starter snapshot excluded these travel quests from its
    # original scope. A composed, field-reviewed later route may include them.
    # Adapt only the build copy and retain all other placeholder exclusions.
    reviewed_routes={'467':"Stonegear's Search",'466':'Search for Incendicite','256':"WANTED: Chok'sul",'86776':'Ingredients for the Forge','2500':'Badlands Reagent Run','2501':'Badlands Reagent Run II'}
    released={qid:title for qid,title in reviewed_routes.items() if drafts.get(qid)}
    if released:
        for qid in released:
            assert all(drafts[qid].get(f) for f in ('title','detail','objective','complete')), 'Reviewed route requires its sourced dialogue fields'
        # Forever-added Forge dialogue was independently reviewed for1.2.23.
        # Only these exact five reviewed fields may relax its old starter-only scope.
        if '86776' in released:
            reviewed_forge_hashes={'title': '7e62060a19ba0137d6f3c9f43269bb33a3f0bbc2d398e5805197ef6c981155d5', 'detail': 'cc618bdc40c60d31d24ab7c98f68558236d7eb5e277068a7a907b73c916847ec', 'objective': 'd36b1c9f240c77e8d3c3494a2a2025495d706c9b9c7e23e67a0c54b76f440ba7', 'progress': 'c479611292786046c7e61bc44c8f1750e326a0ab8361ef1a6cabb25c27b39e45', 'complete': '27a8c06d17db441e3034d597dc5e06bd549022cafbbaa49dd34905ece6eb5f11'}
            assert {f:text_sha(drafts['86776'].get(f)) for f in FIELDS}==reviewed_forge_hashes, 'Forge route requires its exact independently reviewed fields'
        # Later Alliance reagent routes require their exact five independently reviewed fields.
        reviewed_reagent_hashes={'2500': {'title': '8bdbfd5e7e1d5ba4d5fd4b7fbd5858d1f90619881b6013e5133c14b8881f3cda', 'detail': '186d4fbdea06b3322eb53402b336f872d88a206f5c8b92368abe711a32945b39', 'objective': '9491d6516806c0cc1d272ed872e99c8a8ab60e38985628c97aa97fa38c835266', 'progress': '49328c95b101ac7c2557747b40d9cc2d1273fd5af1030cead7a1e28aaa38d22e', 'complete': 'e8a1f0c323c67684e1d3f39d38069b526e9459394e276034ce0869e3066620e4'}, '2501': {'title': '9952d68831b49495b8d71764f6d43ea2e67c21ddf9f7a75919f588215bb72ae4', 'detail': '8605e661ed1375bf68108a2568b4bda5900cd4425c36c060e8a7ba23d90747c5', 'objective': '54be624935299e4ad19eddb2c02000c147dd6de8c4c6ce000eb1286c4dd82dd2', 'progress': '958079beec91801ad9946271ecbd9a227f1141b5aab38d797b9740756f32d02a', 'complete': '20eb5e2e27ce6a1bc06099e3337ea73e3a4ea21ae31dae14055606b1e9a57e1e'}}
        for qid,expected in reviewed_reagent_hashes.items():
            if qid in released:
                assert {f:text_sha(drafts[qid].get(f)) for f in FIELDS}==expected, 'Reagent route requires its exact independently reviewed fields'
        excluded=[5841,7673,7674,7675,7676,467,466,86776,256,2500,2501,3182]
        old="for _,id in ipairs({"+','.join(map(str,excluded))+"}) do\n  assert(not A.quests[id],'Out-of-scope/placeholder quest released')\nend"
        assert source_text.count(old)==1, 'Historical route-exclusion assertion changed; review the test update'
        remaining=[qid for qid in excluded if str(qid) not in released]
        new="for _,id in ipairs({"+','.join(map(str,remaining))+"}) do\n  assert(not A.quests[id],'Out-of-scope/placeholder quest released')\nend"
        for qid,title in released.items():
            new+="\nassert(A.quests["+qid+"] and A.quests["+qid+"].en=="+json.dumps(title)+",'Source-reviewed route English identity changed')"
        source_text=source_text.replace(old,new)
    return source_text



def reviewed_term_test_source(source_text, drafts):
    if drafts.get('98021',{}).get('complete'):
        assert not drafts.get('842',{}).get('complete'), 'Replacement held-view probe requires a still-held source state'
        old="liveShow(98021,'QUEST_COMPLETE');assert(not A.window:IsShown());emptySeen()"
        new="liveShow(842,'QUEST_COMPLETE');assert(not A.window:IsShown());emptySeen()"
        assert source_text.count(old)==1, 'Historical held-view probe changed; review the test update'
        source_text=source_text.replace(old,new)
    return source_text


def patch_runtime(addon,manifest=None):
    manifest=manifest or {}
    bridge=addon/'QuestBridge.lua'
    text=bridge.read_text(encoding='utf8')
    anchor='  local record=token and labels[token]\n'
    assert text.count(anchor)==1
    # Current Forever IDs are documented by the installed QuestieDB race-mask
    # table (95 Alliance, 96 Horde). Unknown future IDs retain literal fallback.
    text=text.replace(anchor,'''  local record=token and labels[token]
  if not record and kind=="race" then
    local raceID=read(function() local _,_,id=fn("player"); return id end)
    if raceID==95 or raceID==96 then record=labels.Skyborne end
    if not record and (raw=="High Order Skyborne" or raw=="Windshaper Skyborne") then record=labels.Skyborne end
  end
''')
    text=text.replace('Myanmar | Draft translation','Myanmar | Translation')
    bridge.write_bytes(patched_bridge_source(text.encode('utf8'),manifest))
    term=addon/'TermIntroductions.lua'
    term.write_bytes(patched_term_source(term.read_bytes(),manifest))
    renderer=addon/'Renderer.lua'
    renderer.write_text(renderer.read_text(encoding='utf8').replace('Myanmar font loaded | Draft quest catalog','Myanmar font loaded | Quest catalog'),encoding='utf8')


def add_skyborne_identity(build_source,version):
    identities=read(build_source/'identity-glossary.json')
    identities['race']['Skyborne']={'en':'Skyborne','pronunciation':'စကိုင်းဘောန်း'}
    write(build_source/'identity-glossary.json',identities)
    terms=read(build_source/'term-glossary-v0.6.2.json')
    terms['terms'].append({'key':'race.skyborne','en':'Skyborne','pronunciation':'စကိုင်းဘောန်း','meaning':'ကောင်းကင်ဒေသမှ အယ်လ်ဖ်မျိုးနွယ်','category':'race','aliases':[]})
    terms['version']=version
    terms['scope']='46 short introduction meanings, including the Skyborne race; original term records preserved.'
    write(build_source/'term-glossary-v0.6.2.json',terms)


def verify(addon,drafts,baseline,overrides,manifest,pack_reports,holds):
    version=release_version(manifest)
    from fontTools.ttLib import TTFont
    from lupa.lua51 import LuaRuntime
    assert read(addon/'BuildSource/drafts.json')==drafts
    v=read(addon/'BuildSource/validation.json')
    states=sum(bool(q[f]) for q in drafts.values() for f in ('detail','progress','complete'))
    total_fields=sum(bool(t) for q in drafts.values() for t in q.values())
    lua=LuaRuntime(unpack_returned_tuples=True,register_eval=False,register_builtins=False)
    lua.globals().ADDON_DIR=str(addon)
    lua.globals().EXPECTED_QUESTS=len(drafts);lua.globals().EXPECTED_STATES=states;lua.globals().EXPECTED_MISSING=3*len(drafts)-states
    lua.globals().EXPECTED_DISABLED_FIELDS=lua.table_from({f'{qid}.{field}':True for (qid,field),text in overrides.items() if text is None})
    bindings=ET.parse(addon/'Bindings.xml').getroot()
    lua.globals().BINDING_ACTIONS=lua.table_from([(b.text or '').strip() for b in bindings])
    logs=[];lua.globals().print=lambda *a:logs.append(' '.join(map(str,a)))
    scripts=[addon/'BuildSource/tests.lua',addon/'BuildSource/term_tests.lua',ROOT/'tools/release_tests.lua']
    script_sources=[p.read_text(encoding='utf8') for p in scripts]
    script_sources[-1]=reviewed_honorific_release_test_source(script_sources[-1],drafts,manifest)
    if honorific_enabled(manifest):script_sources.append((ROOT/'tools/honorific_tests.lua').read_text(encoding='utf8'))
    lua.execute('\n'.join(script_sources))
    a=lua.table();lua.execute((addon/'Catalogs/Northshire.lua').read_text(encoding='ascii'),BASE.name,a)
    reverse={chr(v):k for k,v in read(addon/'BuildSource/clusters.json')['map'].items()}
    cmap=TTFont(addon/'fonts/NorthshireShaped.ttf').getBestCmap()
    count=0
    for qid,q in drafts.items():
        assert a.quests[int(qid)] is not None
        for field,text in q.items():
            actual=a.quests[int(qid)][field]
            if text is None:assert actual is None,(qid,field,'Missing state enabled')
            else:
                assert ''.join(reverse.get(c,c) for c in actual)==text,(qid,field,'Round trip')
                assert all(ord(c) in cmap for c in actual if c not in '\n\r\t'),(qid,field,'Missing glyph')
                count+=1
    unicode_labels=expected_labels((BASE/'BuildSource/build.py').read_bytes(),manifest)
    assert {key for key,_ in a.labels.items()}==set(unicode_labels), 'Unexpected runtime labels'
    for key,text in unicode_labels.items():
        actual=a.labels[key]
        assert ''.join(reverse.get(c,c) for c in actual)==text,(key,'Label round trip')
        assert all(ord(c) in cmap for c in actual if c not in '\n\r\t'),(key,'Label missing glyph')
    for _,kind in a.identityLabels.items():
        for _,record in kind.items():
            for field in ('full','intro'):assert all(ord(c) in cmap for c in record[field])
    for _,record in a.termGlossary.items():
        for field in ('short','intro'):assert all(ord(c) in cmap for c in record[field])
    assert count==total_fields==v['translatedFields']
    assert v['version']==version and v['runtimeQuestCount']==len(drafts) and v['runtimeDialogueStates']==states
    assert read(addon/'BuildSource/release-spec.json')['version']==version
    assert read(addon/'BuildSource/term-glossary-v0.6.2.json')['version']==version
    assert v['dynamicIdentityLabels']==18 and v['firstIntroductionTerms']==46
    for file,key in [('fonts/NorthshireShaped.ttf','fontSHA256'),('Catalogs/Northshire.lua','catalogSHA256')]:assert sha(addon/file)==v[key]
    for name in ('Controls.lua','Bindings.xml'):assert sha(addon/name)==sha(BASE/name)
    base_term=(BASE/'TermIntroductions.lua').read_bytes()
    expected_term=patched_term_source(base_term,manifest)
    assert (addon/'TermIntroductions.lua').read_bytes()==expected_term, 'Term runtime differs from exact manifest transform'
    for toc in addon.glob('*.toc'):
        text=toc.read_text(encoding='utf8');assert f'## Version: {version}' in text.splitlines() and '## Title: MyanmarForever' in text.splitlines() and 'beta' not in text.lower() and 'candidate' not in text.lower()
    baseline_holds=read(BASE/'BuildSource/release-spec.json')['heldFields']
    active_holds,resolved_holds=classify_source_holds(drafts,baseline_holds+holds)
    active_pack_holds,_=classify_source_holds(drafts,holds)
    report={'version':version,'result':'PASS','date':manifest['date'],'questIDs':len(drafts),'translatedFields':count,'dialogueStates':states,'absentOrHeldDialogueStates':3*len(drafts)-states,'preservedBaselineQuestRecords':len(baseline),'baselineFieldOverrides':[{'id':int(k[0]),'field':k[1]} for k in overrides],'packs':pack_reports,'heldFields':active_holds,'resolvedHeldFields':resolved_holds,'addedHeldFields':active_pack_holds,'fontSHA256':v['fontSHA256'],'catalogSHA256':v['catalogSHA256'],'dynamicIdentityLabels':18,'firstIntroductionTerms':46,'luaRegressionGroups':[s.replace('17 preshaped','18 preshaped').replace('all 17 class/race','all 18 class/race') for s in logs if s.startswith('PASS:')],'capture':'Automatic local capture preserved; missing live-captured states checked','nativeMyanmarProofreading':'pending','currentLiveSkyborneClient':'not tested','controllerHardware':'not tested'}
    report['termRuntimeHashes']={'baseSHA256':hashlib.sha256(base_term).hexdigest(),'expectedSHA256':hashlib.sha256(expected_term).hexdigest(),'runtimeSHA256':sha(addon/'TermIntroductions.lua')}
    if honorific_enabled(manifest):
        report['honorificLabels']=2
        report['runtimeFeatures']={'sirMadamOpeningV1':True}
        report['honorificBuildHashes']={'helperSHA256':sha(ROOT/'tools/honorific_runtime.py'),'baseBuilderSHA256':sha(BASE/'BuildSource/build.py'),'generatedBuilderSHA256':sha(addon/'BuildSource/build.py'),'bridgeSHA256':sha(addon/'QuestBridge.lua')}
    if 'translations/undead-tirisfal-v1.1.0' in manifest['packs']:
        report['currentLiveUndeadClient']='not tested'
    return report


def build(output,manifest_path):
    manifest=read(manifest_path)
    version=release_version(manifest)
    notes=release_document(f'releases/{version}-NOTES.md')
    terms=release_document(manifest.get('termsGuide',f'releases/{version}-TERMS.txt'))
    drafts,rows,baseline,overrides,pack_reports,holds=compose(manifest)
    output=output.resolve()
    assert not output.is_relative_to(BASE.resolve()),'Output cannot be inside the preserved release snapshot'
    assert not output.is_relative_to((ROOT/'translations').resolve()),'Output cannot be inside preserved translation sources'
    if output.exists():raise FileExistsError(f'Choose a new output directory: {output}')
    output.mkdir(parents=True)
    addon=output/BASE.name
    shutil.copytree(BASE,addon,ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    source=addon/'BuildSource'
    write(source/'drafts.json',drafts);write(source/'worklist.json',rows)
    add_skyborne_identity(source,version)
    spec=read(source/'release-spec.json')
    spec['version']=version
    write(source/'release-spec.json',spec)
    builder=source/'build.py'
    text=builder.read_text(encoding='utf8');old="VERSION='0.6.2-beta-candidate'";assert text.count(old)==1
    builder.write_bytes(patched_builder_source(text.replace(old,f'VERSION={version!r}').encode('utf8'),manifest))
    subprocess.run([sys.executable,'-X','utf8',str(builder)],check=True)
    patch_runtime(addon,manifest)
    snapshot_tests=source/'tests.lua'
    snapshot_tests.write_text(reviewed_hold_test_source(snapshot_tests.read_text(encoding='utf8'),drafts),encoding='utf8')
    term_tests=source/'term_tests.lua'
    term_tests.write_text(reviewed_term_test_source(term_tests.read_text(encoding='utf8'),drafts),encoding='utf8')
    for toc in addon.glob('*.toc'):
        text=toc.read_text(encoding='utf8');old='## Version: 0.6.2-beta-candidate';assert text.splitlines().count(old)==1
        text=text.replace(old,f'## Version: {version}').replace('Myanmar quest drafts','Myanmar quest translations')
        toc.write_text(text,encoding='utf8')
    report=verify(addon,drafts,baseline,overrides,manifest,pack_reports,holds)
    (addon/'RELEASE_NOTES.md').write_text(notes.read_text(encoding='utf8'),encoding='utf8')
    (addon/'TERM-EXPLANATION-GUIDE.txt').write_text(terms.read_text(encoding='utf8'),encoding='utf8')
    (addon/'INSTALL.txt').write_text(f'MyanmarForever {version}\n\nFully exit WoW. Back up your current addon and SavedVariables, then replace the complete Myanmar_Forever_NorthshireTest folder in Interface/AddOns. Keep the folder name and do not mix font/catalog versions. Enable MyanmarForever. Commands: /mmforever, /mmnorth.\n\nAutomatic local quest capture is enabled. Open NPC offer/progress/completion dialogue; /reload or logout saves captures to disk. No automatic network upload or live machine translation occurs.\n\nCoverage: '+str(report['questIDs'])+' quest IDs; '+str(report['translatedFields'])+' translated fields. Version 1 is a release number, not a claim that every quest or live branch is complete. Native proofreading and current live/controller review remain pending.\n',encoding='utf8')
    credits=addon/'CREDITS.txt'
    credits.write_text(credits.read_text(encoding='utf8')+f'\n\nMyanmarForever {version} starter update, {manifest["date"]}. English source evidence and assisted Myanmar review are maintained at https://github.com/sithu90-gif/Myanmar-Forever/tree/main/translations . UA_Forever is secondary identity/state evidence. Sanitized live captures were compared with public English; private SavedVariables are not distributed.\n',encoding='utf8')
    archive=output/f'MyanmarForever_v{version}.zip'
    names=['Bindings.xml','Controls.lua','QuestBridge.lua','Renderer.lua','TermIntroductions.lua','CREDITS.txt','LICENSE.txt','INSTALL.txt','RELEASE_NOTES.md','TERM-EXPLANATION-GUIDE.txt']
    files=[addon/n for n in names]+list(addon.glob('*.toc'))+[p for d in ('Catalogs','fonts') for p in (addon/d).rglob('*') if p.is_file()]
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for p in sorted(files):z.write(p,p.relative_to(output).as_posix())
    with zipfile.ZipFile(archive) as z:assert z.testzip() is None
    report['zip']={'name':archive.name,'bytes':archive.stat().st_size,'sha256':sha(archive)}
    write(output/'validation.json',report)
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,default=ROOT/'releases/1.0.0.json')
    args=parser.parse_args();build(args.output,args.manifest)
