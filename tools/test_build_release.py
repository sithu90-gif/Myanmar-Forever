import unittest
from build_release import BASE, classify_source_holds, reviewed_hold_test_source, reviewed_term_test_source

class SourceHoldReportTests(unittest.TestCase):
    def test_reviewed_fill_resolves_historical_hold_without_hiding_pending_states(self):
        old={'id':98021,'field':'complete','reason':'Race condition not yet established'}
        pending={'id':98435,'field':'detail','reason':'Unresolved branch'}
        outside={'id':999999,'field':'detail','reason':'Excluded source candidate'}
        drafts={'98021':{'complete':'Reviewed source-supported reply'},'98435':{'detail':None}}
        active,resolved=classify_source_holds(drafts,[old,pending,outside])
        self.assertEqual(active,[pending,outside])
        self.assertEqual(resolved,[old])
        self.assertEqual(old['reason'],'Race condition not yet established')


    def test_snapshot_hold_assertion_tracks_the_reviewed_manifest_field(self):
        original=(BASE/'BuildSource/tests.lua').read_text(encoding='utf8')
        pending={'98021':{'complete':None}}
        resolved={'98021':{'complete':'Reviewed literal Skyborne reply'},'97924':{'complete':'Reviewed camping reply'},'97279':{'progress':'Reviewed weapon reply'}}
        self.assertEqual(reviewed_hold_test_source(original,pending),original)
        current=reviewed_hold_test_source(original,resolved)
        self.assertNotIn('Unverified elf-specific completion released',current)
        self.assertIn("assert(A.window:IsShown(),'Source-reviewed Skyborne completion missing')",current)
        self.assertIn('Source-reviewed camping completion missing',current)
        self.assertIn('Source-reviewed custom progress or capture missing',current)
        with self.assertRaises(AssertionError):
            reviewed_hold_test_source('Changed historical test',resolved)



    def test_term_learning_uses_a_still_held_probe_after_source_resolution(self):
        original=(BASE/'BuildSource/term_tests.lua').read_text(encoding='utf8')
        self.assertEqual(reviewed_term_test_source(original,{'98021':{'complete':None}}),original)
        resolved={'98021':{'complete':'Reviewed reply'},'842':{'complete':None}}
        current=reviewed_term_test_source(original,resolved)
        self.assertIn("liveShow(842,'QUEST_COMPLETE');assert(not A.window:IsShown());emptySeen()",current)
        self.assertNotIn("liveShow(98021,'QUEST_COMPLETE');assert(not A.window:IsShown());emptySeen()",current)
        with self.assertRaises(AssertionError):
            reviewed_term_test_source(original,{'98021':{'complete':'Reviewed reply'},'842':{'complete':'Newly reviewed'}})
        with self.assertRaises(AssertionError):
            reviewed_term_test_source('Changed historical probe',resolved)



class ReviewedRouteExclusionTests(unittest.TestCase):
    def exclusion_probe(self):
        import re
        original=(BASE/'BuildSource/tests.lua').read_text(encoding='utf8')
        pattern=r"for _,id in ipairs\(\{[^\n]+\}\) do\n  assert\(not A\.quests\[id\],'Out-of-scope/placeholder quest released'\)\nend"
        return re.search(pattern,original).group()

    def reviewed(self):
        return {q:{f:'Reviewed source text' for f in ('title','detail','objective','complete')} for q in ('467','466')}

    def run_probe(self,source,extra=False):
        from lupa.lua51 import LuaRuntime
        lua=LuaRuntime(register_eval=False,register_builtins=False)
        lua.execute("A={quests={[467]={en=\"Stonegear's Search\"},[466]={en='Search for Incendicite'}}}")
        if extra:lua.execute("A.quests[5841]={en='Unreviewed placeholder'}")
        lua.execute(source)

    def test_reviewed_stonegear_routes_leave_only_their_historical_exclusions(self):
        from lupa.lua51 import LuaError
        original=self.exclusion_probe()
        with self.assertRaises(LuaError):self.run_probe(original)
        current=reviewed_hold_test_source(original,self.reviewed())
        self.run_probe(current)
        with self.assertRaises(LuaError):self.run_probe(current,extra=True)
        self.assertEqual(reviewed_hold_test_source(original,{}),original)
        self.assertIn('467,466',(BASE/'BuildSource/tests.lua').read_text(encoding='utf8'))

    def test_current_choksul_route_requires_review_and_preserves_other_placeholders(self):
        from lupa.lua51 import LuaRuntime, LuaError
        original=self.exclusion_probe()
        drafts={'256':{f:'Reviewed current source' for f in ('title','detail','objective','progress','complete')}}
        def run(source,title="WANTED: Chok'sul",placeholder=False):
            lua=LuaRuntime(register_eval=False,register_builtins=False)
            lua.globals().quest_title=title
            lua.execute('A={quests={[256]={en=quest_title}}}')
            if placeholder:lua.execute("A.quests[5841]={en='Unreviewed placeholder'}")
            lua.execute(source)
        with self.assertRaises(LuaError):run(original)
        current=reviewed_hold_test_source(original,drafts)
        run(current)
        with self.assertRaises(LuaError):run(current,title='Wrong same-title quest')
        with self.assertRaises(LuaError):run(current,placeholder=True)
        with self.assertRaises(AssertionError):
            reviewed_hold_test_source(original,{'256':{'title':'Unreviewed title'}})
        with self.assertRaises(AssertionError):reviewed_hold_test_source('Changed historical exclusion',drafts)
        self.assertIn('86776,256,2500',(BASE/'BuildSource/tests.lua').read_text(encoding='utf8'))

    def test_title_only_placeholder_cannot_remove_route_exclusion(self):
        with self.assertRaises(AssertionError):
            reviewed_hold_test_source(self.exclusion_probe(),{'467':{'title':'Unreviewed title only'}})

    def test_changed_snapshot_exclusion_anchor_requires_explicit_review(self):
        with self.assertRaises(AssertionError):
            reviewed_hold_test_source('Changed historical exclusion',self.reviewed())


    def test_reviewed_forever_forge_requires_exact_reviewed_fields_and_identity(self):
        import json,hashlib
        from lupa.lua51 import LuaRuntime,LuaError
        source=BASE/'BuildSource/tests.lua'
        preserved=source.read_bytes()
        original=self.exclusion_probe()
        pack=json.loads((BASE.parent/'translations/scheduled-routes-v1.2.23/pack.json').read_text(encoding='utf8'))
        fields=pack['drafts']['86776']
        def run(code,title='Ingredients for the Forge',placeholder=False):
            lua=LuaRuntime(register_eval=False,register_builtins=False)
            lua.globals().quest_title=title
            lua.execute("A={quests={[86776]={en=quest_title}}}")
            if placeholder:lua.execute("A.quests[5841]={en='Unreviewed placeholder'}")
            lua.execute(code)
        with self.assertRaises(LuaError):run(original)
        current=reviewed_hold_test_source(original,{'86776':fields})
        run(current)
        with self.assertRaises(LuaError):run(current,title='Wrong same-title source')
        with self.assertRaises(LuaError):run(current,placeholder=True)
        with self.assertRaises(AssertionError):
            reviewed_hold_test_source(original,{'86776':{'title':fields['title']}})
        wrong=dict(fields);wrong['objective']=fields['objective'].replace('10','11')
        self.assertNotEqual(wrong,fields)
        with self.assertRaises(AssertionError):reviewed_hold_test_source(original,{'86776':wrong})
        with self.assertRaises(AssertionError):reviewed_hold_test_source('Changed historical exclusion',{'86776':fields})
        self.assertEqual(source.read_bytes(),preserved)



    def test_reviewed_alliance_reagents_require_exact_fields_and_keep_other_exclusions(self):
        import copy,json
        from lupa.lua51 import LuaRuntime,LuaError
        source=BASE/'BuildSource/tests.lua';preserved=source.read_bytes()
        original=self.exclusion_probe()
        fields=json.loads((BASE.parent/'translations/scheduled-routes-v1.2.34/pack.json').read_text(encoding='utf8'))['drafts']
        drafts={qid:fields[qid] for qid in ('2500','2501')}
        def run(code,wrong_title=False,placeholder=False):
            lua=LuaRuntime(register_eval=False,register_builtins=False)
            lua.execute("A={quests={[2500]={en='Badlands Reagent Run'},[2501]={en='Badlands Reagent Run II'}}}")
            if wrong_title:lua.execute("A.quests[2501].en='Wrong route identity'")
            if placeholder:lua.execute("A.quests[5841]={en='Unreviewed placeholder'}")
            lua.execute(code)
        with self.assertRaises(LuaError):run(original)
        current=reviewed_hold_test_source(original,drafts)
        run(current)
        for qid in drafts:
            for field in ('title','detail','objective','progress','complete'):
                wrong=copy.deepcopy(drafts);wrong[qid][field]+=' Changed'
                with self.subTest(qid=qid,field=field),self.assertRaises(AssertionError):reviewed_hold_test_source(original,wrong)
            with self.assertRaises(AssertionError):reviewed_hold_test_source(original,{qid:{'title':drafts[qid]['title']}})
        with self.assertRaises(LuaError):run(current,wrong_title=True)
        with self.assertRaises(LuaError):run(current,placeholder=True)
        with self.assertRaises(AssertionError):reviewed_hold_test_source('Changed historical exclusion',drafts)
        self.assertEqual(reviewed_hold_test_source(original,{}),original)
        self.assertEqual(source.read_bytes(),preserved)


class HonorificCapabilityTests(unittest.TestCase):
    def setUp(self):
        import honorific_runtime as h
        self.h=h
        self.on={'version':'1.2.27','runtimeFeatures':{'sirMadamOpeningV1':True},'packs':[h.PACK]}

    def test_manifest_capability_is_explicit_strict_boolean(self):
        self.assertFalse(self.h.enabled({}))
        self.assertFalse(self.h.enabled({'runtimeFeatures':{'sirMadamOpeningV1':False}}))
        self.assertTrue(self.h.enabled(self.on))
        for value in ('true',1,0,None,[],{}):
            with self.subTest(value=value),self.assertRaises(AssertionError):
                self.h.enabled({'runtimeFeatures':{'sirMadamOpeningV1':value}})
        for features in (None,[],{'unknown':True}):
            with self.subTest(features=features),self.assertRaises(AssertionError):
                self.h.enabled({'runtimeFeatures':features})

    def test_disabled_transforms_preserve_exact_bytes_and_old_held_probe(self):
        from build_release import ROOT,read,compose
        previous=read(ROOT/'releases/1.2.26.json')
        for name,transform in [('QuestBridge.lua',self.h.patched_bridge_source),('TermIntroductions.lua',self.h.patched_term_source),('BuildSource/build.py',self.h.patched_builder_source)]:
            original=(BASE/name).read_bytes()
            self.assertEqual(transform(original,previous),original)
            self.assertEqual(transform(b'changed anchors\r\n',{}),b'changed anchors\r\n')
        original=(ROOT/'tools/release_tests.lua').read_text(encoding='utf8')
        self.assertEqual(self.h.reviewed_honorific_release_test_source(original,{},previous),original)
        self.assertIn('for _,r in ipairs({{1274,"detail"}}) do',original)
        drafts,rows,*_=compose(previous)
        self.assertIsNone(drafts['1274']['detail'])
        self.assertEqual(len(drafts),2186)

    def test_enabled_runtime_transforms_require_every_exact_anchor(self):
        for name,transform,anchors in [
          ('QuestBridge.lua',self.h.patched_bridge_source,['local function identities()','local function show(id,stage,preview)','local function capture(id,stage,manual)','local expanded,commit=A.TermIntroductions.Prepare','elseif q[stage]==nil then','capture(id,expectedPhase);live=']),
          ('TermIntroductions.lua',self.h.patched_term_source,['  local saved=T.Restore()','elseif lower=="priest/priestess" then'])]:
            original=(BASE/name).read_bytes()
            self.assertNotEqual(transform(original,self.on),original)
            for anchor in anchors:
                with self.subTest(anchor=anchor),self.assertRaises(AssertionError):
                    transform(original.replace(anchor.encode(),b'changed'),self.on)
            with self.assertRaises(AssertionError):transform(original+original,self.on)

    def test_builder_adds_only_reviewed_labels_and_keeps_old_literals(self):
        from unittest.mock import patch
        original=(BASE/'BuildSource/build.py').read_bytes()
        labels={'sir':'Sir (TEST)','madam':'Madam (TEST)'}
        with patch.object(self.h,'load_labels',return_value=labels):
            result=self.h.patched_builder_source(original,self.on)
            self.assertIn(b"'sir':'Sir (TEST)','madam':'Madam (TEST)'",result)
            self.assertEqual(self.h.expected_labels(original,self.on)['sir'],labels['sir'])
            self.assertIn(self.h._builder_labels(original.decode())[0][:-1].encode(),result)
            with self.assertRaises(AssertionError):self.h.patched_builder_source(b'labels={}',self.on)
            with self.assertRaises(AssertionError):self.h.patched_builder_source(original+original,self.on)
            with self.assertRaises(AssertionError):self.h.patched_builder_source(original.replace(b'Priest (',b'Priest changed ('),self.on)

    def fixture(self):
        import json
        from build_release import ROOT,read,compose
        previous=read(ROOT/'releases/1.2.26.json')
        drafts,rows,*_=compose(previous)
        held=read(ROOT/'translations/scheduled-routes-v1.2.23/evidence/alliance_routes/held-fields.json')[0]
        text=held['authorOriginalEditedProposal']
        pack={'rows':[],'drafts':{},'overrides':{'1274':{'detail':text}},'pronunciations':{},'annotationExceptions':{},'heldFields':[]}
        sources={'1274':{'english':{'title':'The Missing Diplomat','detail':held['sourceEnglish']}}}
        audit=[{'id':1274,'fields':{'detail':{'englishSHA256':self.h.SOURCE_SHA,'myanmarSHA256':self.h.FINAL_SHA}}}]
        values={'pack.json':pack,'english-sources.json':sources,'review-audit.json':audit}
        current=json.loads(json.dumps(drafts));current['1274']['detail']=text
        manifest={'version':'1.2.27','packs':previous['packs']+[self.h.PACK],'runtimeFeatures':{'sirMadamOpeningV1':True}}
        return previous,drafts,rows,current,manifest,values

    def test_composition_conserves_every_prior_quest_field_and_row(self):
        import copy
        from unittest.mock import patch
        previous,drafts,rows,current,manifest,values=self.fixture()
        real_read=self.h.read
        def fixture_read(path):return values[path.name] if path.parent.name=='diplomat-opening-v1.2.27' else real_read(path)
        compose=lambda old:(copy.deepcopy(drafts),copy.deepcopy(rows))
        with patch.object(self.h,'read',side_effect=fixture_read),patch.object(self.h,'load_labels',return_value={'sir':'TEST','madam':'TEST'}):
            self.h.validate_composition(manifest,current,rows,compose)
            for qid,field in [('7','detail'),('86776','progress'),('1274','title')]:
                altered=copy.deepcopy(current);altered[qid][field]+=' changed'
                with self.subTest(qid=qid,field=field),self.assertRaises(AssertionError):self.h.validate_composition(manifest,altered,rows,compose)
            bad_rows=copy.deepcopy(rows);bad_rows[0]['enAliases']=['unexpected alias']
            with self.assertRaises(AssertionError):self.h.validate_composition(manifest,current,bad_rows,compose)
            prior_changed=copy.deepcopy(drafts);prior_changed['1274']['detail']='not null'
            with self.assertRaises(AssertionError):self.h.validate_composition(manifest,current,rows,lambda old:(prior_changed,rows))

    def test_capability_pack_source_final_and_marker_scope_fail_closed(self):
        import copy
        from unittest.mock import patch
        previous,drafts,rows,current,manifest,values=self.fixture()
        real_read=self.h.read
        def fixture_read(path):return values[path.name] if path.parent.name=='diplomat-opening-v1.2.27' else real_read(path)
        compose=lambda old:(copy.deepcopy(drafts),copy.deepcopy(rows))
        with patch.object(self.h,'read',side_effect=fixture_read),patch.object(self.h,'load_labels',return_value={}):
            with self.assertRaises(AssertionError):self.h.validate_composition({'packs':manifest['packs']},current,rows,compose)
            with self.assertRaises(AssertionError):self.h.validate_composition({'packs':previous['packs'],'runtimeFeatures':{'sirMadamOpeningV1':True}},current,rows,compose)
            for mutate in ('extra_location','duplicate','deleted','case','final'):
                changed=copy.deepcopy(current)
                if mutate=='extra_location':changed['7']['detail']+=' <sir/madam>'
                elif mutate=='duplicate':changed['1274']['detail']+=' <sir/madam>'
                elif mutate=='deleted':changed['1274']['detail']=changed['1274']['detail'].replace('<sir/madam>','')
                elif mutate=='case':changed['1274']['detail']=changed['1274']['detail'].replace('<sir/madam>','<Sir/Madam>')
                else:changed['1274']['detail']+=' changed'
                with self.subTest(mutation=mutate),self.assertRaises(AssertionError):self.h.validate_composition(manifest,changed,rows,compose)
            values['english-sources.json']['1274']['english']['detail']+=' changed'
            with self.assertRaises(AssertionError):self.h.validate_composition(manifest,current,rows,compose)

    def test_repair_pack_rejects_extra_additions_and_overrides(self):
        import copy
        from unittest.mock import patch
        previous,drafts,rows,current,manifest,values=self.fixture()
        real_read=self.h.read
        for change in ('new_record','extra_override','prior_hash','held','annotation'):
            modified=copy.deepcopy(values)
            pack=modified['pack.json']
            if change=='new_record':pack['drafts']={'999999':{}}
            elif change=='extra_override':pack['overrides']['1274']['complete']='extra'
            elif change=='prior_hash':pack['overridePriorSHA256']={'1274':{'detail':'unused'}}
            elif change=='held':pack['heldFields']=[{'id':1274,'field':'detail'}]
            else:pack['annotationExceptions']={'extra':'entry'}
            def fixture_read(path):return modified[path.name] if path.parent.name=='diplomat-opening-v1.2.27' else real_read(path)
            with self.subTest(change=change),patch.object(self.h,'read',side_effect=fixture_read),self.assertRaises(AssertionError):
                self.h.validate_composition(manifest,current,rows,lambda old:(drafts,rows))

    def test_historical_hold_adapter_changes_only_its_one_exact_anchor(self):
        from unittest.mock import patch
        from build_release import ROOT
        _,_,_,current,_,values=self.fixture()
        original=(ROOT/'tools/release_tests.lua').read_text(encoding='utf8')
        with patch.object(self.h,'read',return_value=values['english-sources.json']),patch.object(self.h,'load_labels',return_value={}):
            changed=self.h.reviewed_honorific_release_test_source(original,current,self.on)
            self.assertEqual(changed,original.replace('for _,r in ipairs({{1274,"detail"}}) do','for _,r in ipairs({}) do'))
            with self.assertRaises(AssertionError):self.h.reviewed_honorific_release_test_source(original+original,current,self.on)
            with self.assertRaises(AssertionError):self.h.reviewed_honorific_release_test_source('changed',current,self.on)
            current['1274']['detail']+=' unreviewed'
            with self.assertRaises(AssertionError):self.h.reviewed_honorific_release_test_source(original,current,self.on)

    def test_label_provenance_cardinality_keys_hashes_paths_and_language(self):
        import copy,json,hashlib,tempfile
        from unittest.mock import patch
        from pathlib import Path
        with tempfile.TemporaryDirectory(prefix='honorific-unit-fixtures-') as temporary:
            root=Path(temporary);directory=root/self.h.PACK;(directory/'evidence').mkdir(parents=True)
            fixtures={
              'request':{'text':['Sir','Madam'],'targetLangs':['MY'],'context':'Synthetic unit fixture; never release evidence.'},
              'response':{'structuredContent':{'translations':[{'targetLang':'MY','translations':[{'text':'Synthetic raw Sir','detectedSourceLanguage':'EN'},{'text':'Synthetic raw Madam','detectedSourceLanguage':'EN'}]}]}},
              'index':[{'kind':'honorific_label','key':key,'text':en,'requestIndex':position,'responseIndex':position,'responseTargetIndex':0,'englishSHA256':self.h.text_sha(en)} for position,(key,en) in enumerate([('sir','Sir'),('madam','Madam')])]}
            records={}
            for position,(key,en) in enumerate((('sir','Sir'),('madam','Madam'))):
                pronunciation=chr(0x1000+position)
                records[key]={'en':en,'pronunciation':pronunciation,'englishSHA256':self.h.text_sha(en),
                    'rawDeepLSHA256':self.h.text_sha(fixtures['response']['structuredContent']['translations'][0]['translations'][position]['text']),
                    'finalLabelSHA256':self.h.text_sha(en+' ('+pronunciation+')'),
                    'requestIndex':position,'responseIndex':position,'responseTargetIndex':0,
                    'reviewStatus':{'sourceAssisted':'pass','native':'pending'}}
            def save(data,labels,rehash=True):
                for kind,content in data.items():
                    path=directory/'evidence'/f'{kind}.json';path.write_text(json.dumps(content),encoding='utf8')
                    for record in labels.values():
                        record[kind+'File']='evidence/'+path.name
                        if rehash:record[kind+'SHA256']=hashlib.sha256(path.read_bytes()).hexdigest()
                (directory/'honorific-labels.json').write_text(json.dumps(labels),encoding='utf8')
            save(fixtures,records)
            with patch.object(self.h,'ROOT',root):
                self.assertEqual(set(self.h.load_labels(self.on)),{'sir','madam'})
                for mutation in ('request_cardinality','request_language','response_cardinality','response_language','source_language','tool_error','index_cardinality','index_key','mapping','raw_hash','file_hash','final_hash','extra_label','path_escape','review_status'):
                    data=copy.deepcopy(fixtures);labels=copy.deepcopy(records)
                    if mutation=='request_cardinality':data['request']['text'].append('Extra')
                    elif mutation=='request_language':data['request']['targetLangs']=['EN']
                    elif mutation=='response_cardinality':data['response']['structuredContent']['translations'][0]['translations'].pop()
                    elif mutation=='response_language':data['response']['structuredContent']['translations'][0]['targetLang']='EN'
                    elif mutation=='source_language':data['response']['structuredContent']['translations'][0]['translations'][0]['detectedSourceLanguage']='DE'
                    elif mutation=='tool_error':data['response']['isError']=True
                    elif mutation=='index_cardinality':data['index'].pop()
                    elif mutation=='index_key':data['index'][0]['key']='madam'
                    elif mutation=='mapping':labels['sir']['responseIndex']=1
                    elif mutation=='raw_hash':labels['sir']['rawDeepLSHA256']='0'*64
                    elif mutation=='final_hash':labels['sir']['finalLabelSHA256']='0'*64
                    elif mutation=='extra_label':labels['extra']=copy.deepcopy(labels['sir'])
                    elif mutation=='review_status':labels['sir']['reviewStatus']['native']='pass'
                    save(data,labels)
                    if mutation in ('file_hash','path_escape'):
                        if mutation=='file_hash':labels['sir']['requestSHA256']='0'*64
                        else:labels['sir']['requestFile']='../outside.json'
                        (directory/'honorific-labels.json').write_text(json.dumps(labels),encoding='utf8')
                    with self.subTest(mutation=mutation),self.assertRaises(AssertionError):self.h.load_labels(self.on)
                save(fixtures,records)

    def test_placeholder_counter_preserves_honorific_case_and_quantity(self):
        from build_release import validate_fields,text_sha
        english='Hello, <sir/madam>. Help 2 people.'
        def check(text):
            source={'english':{'detail':english}}
            audit={'fields':{'detail':{'englishSHA256':text_sha(english),'myanmarSHA256':text_sha(text)}}}
            validate_fields('1274',{'detail':text},source,audit,set())
        check('Hello, <sir/madam>. Help 2 people.')
        for text in ('Hello, <Sir/Madam>. Help 2 people.','Hello. Help 2 people.','Hello, <sir/madam>. Help 3 people.'):
            with self.subTest(text=text),self.assertRaises(AssertionError):check(text)



class HonorificFutureReleaseTests(unittest.TestCase):
    """Synthetic fixtures test real source/hash composition, never language quality."""
    def fixture(self):
        import copy
        import build_release as b
        import honorific_runtime as h
        opening=b.read(b.ROOT/'releases/1.2.27.json')
        future=copy.deepcopy(opening);future['version']='1.2.28'
        relative='translations/synthetic-unit-future-v1.2.28';future['packs'].append(relative)
        rows=[];drafts={};sources={};audit=[]
        for qid in range(999001,999051):
            key=str(qid)
            en={'title':'Synthetic fixture '+key,'detail':'Synthetic unit source.','objective':None,'progress':None,'complete':None}
            fields={'title':chr(0x1000)+' '+key,'detail':chr(0x1000),'objective':None,'progress':None,'complete':None}
            rows.append({'id':qid,'en':en['title']});drafts[key]=fields;sources[key]={'english':en}
            audit.append({'id':qid,'fields':{field:{'englishSHA256':b.text_sha(en[field]),'myanmarSHA256':b.text_sha(text)} for field,text in fields.items()}})
        values={'pack.json':{'rows':rows,'drafts':drafts,'overrides':{},'pronunciations':{},'annotationExceptions':{},'heldFields':[]},'english-sources.json':sources,'review-audit.json':audit}
        return b,h,opening,future,values,b.ROOT/relative

    def patches(self,b,values,folder):
        import copy,hashlib,json
        from unittest.mock import patch
        from contextlib import ExitStack
        original_read=b.read;original_sha=b.sha
        def read(path):return copy.deepcopy(values[path.name]) if path.parent==folder else original_read(path)
        def sha(path):return hashlib.sha256(json.dumps(values[path.name],ensure_ascii=False,sort_keys=True).encode()).hexdigest() if path.parent==folder else original_sha(path)
        stack=ExitStack();stack.enter_context(patch.object(b,'read',side_effect=read));stack.enter_context(patch.object(b,'sha',side_effect=sha));return stack

    def test_future_daily_batch50_passes_complete_composer(self):
        b,h,opening,future,values,folder=self.fixture()
        with self.patches(b,values,folder):
            old,oldrows,*_=b.compose(opening);new,newrows,*_=b.compose(future)
        self.assertEqual(len(new),len(old)+50)
        self.assertEqual(newrows[:len(oldrows)],oldrows)
        self.assertEqual({qid:new[qid] for qid in old},old)
        self.assertEqual(len(values['pack.json']['drafts']),50)

    def test_future_override_still_requires_exact_prior_hash(self):
        b,h,opening,future,values,folder=self.fixture()
        old,oldrows,*_=b.compose(opening)
        text=chr(0x1000)*2;en='Synthetic reviewed change.'
        values['pack.json']['overrides']={'7':{'detail':text}}
        values['english-sources.json']['7']={'english':{'title':next(r['en'] for r in oldrows if r['id']==7),'detail':en}}
        values['review-audit.json'].append({'id':7,'fields':{'detail':{'englishSHA256':b.text_sha(en),'myanmarSHA256':b.text_sha(text)}}})
        with self.patches(b,values,folder):
            with self.assertRaisesRegex(AssertionError,'Override requires the exact prior translation hash'):b.compose(future)
            values['pack.json']['overridePriorSHA256']={'7':{'detail':'0'*64}}
            with self.assertRaisesRegex(AssertionError,'Override requires the exact prior translation hash'):b.compose(future)
            values['pack.json']['overridePriorSHA256']['7']['detail']=b.text_sha(old['7']['detail'])
            result=b.compose(future)[0]
            self.assertEqual(len(result),len(old)+50);self.assertEqual(result['7']['detail'],text)

    def test_exact_opening_release_still_rejects_new_records_and_other_field_edits(self):
        import copy
        b,h,opening,future,values,folder=self.fixture()
        bad=copy.deepcopy(future);bad['version']='1.2.27'
        with self.patches(b,values,folder),self.assertRaisesRegex(AssertionError,'Opening release may only append its repair pack'):b.compose(bad)
        current,rows,*_=b.compose(opening)
        changed=copy.deepcopy(current);changed['7']['detail']+=chr(0x1000)
        with self.assertRaisesRegex(AssertionError,'Opening release changed earlier quest fields'):h.validate_composition(opening,changed,rows,b.compose)
        changed=copy.deepcopy(current);changed['999999']={'title':chr(0x1000),'detail':None,'objective':None,'progress':None,'complete':None}
        with self.assertRaisesRegex(AssertionError,'Opening release changed earlier quest fields'):h.validate_composition(opening,changed,rows,b.compose)

    def test_future_requires_unchanged_repair_prefix_and_pinned_marker(self):
        import copy
        from unittest.mock import patch
        b,h,opening,future,values,folder=self.fixture();current,rows,*_=b.compose(opening)
        for mutation in ('reorder','remove_repair','remove_old'):
            bad=copy.deepcopy(future)
            if mutation=='reorder':bad['packs'][0],bad['packs'][1]=bad['packs'][1],bad['packs'][0]
            elif mutation=='remove_repair':bad['packs'].remove(h.PACK)
            else:bad['packs'].pop(0)
            with self.subTest(mutation=mutation),self.assertRaisesRegex(AssertionError,'must preserve unchanged'):h.validate_composition(bad,current,rows,b.compose)
        for mutation in ('extra','case','deleted','duplicate','final'):
            changed=copy.deepcopy(current)
            if mutation=='extra':changed['7']['detail']+=' <sir/madam>'
            elif mutation=='case':changed['1274']['detail']=changed['1274']['detail'].replace('<sir/madam>','<Sir/Madam>')
            elif mutation=='deleted':changed['1274']['detail']=changed['1274']['detail'].replace('<sir/madam>','')
            elif mutation=='duplicate':changed['1274']['detail']+=' <sir/madam>'
            else:changed['1274']['detail']+=chr(0x1000)
            with self.subTest(mutation=mutation),self.assertRaises(AssertionError):h.validate_composition(future,changed,rows,b.compose)
        real_read=h.read
        def changed_source(path):
            value=real_read(path)
            if path==h.ROOT/h.PACK/'english-sources.json':value['1274']['english']['detail']+=' changed'
            return value
        with patch.object(h,'read',side_effect=changed_source),self.assertRaisesRegex(AssertionError,'Pinned opening English changed'):h.validate_composition(future,current,rows,b.compose)

    def test_opt_in_requires_stable_numeric_version_at_least_1_2_27(self):
        b,h,opening,future,values,folder=self.fixture()
        for version in (None,1,'1.2.26','0.6.2','1.02.28','1.2.28-beta','1.2',' 1.2.27','1.2.27 '):
            manifest={'runtimeFeatures':{'sirMadamOpeningV1':True},'version':version}
            with self.subTest(version=version),self.assertRaisesRegex(AssertionError,'Honorific capability requires'):h.enabled(manifest)
        for version in ('1.2.27','1.2.28','1.10.0','2.0.0'):
            self.assertTrue(h.enabled({'runtimeFeatures':{'sirMadamOpeningV1':True},'version':version}))
        self.assertFalse(h.enabled({'version':'0.6.2'}))
        self.assertEqual(h.patched_term_source(b'original bytes',{'version':'0.6.2'}),b'original bytes')


if __name__=='__main__':
    unittest.main()
