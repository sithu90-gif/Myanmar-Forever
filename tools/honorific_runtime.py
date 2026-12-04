"""Pure opt-in support for the one reviewed1274 opening marker.

Never edits BASE and contains no Myanmar translation bytes. Runtime labels come
only from the reviewed pack through the existing font generator.
"""
from __future__ import annotations
import ast
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
FEATURE='sirMadamOpeningV1'
PACK='translations/diplomat-opening-v1.2.27'
SOURCE_SHA='761534bfc152e3fa9f2572af8a9bdcbc5583166bb93ec1e57260a648364e7af6'
FINAL_SHA='b74d92038ffac903ff91ae58492aacb54f27ee9c3f11517726b539ec022375b6'
MARKER=re.compile(r'<sir/madam>',re.I)
LABELS_ANCHOR_SHA='723d7a8b7737aaeb4d9513f2e8d8876094be92c107b1076b54460b54b65afedf'

def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def text_sha(text):
    return hashlib.sha256(text.encode('utf8')).hexdigest()

def enabled(manifest):
    features=manifest.get('runtimeFeatures',{})
    assert type(features) is dict and not (features.keys()-{FEATURE}), 'Unknown runtime capability'
    assert FEATURE not in features or type(features[FEATURE]) is bool, 'Runtime capability must be boolean'
    feature=features.get(FEATURE,False)
    if feature:
        version=manifest.get('version')
        assert isinstance(version,str) and re.fullmatch(r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)',version), 'Honorific capability requires stable numeric release version'
        assert tuple(map(int,version.split('.')))>=(1,2,27), 'Honorific capability requires1.2.27 or later'
    return feature

def _replace(source,old,new,label):
    assert source.count(old)==1, f'{label} exact anchor changed; review generated transform'
    return source.replace(old,new)

def load_labels(manifest):
    if not enabled(manifest):return {}
    assert manifest['packs'].count(PACK)==1, 'Honorific capability requires its reviewed repair pack'
    directory=ROOT/PACK
    records=read(directory/'honorific-labels.json')
    assert set(records)=={'sir','madam'}, 'Exactly two reviewed honorific labels required'
    required={'en','pronunciation','englishSHA256','rawDeepLSHA256','finalLabelSHA256',
              'requestFile','responseFile','indexFile','requestSHA256','responseSHA256','indexSHA256',
              'requestIndex','responseIndex','responseTargetIndex','reviewStatus'}
    labels={};files={}
    for position,(key,en) in enumerate((('sir','Sir'),('madam','Madam'))):
        record=records[key]
        assert type(record) is dict and set(record)==required, 'Honorific evidence schema changed'
        assert record['en']==en and record['englishSHA256']==text_sha(en), 'Honorific English identity changed'
        pronunciation=record['pronunciation']
        assert isinstance(pronunciation,str) and pronunciation.strip()==pronunciation and re.search(r'[\u1000-\u109f]',pronunciation), 'Honorific pronunciation required'
        assert not re.search(r'[<>|?\u0400-\u04ff\ue000-\uf8ff\ufffd]',pronunciation), 'Unsafe honorific pronunciation'
        assert record['reviewStatus']=={'sourceAssisted':'pass','native':'pending'}, 'Honorific assisted/native status must be explicit'
        assert all(type(record[f]) is int for f in ('requestIndex','responseIndex','responseTargetIndex')), 'Honorific indices must be integers'
        assert (record['requestIndex'],record['responseIndex'],record['responseTargetIndex'])==(position,position,0), 'Honorific source mapping changed'
        for kind in ('request','response','index'):
            relative=record[kind+'File'];assert isinstance(relative,str)
            path=(directory/relative).resolve()
            assert path.is_relative_to((directory/'evidence').resolve()) and path.is_file(), 'Honorific evidence path must stay inside pack evidence'
            assert hashlib.sha256(path.read_bytes()).hexdigest()==record[kind+'SHA256'], 'Honorific evidence file hash changed'
            if kind in files:assert path==files[kind], 'Honorifics must share the exact two-entry evidence mapping'
            files[kind]=path
        label=en+' ('+pronunciation+')'
        assert text_sha(label)==record['finalLabelSHA256'], 'Honorific final label hash changed'
        labels[key]=label
    request=read(files['request']);response=read(files['response']);index=read(files['index'])
    assert request['text']==['Sir','Madam'] and request['targetLangs']==['MY'], 'Genuine two-label MY request required'
    assert isinstance(request.get('context'),str) and request['context'].strip(), 'Honorific request context missing'
    assert response.get('isError',False) is False, 'Honorific DeepL response reported an error'
    targets=response['structuredContent']['translations']
    assert len(targets)==1 and targets[0]['targetLang']=='MY', 'Honorific response must map to MY'
    results=targets[0]['translations']
    assert len(results)==2 and type(index) is list and len(index)==2, 'Honorific response/index cardinality changed'
    for position,(key,en) in enumerate((('sir','Sir'),('madam','Madam'))):
        entry=index[position]
        assert entry=={'kind':'honorific_label','key':key,'text':en,'requestIndex':position,'responseIndex':position,'responseTargetIndex':0,'englishSHA256':text_sha(en)}, 'Honorific evidence index changed'
        assert results[position].get('detectedSourceLanguage')=='EN', 'Honorific raw response source must be English'
        raw=results[position]['text']
        assert isinstance(raw,str) and raw.strip() and text_sha(raw)==records[key]['rawDeepLSHA256'], 'Honorific raw DeepL hash changed'
    return labels

def validate_fill(drafts):
    assert text_sha(drafts['1274']['detail'])==FINAL_SHA, 'Opening fill differs from exact reviewed Myanmar hash'

def validate_composition(manifest,drafts,rows,compose):
    feature=enabled(manifest)
    inventory=[(qid,field,match.group()) for qid,q in drafts.items() for field,text in q.items() if text for match in MARKER.finditer(text)]
    if not feature:
        assert PACK not in manifest['packs'], 'Honorific repair pack requires explicit runtime capability'
        assert not inventory, 'Enabled honorific marker requires explicit runtime capability'
        return
    assert inventory==[('1274','detail','<sir/madam>')], 'Honorific marker must occur exactly once at1274.detail'
    opening_only=tuple(map(int,manifest['version'].split('.')))==(1,2,27)
    prior=read(ROOT/'releases/1.2.26.json')
    prefix=prior['packs']+[PACK]
    assert manifest['packs'][:len(prefix)]==prefix, 'Honorific release must preserve unchanged1.2.26 plus repair prefix'
    if opening_only:
        assert manifest['packs']==prefix, 'Opening release may only append its repair pack'
    pack=read(ROOT/PACK/'pack.json');sources=read(ROOT/PACK/'english-sources.json');audit=read(ROOT/PACK/'review-audit.json')
    assert pack['rows']==[] and pack['drafts']=={} and set(pack['overrides'])=={'1274'} and set(pack['overrides']['1274'])=={'detail'}, 'Opening repair must change only1274.detail'
    assert not pack.get('overridePriorSHA256') and pack['heldFields']==[] and not pack.get('excludedQuestIDs'), 'Unexpected opening repair content'
    if pack['pronunciations']:
        glossary=pack['pronunciations'];assert set(glossary)=={'Bishop DeLavey','Stormwind Keep','Sir','Madam'}, 'Unexpected opening pronunciation scope'
        labels=load_labels(manifest)
        assert labels['sir']=='Sir ('+glossary['Sir']+')' and labels['madam']=='Madam ('+glossary['Madam']+')', 'Opening honorific glossary differs from reviewed labels'
    if pack.get('annotationExceptions'):
        exceptions=pack['annotationExceptions']
        assert set(exceptions)=={'1274'} and set(exceptions['1274'])=={'detail'} and set(exceptions['1274']['detail'])=={'sir','madam'}, 'Unexpected opening annotation exception scope'
        assert all(isinstance(reason,str) and reason.strip() for reason in exceptions['1274']['detail'].values()), 'Opening marker exception requires documented reasons'
    assert set(sources)=={'1274'} and len(audit)==1 and audit[0]['id']==1274, 'Opening source/review scope changed'
    assert sources['1274']['english']['title']=='The Missing Diplomat' and text_sha(sources['1274']['english']['detail'])==SOURCE_SHA, 'Pinned opening English changed'
    assert audit[0]['fields']['detail']['englishSHA256']==SOURCE_SHA and audit[0]['fields']['detail']['myanmarSHA256']==FINAL_SHA, 'Reviewed opening source/final pair changed'
    validate_fill(drafts);assert pack['overrides']['1274']['detail']==drafts['1274']['detail']
    assert next(row for row in rows if row['id']==1274)['en']=='The Missing Diplomat', 'Opening English quest identity changed'
    previous,old_rows,*_=compose(prior)
    assert previous['1274']['detail'] is None, 'Opening repair prior was not null'
    # Exact1.2.27 is a one-field repair. Later releases retain the fixed prefix;
    # generic composition validates their separately reviewed appended packs.
    if opening_only:
        assert old_rows==rows, 'Opening repair changed catalog keys/aliases'
        expected=json.loads(json.dumps(previous));expected['1274']['detail']=drafts['1274']['detail']
        assert drafts==expected, 'Opening release changed earlier quest fields'
    load_labels(manifest)

def _builder_labels(source):
    matches=re.findall(r'^labels=(\{[^\n]*\})$',source,re.M)
    assert len(matches)==1, 'Builder labels exact anchor changed'
    assert text_sha('labels='+matches[0])==LABELS_ANCHOR_SHA, 'Preserved builder label literals changed'
    labels=ast.literal_eval(matches[0])
    assert set(labels)=={'objective','priest','priestess'}, 'Preserved builder labels changed'
    return matches[0],labels

def expected_labels(source,manifest):
    _,labels=_builder_labels(source.decode('utf8'))
    labels.update(load_labels(manifest))
    return labels

def patched_builder_source(source,manifest):
    if not enabled(manifest):return source
    original=source.decode('utf8');anchor,labels=_builder_labels(original)
    labels.update(load_labels(manifest))
    # Preserve existing literal bytes, appending only reviewed new labels.
    addition=','.join(repr(key)+':'+repr(labels[key]) for key in ('sir','madam'))
    result=_replace(original,'labels='+anchor,'labels='+anchor[:-1]+','+addition+'}','Builder labels')
    return result.encode('utf8')

def patched_term_source(source,manifest):
    if not enabled(manifest):return source
    text=source.decode('utf8')
    old='  identities=identities or {}\n  local saved=T.Restore()\n'
    new='''  identities=identities or {}
  -- Refuse before restoring history or creating a learning/cache snapshot.
  for index,entry in ipairs(fields) do
    local text=type(entry)=="table" and entry.text or entry
    local field=type(entry)=="table" and entry.field or tostring(index)
    if text:lower():find("<sir/madam>",1,true) then
      if id~=1274 or field~="detail" then return nil,nil,"unsupported_runtime_marker" end
      local value=identities.honorific
      if type(value)~="string" or (value~=A.labels.sir and value~=A.labels.madam) then
        return nil,nil,"identity_unavailable"
      end
    end
  end
  local saved=T.Restore()
'''
    text=_replace(text,old,new,'Term preflight')
    old='          elseif lower=="priest/priestess" then\n'
    new='          elseif lower=="sir/madam" then replacement=identities.honorific\n'+old
    text=_replace(text,old,new,'Term honorific marker')
    return text.encode('utf8')

def patched_bridge_source(source,manifest):
    if not enabled(manifest):return source
    text=source.decode('utf8')
    old='''local function identities()
  local priest=read(UnitSex,"player")==3 and A.labels.priestess or A.labels.priest
  return {name=safeIdentity(UnitName),
    class=identityLabel("class",identityFunction("class")),
    race=identityLabel("race",identityFunction("race")),priest={en=priest,full=priest}}
end
local function show(id,stage,preview)
'''
    new='''local function identities()
  local sex=read(UnitSex,"player")
  local priest=sex==3 and A.labels.priestess or A.labels.priest
  local honorific
  if sex==2 then honorific=A.labels.sir
  elseif sex==3 then honorific=A.labels.madam end
  return {name=safeIdentity(UnitName),
    class=identityLabel("class",identityFunction("class")),
    race=identityLabel("race",identityFunction("race")),priest={en=priest,full=priest},honorific=honorific}
end
local function honorificFallback(id,stage,q,values)
  if id==1274 and stage=="detail" and q and q.detail and q.detail:lower():find("<sir/madam>",1,true) then
    local value=values.honorific
    if type(value)~="string" or (value~=A.labels.sir and value~=A.labels.madam) then return "identity_unavailable" end
  end
end
local function matchingCapture(id,stage,q)
  if phase~=stage or read(GetQuestID)~=id then return nil end
  local row=MMNorthshireCaptures and MMNorthshireCaptures[id]
  local state=row and row.states and row.states[stage]
  if state and state.catalogTitle==q.en and state.titleMatch==true and matchesTitle(q,state.title) then return state end
end
local function show(id,stage,preview,values)
'''
    text=_replace(text,old,new,'Bridge identities')
    old='''      local expanded,commit=A.TermIntroductions.Prepare(id,stage,preview,fields,identities())
      body="|cffffd200"..expanded[1].."|r\\n\\n"..expanded[2]
'''
    new='''      local expanded,commit,reason=A.TermIntroductions.Prepare(id,stage,preview,fields,values or identities())
      local captured=not preview and matchingCapture(id,stage,q)
      if not expanded then
        if captured and (captured.translationFallback==nil or captured.translationFallback=="identity_unavailable") then captured.translationFallback=reason end
        return false
      end
      if captured and captured.translationFallback=="identity_unavailable" then captured.translationFallback=nil end
      body="|cffffd200"..expanded[1].."|r\\n\\n"..expanded[2]
'''
    text=_replace(text,old,new,'Bridge Prepare result')
    text=_replace(text,'local function capture(id,stage,manual)\n','local function capture(id,stage,manual,values)\n','Bridge capture signature')
    old='  elseif q[stage]==nil then state.translationFallback="state_absent_or_held" end\n'
    new='  elseif q[stage]==nil then state.translationFallback="state_absent_or_held"\n  else state.translationFallback=honorificFallback(id,stage,q,values or identities()) end\n'
    text=_replace(text,old,new,'Bridge capture fallback')
    old='''    capture(id,expectedPhase);live={id=id,stage=expectedPhase}
    if auto then show(id,expectedPhase,false) end
'''
    new='''    local values=identities()
    capture(id,expectedPhase,nil,values);live={id=id,stage=expectedPhase}
    if auto then show(id,expectedPhase,false,values) end
'''
    text=_replace(text,old,new,'Bridge shared identity snapshot')
    return text.encode('utf8')

def reviewed_honorific_release_test_source(source,drafts,manifest):
    if not enabled(manifest):return source
    validate_fill(drafts)
    sources=read(ROOT/PACK/'english-sources.json')
    assert text_sha(sources['1274']['english']['detail'])==SOURCE_SHA, 'Historical probe requires pinned opening English'
    load_labels(manifest)
    return _replace(source,'for _,r in ipairs({{1274,"detail"}}) do','for _,r in ipairs({}) do','Historical1274 hold probe')
