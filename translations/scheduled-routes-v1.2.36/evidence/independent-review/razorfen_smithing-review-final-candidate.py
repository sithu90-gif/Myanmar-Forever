from pathlib import Path
import json,hashlib,sys,datetime,re
I=Path(__file__).resolve().parent;W=I.parent;O=W/'razorfen_smithing';C=W/'root-reviewed/razorfen_smithing';P=W.parents[1];R=P/'work/Myanmar-Forever-v1.2.36'
rd=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
th=lambda t:hashlib.sha256(t.encode('utf-8')).hexdigest() if t is not None else None
originalReport=I/'razorfen_smithing.json'; originalHash='34033f599bd9b4bc274d770caeb4dd17d959e2dcdc9d060fbb2d185b3a57e281'; manifestFile=O/'frozen-artifact-hashes.json'; manifestHash='69112d06d567bb2b52797150e395bd8931a0db5f958be0ecacc7ee14a4e9f02f'
manifest=rd(manifestFile)
def immutable():
    assert sha(manifestFile)==manifestHash and len(manifest['sha256'])==49
    assert all(sha(O/n)==h for n,h in manifest['sha256'].items())
    assert sha(originalReport)==originalHash
immutable();prior=rd(originalReport);approved=rd(W/'approved-corrections.json')
assert prior['result']=='PASS' and approved['independentReportSHA256']['razorfen_smithing']==originalHash
assert approved['acceptedFields']['razorfen_smithing']==[] and approved['pronunciationOverrides']=={}
assert approved['annotationExceptionRemovals']['razorfen_smithing']==[]
assert not approved.get('annotationExceptionAdditions',{}).get('razorfen_smithing')
assert not any(x.get('partition')=='razorfen_smithing' for x in approved['additionalHolds'])
names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json']
assert {p.name for p in C.iterdir() if p.is_file()}==set(names)
before={n:sha(C/n) for n in names}
for n in names[:-1]:assert (C/n).read_bytes()==(O/n).read_bytes() and rd(C/n)==rd(O/n),(n,'Candidate differs from reviewed author')
accepted=rd(C/'accepted-corrections.json');assert accepted['changes']==[] and accepted['originalAuthorImmutable'] is True
sys.path.insert(0,str(R/'tools'));import build_release as b
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
edited=rd(C/'edited.json');english=rd(O/'english-sources.json');audit={str(q['id']):q for q in rd(C/'review-audit.json')};prov=rd(O/'comparison-provenance.json');holds=rd(O/'held-fields.json');FIELDS=['title','detail','objective','progress','complete'];rows=[]
assert len(edited)==13 and len(audit)==13 and set(edited)==set(english)==set(audit)
issues=lint(edited,rd(C/'pronunciations.json'),rd(C/'annotation-exceptions.json'));assert issues==[],issues
for q,fs in edited.items():
    b.validate_fields(q,fs,english[q],audit[q],{(str(h['id']),h['field']) for h in holds})
    assert set(fs)==set(FIELDS)
    fh={}
    for f in FIELDS:
        en=english[q]['english'][f];my=fs[f];eh=th(en);mh=th(my);a=audit[q]['fields'][f];p=prov['fields'][q][f]
        assert a['englishSHA256']==p['englishSHA256']==eh
        assert a['myanmarSHA256']==a['editedSHA256']==a['finalEditedSHA256']==p['editedSHA256']==mh
        for alias in a:
            if alias.casefold() in {'editedsha256','finaleditedsha256','myanmarsha256','readfinaleditedsha256','readmyanmarsha256'}:assert a[alias]==mh
        assert prior['quests'][next(i for i,x in enumerate(prior['quests']) if x['id']==int(q))]['fieldReview'][f]['englishSHA256']==eh
        assert prior['quests'][next(i for i,x in enumerate(prior['quests']) if x['id']==int(q))]['fieldReview'][f]['reviewedMyanmarSHA256']==mh
        if en is None:assert my is None
        else:
            assert len(en.split('\n\n'))==len(my.split('\n\n'))
            assert sorted(re.findall(r'<(?:name|class|race)>',en))==sorted(re.findall(r'<(?:name|class|race)>',my))
        fh[f]={'englishSHA256':eh,'myanmarSHA256':mh,'allCanonicalAndFinalAliases':'PASS','state':'enabled' if my is not None else 'unavailable'}
    rows.append({'id':int(q),'fieldSlotsChecked':FIELDS,'actualValidateFields':'PASS','hashAliases':fh,'semanticReviewApplicability':'Unchanged complete text matches the prior actual full bilingual/source-aware review; no second full reread claimed.'})
assert sum(t is not None for fs in edited.values() for t in fs.values())==63
assert holds==[] and edited['3525']['progress'] is None and edited['2755']['progress'] is None
immutable();after={n:sha(C/n) for n in names};assert before==after
for n in names[:-1]:assert (C/n).read_bytes()==(O/n).read_bytes()
report={'result':'PASS','partition':'razorfen_smithing','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'questIDs':13,'fieldSlots':65,'availableFields':63,'enabledFields':63,'unavailableFields':[{'id':3525,'field':'progress'},{'id':2755,'field':'progress'}],'formalHeldFields':0,'textChanges':0,'documentaryChanges':0,'pronunciationChanges':0,'acceptedCorrections':[],'priorIndependentReport':{'file':originalReport.name,'sha256Before':originalHash,'sha256After':sha(originalReport),'result':'PASS','reviewApplies':'Every unchanged field is byte-identical to the text already actually read against English and raw DeepL; no second full semantic reread is claimed.'},'approval':{'file':'approved-corrections.json','partitionIndependentReportHashPin':approved['independentReportSHA256']['razorfen_smithing'],'acceptedFields':[]},'derivationScript':{'file':'apply_candidates.py','sha256':sha(W/'apply_candidates.py'),'review':'Read actual script; candidate for this partition is a no-change copy. Reviewer did not run mutation script.'},'checks':{'allFourCandidateSourceFilesByteAndContentIdentical':'PASS','acceptedCorrectionsChangesEmpty':'PASS','actualLinguisticLint':'PASS','actualBuildReleaseValidateFields':'PASS for all13quests/all65slots','englishMyanmarAndAllCanonicalFinalHashAliases':'PASS for all65slots','priorReviewHashCorrespondence':'PASS for all65slots','paragraphsAndPlayerMarkers':'PASS','authorFrozenIntegrityBeforeAfter':'PASS49files plus manifest','candidateIntegrityBeforeAfter':'PASS5files','noCandidateAuthorProductGitStateOrSharedWrites':True},'quests':rows,'issues':[],'evidenceIssues':[],'frozenAuthor':{'manifestSHA256Before':manifestHash,'manifestSHA256After':sha(manifestFile),'filesCheckedBefore':49,'filesCheckedAfter':49,'mismatches':[],'allArtifactHashes':manifest['sha256']},'candidateHashesBefore':before,'candidateHashesAfter':after,'pending':{'nativeMyanmarProofreading':'pending','newPronunciationNativeReview':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested'},'sourceCaveatsRetained':prior['sourceCaveats'],'checkCommand':'work/venv/Scripts/python.exe -B -X utf8 work/morning-2026-12-08/independent-review/razorfen_smithing-review-final-candidate.py'}
assert set(report['candidateHashesAfter'])==set(names)
output=I/'razorfen_smithing-correction-review.json';output.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
immutable();assert {n:sha(C/n) for n in names}==after
print(json.dumps({'result':'PASS','report':str(output),'sha256':sha(output),'candidateHashesAfter':after,'actualSlots':65,'enabled':63,'all49FrozenUnchanged':True,'priorReviewUnchanged':True}))
