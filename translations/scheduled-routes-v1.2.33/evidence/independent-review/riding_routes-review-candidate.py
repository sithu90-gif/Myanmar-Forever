from pathlib import Path
from unittest.mock import patch
import json,hashlib,sys,runpy,datetime
ROOT=Path.cwd();W=ROOT/'work/afternoon-2026-12-06';P=W/'riding_routes';C=W/'root-reviewed/riding_routes';O=W/'independent-review';R=ROOT/'work/Myanmar-Forever-v1.2.33'
sys.path.insert(0,str(R/'tools'));import build_release as b
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
from fetch_quest_sources import parse_wowhead
rd=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
FIELDS=['title','detail','objective','progress','complete'];NAMES=['edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json']
assert set(p.name for p in C.iterdir())==set(NAMES)
candidateBefore={n:sha(C/n) for n in NAMES};frozenManifest=rd(P/'frozen-artifact-hashes.json');registered=rd(W/'frozen-author-manifests.json')['partitions']['riding_routes'];review=rd(O/'riding_routes.json');originalReviewSHA=sha(O/'riding_routes.json')
assert originalReviewSHA=='bedf6f6be3df1cbff9809b91a239ff29b522eb08cac64f48756753ca72c0fbb6' and review['result']=='PASS' and review['unresolvedRequiredFindings']==[]
originalReviewManifest=rd(O/'riding_routes-review-manifest.json');assert len(originalReviewManifest['sha256'])==6 and all(sha(O/n)==h for n,h in originalReviewManifest['sha256'].items())
def frozencheck():
 actual={n:sha(P/n) for n in frozenManifest['sha256']};assert len(actual)==66 and actual==frozenManifest['sha256']==registered['sha256'] and sha(P/'frozen-artifact-hashes.json')==registered['manifestSHA256'];return {'result':'PASS','count':66,'manifestSHA256':sha(P/'frozen-artifact-hashes.json'),'fileSHA256':actual}
frozenBefore=frozencheck();unchanged={n:sha(C/n)==sha(P/n) for n in NAMES if n!='accepted-corrections.json'};assert all(unchanged.values())
approved=rd(W/'approved-corrections.json');assert approved['acceptedFields']['riding_routes']==[] and approved['independentReportSHA256']['riding_routes']==originalReviewSHA
assert not [x for x in approved.get('acceptedEvidenceCorrections',[]) if x['partition']=='riding_routes'] and not [x for x in approved.get('additionalHolds',[]) if x['partition']=='riding_routes']
accepted=rd(C/'accepted-corrections.json');assert accepted=={'result':'Candidate copied or guarded corrections applied; review disposition recorded separately','changes':[],'originalAuthorImmutable':True}
my=rd(C/'edited.json');en=rd(P/'english-sources.json');audits={str(x['id']):x for x in rd(C/'review-audit.json')};pron=rd(C/'pronunciations.json');exceptions=rd(C/'annotation-exceptions.json');holds=rd(P/'held-fields.json');assert holds==[] and exceptions=={} and len(my)==18
assert not lint(my,pron,exceptions)
fieldchecks=[]
for q,fs in my.items():
 source=P/(q+'-wowhead.html');assert parse_wowhead(source.read_text(encoding='utf8'))==en[q]['english'] and sha(source)==en[q]['sourceHTMLSHA256'];b.validate_fields(q,fs,en[q],audits[q],set())
 for field in FIELDS:
  et=en[q]['english'][field];mt=fs[field];eh=ts(et);mh=ts(mt);a=audits[q]['fields'][field];assert a['englishSHA256']==eh
  for alias in ['myanmarSHA256','editedSHA256','finalEditedSHA256']:assert a[alias]==mh
  original=next(x for x in review['quests'] if str(x['id'])==q);assert original['issues']==[] and original['fieldHashes'][field]=={'englishSHA256':eh,'reviewedMyanmarSHA256':mh}
  assert len(et.split('\n\n'))==len(mt.split('\n\n'));fieldchecks.append({'id':int(q),'field':field,'englishSHA256':eh,'candidateMyanmarSHA256':mh,'unchangedFromActuallyReviewedField':True,'allCanonicalHashAliases':'PASS'})
assert len(fieldchecks)==90
# Execute the actual scoped root validator and redirect only its sole terminal receipt.
root=W/'verify_workers.py';expected=P/'raw-source-proof-audit-riding_routes.json';receipt=O/'riding_routes-review-candidate-raw.json';orig=Path.write_text;writes=[]
def redirect(self,data,*args,**kwargs):
 assert self.resolve()==expected.resolve(),('Unexpected root validator write',str(self));writes.append(str(self));return orig(receipt,data,*args,**kwargs)
sys.argv=[str(root),'riding_routes']
with patch.object(Path,'write_text',redirect):runpy.run_path(str(root),run_name='__main__')
raw=rd(receipt);assert len(writes)==1 and raw['result']=='PASS' and raw['sourcedFields']==raw['enabledFields']==90
candidateAfter={n:sha(C/n) for n in NAMES};assert candidateAfter==candidateBefore
frozenAfter=frozencheck();assert frozenBefore==frozenAfter and sha(O/'riding_routes.json')==originalReviewSHA and all(sha(O/n)==h for n,h in originalReviewManifest['sha256'].items())
helper=Path(__file__).resolve();assert not any(line!=line.rstrip() for line in helper.read_text(encoding='utf8').splitlines()) and b'\r' not in helper.read_bytes()
report={'result':'PASS','partition':'riding_routes','questIDs':18,'fieldSlots':90,'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'candidateHashesBefore':candidateBefore,'candidateHashesAfter':candidateAfter,'candidateFiles':NAMES,'candidateVsFrozenAuthorByteIdentity':unchanged,'acceptedCorrections':{'operations':0,'changes':[],'originalAuthorImmutable':True,'truthfulness':'PASS: all four copied field/dictionary/audit/exception files byte-identical to reviewed frozen author files, original author all66 hashes unchanged'},'originalIndependentReportSHA256':originalReviewSHA,'originalIndependentReportUnchanged':True,'allSixOriginalReviewerArtifactsUnchanged':True,'candidateFieldChecks':fieldchecks,'checks':{'actualCandidateLinguisticLint':'PASS; zero issues','actualCandidateValidateFields':'PASS; all90 fields','actualCurrentPrimaryReparse':'PASS; all18 exact own-ID primary files and 90 canonical fields','allCanonicalEnglishMyanmarEditedFinalEditedAliases':'PASS; all90 fields','candidateDictionary':'Byte-identical reviewed pronunciation dictionary, no spelling override','candidateAnnotationExceptions':'Byte-identical empty exception dictionary','candidateAudit':'Byte-identical reviewed audit; all four canonical field hash aliases current','actualScopedRootValidator':{'script':str(root),'scriptSHA256':sha(root),'arguments':['riding_routes'],'onlyTerminalReceiptWriteRedirected':True,'receipt':receipt.name,'receiptSHA256':sha(receipt),'result':'PASS','sourcedFields':90,'enabledFields':90},'unchangedTextReview':'No new text or dictionary differences. Prior actual full bilingual reread of all90 fields in8+10 groups remains applicable; no fresh reread claimed.','sourceBoundContracts':'Prior actual 18identity/9written/35action/19ordered/2relative-direction contracts and93 meaningful rejected controls remain applicable to byte-identical fields; no simulation is live proof.'},'upstream':review['upstream'],'installed':review['installed'],'sourceCaveats':review['sourceReview'],'frozenBefore':frozenBefore,'frozenAfter':frozenAfter,'unresolvedRequiredFindings':[],'pending':review['pending'],'helper':{'file':helper.name,'SHA256':sha(helper),'whitespaceClean':True,'UTF8LF':True},'claim':'Final guarded candidate matches the independently reviewed frozen originals. Source and assisted semantic/machine review PASS; native proofreading, new pronunciation approval, current live client and controller verification remain pending.'}
out=O/'riding_routes-correction-review.json';orig(out,json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps({'result':'PASS','report':str(out),'reportSHA256':sha(out),'candidateHashesAfter':candidateAfter,'allFrozenAuthorFilesUnchanged':66,'allOriginalReviewerFilesUnchanged':6,'fields':90,'changes':0},ensure_ascii=False))
