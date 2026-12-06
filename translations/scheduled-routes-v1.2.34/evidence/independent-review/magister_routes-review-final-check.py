from pathlib import Path
import json,hashlib,sys,re,datetime
ROOT=Path.cwd();W=ROOT/'work/morning-2026-12-07';P=W/'magister_routes';C=W/'root-reviewed/magister_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.34';read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();tsha=lambda s:hashlib.sha256(s.encode('utf8')).hexdigest() if s is not None else None
initial=read(O/'magister_routes.json');initial_sha=sha(O/'magister_routes.json');assert initial_sha=='9c5b74e9a0744b34a782f16eca9a638edac5c7514bde2118b8c222bc1b1bb374'
oldchecks=read(O/'magister_routes-review-checks.json');frozen=read(P/'frozen-artifact-hashes.json')['sha256'];registered=read(W/'frozen-author-manifests.json')['partitions']['magister_routes'];assert registered['sha256']==frozen and registered['manifestSHA256']==sha(P/'frozen-artifact-hashes.json')
def immutable():
    assert sha(O/'magister_routes.json')==initial_sha
    for n,h in initial['reviewerEvidenceSHA256'].items():assert sha(O/n)==h,(n,'Original review evidence changed')
    for n,h in initial['reviewerFreshSourceHashes'].items():assert sha(O/'magister_routes-review-sources'/n)==h
    for n,h in frozen.items():assert sha(P/n)==h,(n,'Frozen author changed')
    return {'result':'PASS','authorFileCount':len(frozen),'authorManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'originalReviewReportSHA256':initial_sha,'originalReviewerEvidenceSHA256':initial['reviewerEvidenceSHA256'],'originalFreshSourcesUnchanged':True}
before=immutable();names=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'];assert {p.name for p in C.iterdir() if p.is_file()}==set(names)
candidateHashes={n:sha(C/n) for n in names};equality={n:(C/n).read_bytes()==(P/n).read_bytes() for n in names[:4]};assert all(equality.values())
accepted=read(C/'accepted-corrections.json');assert accepted=={'result':'Candidate copied or guarded corrections applied; review disposition recorded separately','changes':[],'originalAuthorImmutable':True}
approved=read(W/'approved-corrections.json');assert approved['acceptedFields']['magister_routes']==[]
assert not [h for h in approved.get('additionalHolds',[]) if h['partition']=='magister_routes']
source=W/'verify_workers.py';code=source.read_text(encoding='utf8');assert sha(source)==oldchecks['actualValidatorSourceSHA256'];old="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text(";new="(W/'independent-review/magister_routes-review-final-raw.json').write_text(";assert code.count(old)==1
sys.argv=[str(source),'magister_routes'];exec(compile(code.replace(old,new),str(source),'exec'),{'__name__':'__main__','__file__':str(source)})
contract=P/'verify_contracts.py';code=contract.read_text(encoding='utf8');assert sha(contract)==oldchecks['actualContractsSourceSHA256'];old="(D/'contract-negative-cases.json').write_text(";new="(D.parent/'independent-review/magister_routes-review-final-contracts.json').write_text(";assert code.count(old)==1
exec(compile(code.replace(old,new),str(contract),'exec'),{'__name__':'__main__','__file__':str(contract)})
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
my=read(C/'edited.json');en=read(P/'english-sources.json');audit={str(x['id']):x for x in read(C/'review-audit.json')};holds=read(P/'held-fields.json');holdkeys={(str(x['id']),x['field']) for x in holds};prov=read(P/'comparison-provenance.json');sem=read(P/'semantic-notes.json');fields=['title','detail','objective','progress','complete'];assert lint(my,read(C/'pronunciations.json'),read(C/'annotation-exceptions.json'))==[]
proof=[];enabled=0;sourced=0;unavailable=0;held=0
for q,row in my.items():
    parsed=parse_wowhead((P/(q+'-wowhead.html')).read_text(encoding='utf8'));assert parsed==en[q]['english'];assert b.sha(P/(q+'-wowhead.html'))==en[q]['sourceSHA256']
    b.validate_fields(q,row,en[q],audit[q],holdkeys)
    for f in fields:
        src=parsed[f];t=row[f];ev=audit[q]['fields'][f];assert ev['englishSHA256']==tsha(src)
        for k,v in ev.items():
            if k.casefold() in {'editedsha256','finaleditedsha256','myanmarsha256','readfinaleditedsha256','readmyanmarsha256'}:assert v==tsha(t),(q,f,k,'Current hash alias stale')
        assert prov['fields'][q][f]['englishSHA256']==tsha(src) and prov['fields'][q][f]['editedSHA256']==tsha(t)
        assert sem[q]['englishSHA256'][f]==tsha(src) and sem[q]['finalEditedSHA256'][f]==tsha(t)
        if src is None:assert t is None;unavailable+=1;state='source unavailable'
        else:
            sourced+=1
            if (q,f) in holdkeys:assert t is None;held+=1;state='held'
            else:
                assert t is not None;enabled+=1;state='enabled'
                assert re.findall(r'<(?:name|race|class|priest/priestess)>',src)==re.findall(r'<(?:name|race|class|priest/priestess)>',t)
                assert src.count('\n\n')==t.count('\n\n') and re.findall(r'\d+',src)==re.findall(r'\d+',t)
        proof.append({'id':int(q),'field':f,'englishSHA256':tsha(src),'candidateMyanmarSHA256':tsha(t),'state':state})
assert (len(my),len(proof),sourced,enabled,held,unavailable)==(20,100,94,93,1,6)
assert holdkeys=={('96018','objective')}
assert sha(P/'frozen-artifact-hashes.json')==registered['manifestSHA256'];after=immutable();assert candidateHashes=={n:sha(C/n) for n in names}
for helper in O.glob('magister_routes-review-*.py'):assert not any(line.rstrip()!=line for line in helper.read_text(encoding='utf8').splitlines()),helper.name
report={'result':'PASS','partition':'magister_routes','targetVersion':'1.2.34','reviewer':'Same different independent assisted reviewer, final candidate followup','reviewedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'questIDs':20,'fieldSlots':100,'sourcedFields':94,'enabledFields':93,'heldFields':1,'unavailableFields':6,'quests':[{'id':int(q),'fieldsReviewed':fields,'issues':[]} for q in my],'issues':[],'evidenceIssues':[],'candidateHashesAfter':candidateHashes,'candidateFileByteEqualityToFrozenAuthor':equality,'acceptedCorrectionOperations':0,'acceptedCorrectionsTruthful':True,'originalIndependentReviewSHA256':initial_sha,'originalIndependentReviewUnchanged':True,'originalReviewerEvidenceUnchanged':True,'frozenBefore':before,'frozenAfter':after,'all100CanonicalEnglishAndMyanmarHashAliasesCurrent':True,'fieldProof':proof,'reviewMethod':'Root accepted zero text or documentary findings. All four content files are byte-identical to the independently reread frozen originals, so the original complete bilingual review applies without a claimed new reread. Current source hashes, all100 candidate slots, hold/null guards, aliases, actual lint/build validate_fields and source parser checks independently rechecked.','checks':{'exactFiveCandidateFiles':'PASS','actualUnmodifiedScopedRootValidator':'PASS; only terminal write redirected to unique final reviewer receipt','actualUnmodifiedSourceBoundContracts':'PASS; only terminal write redirected;45 negative controls rejected','candidateLinguisticLint':'PASS','candidateBuildValidateFields':'PASS;20 records/all100 slots','currentPrimarySourceReparse':'PASS;20 sources/all100 English slots','candidateSourceHashAndReviewAliases':'PASS','holdsAndUnavailable':'PASS;96018objective full hold and6 absent progress slots unchanged','frozenAuthorAndInitialReviewerEvidence':'PASS;84 author files, root-registered manifest, original report/helpers/receipts/fresh sources unchanged'},'sourceCaveats':initial['sourceCaveats'],'nativeMyanmarProofreading':'pending','newPronunciationNativeReview':'pending','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested','finalEvidenceSHA256':{p.name:sha(p) for p in [O/'magister_routes-review-final-check.py',O/'magister_routes-review-final-raw.json',O/'magister_routes-review-final-contracts.json']}}
path=O/'magister_routes-correction-review.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'result':'PASS','questIDs':20,'fieldSlots':100,'candidateHashesAfter':candidateHashes,'reportSHA256':sha(path)},ensure_ascii=False))
