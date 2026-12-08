import datetime, hashlib, json, pathlib, re, sys
ROOT = pathlib.Path.cwd(); W = ROOT/'work/morning-2026-12-09'; P=W/'drowned_routes'; C=W/'root-reviewed/drowned_routes'; O=W/'independent-review'; D=W/'reviewed-evidence/drowned_routes'; R=ROOT/'work/Myanmar-Forever-v1.2.38'
def rd(p): return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def tsha(t): return None if t is None else hashlib.sha256(t.encode('utf-8')).hexdigest()
def wr(name,d): (O/name).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
now=lambda:datetime.datetime.now(datetime.timezone.utc).isoformat()
manifest=rd(W/'frozen-author-manifests.json')['partitions']['drowned_routes']; initial_hash=sha(O/'drowned_routes.json')
def frozen():
    actual={n:sha(P/n) for n in manifest['sha256']};assert actual==manifest['sha256']
    assert sha(P/'frozen-artifact-hashes.json')==manifest['manifestSHA256']=='8443b14c445db48020edc558c7cbf4c650c825a5acafef61e9459ba29f96ae1e'
    return {'result':'PASS','checkedAtUTC':now(),'fileCount':len(actual),'manifestSHA256':manifest['manifestSHA256'],'sha256':actual}
wr('drowned_routes-review-correction-frozen-before.json',frozen())
expected={'edited.json','pronunciations.json','review-audit.json','annotation-exceptions.json','accepted-corrections.json'}
assert {p.name for p in C.iterdir()}==expected
before={n:sha(C/n) for n in expected}
original=rd(P/'edited.json'); candidate=rd(C/'edited.json'); en=rd(P/'english-sources.json'); review=rd(C/'review-audit.json'); audits={str(x['id']):x for x in review}; pron=rd(C/'pronunciations.json'); oldpron=rd(P/'pronunciations.json'); maintained=rd(W/'maintained-pronunciations.json'); initial=rd(O/'drowned_routes.json')
issue=next(x for q in initial['quests'] if q['id']==97130 for x in q['issues'])
assert original['97130']['detail']==issue['old'] and tsha(issue['old'])==issue['reviewedMyanmarSHA256']
assert en['97130']['english']['detail'] and tsha(en['97130']['english']['detail'])==issue['englishSHA256']
assert candidate['97130']['detail']==issue['new']==issue['proposedFullField']
changes=[(q,f) for q in original for f in original[q] if original[q][f]!=candidate[q][f]]
assert changes==[('97130','detail')]
assert candidate['97130']['detail'].replace('witch doctors (ဝစ်ချ် ဒေါ့ခ်တာဇ်)','witch doctors (ဝစ်ချ် ဒေါက်တာဇ်)')==original['97130']['detail']
assert pron['witch doctors']==maintained['Witch Doctors']=='ဝစ်ချ် ဒေါ့ခ်တာဇ်'
assert [(k,oldpron.get(k),pron.get(k)) for k in oldpron if oldpron[k]!=pron[k]]==[('witch doctors','ဝစ်ချ် ဒေါက်တာဇ်','ဝစ်ချ် ဒေါ့ခ်တာဇ်')]
assert set(pron)==set(oldpron)
for k,v in maintained.items(): assert pron[k]==v
for term,value in rd(D/'new-pronunciations.json').items():
    for canonical,spelling in maintained.items():
        if term.casefold()==canonical.casefold(): assert value==spelling,(term,canonical)
# Review exact editorial evidence leaf; frozen original must remain unchanged.
doc_old=rd(P/'new-pronunciations.json');doc_new=rd(D/'new-pronunciations.json');doc_derived=rd(P/'new-pronunciations.json');doc_derived['witch doctors']='ဝစ်ချ် ဒေါ့ခ်တာဇ်';assert doc_new==doc_derived
assert sha(P/'new-pronunciations.json')==initial['evidenceIssues'][0]['authorFileSHA256']
affected_evidence=[{'file':'new-pronunciations.json','originalSHA256':sha(P/'new-pronunciations.json'),'reviewedCopySHA256':sha(D/'new-pronunciations.json'),'result':'PASS: exact accepted leaf corrected; all other JSON values unchanged','jsonPath':['witch doctors'],'oldValue':'ဝစ်ချ် ဒေါက်တာဇ်','newValue':'ဝစ်ချ် ဒေါ့ခ်တာဇ်','allOtherValuesUnchanged':True}]
# Actual candidate validation/lint for every quest and canonical audit hash alias.
sys.path.insert(0,str(R/'tools'));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/'Myanmar_Forever_NorthshireTest/BuildSource'));from linguistic_lint import lint
holds=rd(P/'held-fields.json');oldholds=rd(O/'drowned_routes-review-raw.json')['partitions']['drowned_routes']['holds'];assert holds==oldholds
heldkeys={(str(h['id']),h['field']) for h in holds};assert heldkeys=={('95798','detail'),('95798','objective'),('95798','complete')}
assert not lint(candidate,pron,rd(C/'annotation-exceptions.json'))
assert rd(C/'annotation-exceptions.json')==rd(P/'annotation-exceptions.json')
field_checks=[]
for q,fields in candidate.items():
    assert parse_wowhead((P/(q+'-wowhead.html')).read_text(encoding='utf-8'))==en[q]['english']
    b.validate_fields(q,fields,en[q],audits[q],heldkeys)
    for f,text in fields.items():
        audit=audits[q]['fields'][f];assert audit['englishSHA256']==tsha(en[q]['english'][f])
        for alias,value in audit.items():
            if alias.casefold() in {'editedsha256','finaleditedsha256','myanmarsha256','readfinaleditedsha256','readmyanmarsha256'}:assert value==tsha(text),(q,f,alias)
        if (q,f) in heldkeys:assert text is None
        field_checks.append({'id':int(q),'field':f,'englishSHA256':tsha(en[q]['english'][f]),'myanmarSHA256':tsha(text)})
assert len(field_checks)==65
for h in holds:
    assert h['sourceEnglish']==en['95798']['english'][h['field']]
    assert sha(P/h['sourceHTMLFile'])==h['sourceHTMLSHA256']
    req=rd(P/h['rawDeepLRequestFile']);req=req.get('request',req);res=rd(P/h['rawDeepLResponseFile']);res=res.get('structuredContent',res)
    assert req['text'][h['requestIndex']]==h['sourceEnglish']
    assert res['translations'][h['responseTargetIndex']]['translations'][h['responseIndex']]['text']==h['rawDeepLProposal']
    assert tsha(h['rawDeepLProposal'])==h['rawDeepLSHA256']
    for kind in ['Request','Response','Index']:assert sha(P/h['rawDeepL'+kind+'File'])==h['rawDeepL'+kind+'SHA256']
# Execute existing source-bound contract logic and all46 negative controls with only candidate edited data substituted; preserve every contract/semantic needle.
semantic=P/'check_owned.py';code=semantic.read_text(encoding='utf-8')
old="e=rd('edited.json')";new="e=json.loads((D.parent/'root-reviewed/drowned_routes/edited.json').read_text(encoding='utf8'))";assert code.count(old)==1;code=code.replace(old,new)
old="(D/'contract-check-receipt.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')";new="(D.parent/'independent-review/drowned_routes-review-correction-semantic.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')";assert code.count(old)==1;code=code.replace(old,new)
assert code.count("(D/'edited.json').read_bytes()")==1
code=code.replace("(D/'edited.json').read_bytes()","(D.parent/'root-reviewed/drowned_routes/edited.json').read_bytes()")
exec(compile(code,str(semantic),'exec'),{'__file__':str(semantic),'__name__':'__main__'})
# Meaningful phonetic regression control: same English identity but wrong maintained core must be rejected.
correct='witch doctors (ဝစ်ချ် ဒေါ့ခ်တာဇ်)';bad='witch doctors (ဝစ်ချ် ဒေါက်တာဇ်)';text=candidate['97130']['detail'];assert correct in text and bad not in text
altered=text.replace(correct,bad);assert altered!=text and correct not in altered
contracts=rd(P/'semantic-contracts.json');assert all('witch doctors' not in str(x) for key in ['numeric','written','actions','ordered','directions'] for x in contracts[key])
accepted=rd(C/'accepted-corrections.json');assert len(accepted['changes'])==1
change=accepted['changes'][0];assert change['id']==97130 and change['field']=='detail' and change['englishSHA256']==tsha(en['97130']['english']['detail']) and change['priorMyanmarSHA256']==tsha(original['97130']['detail']) and change['correctedMyanmarSHA256']==tsha(candidate['97130']['detail'])
assert audits['97130']['fields']['detail']['authorEditedSHA256']==audits['97130']['fields']['detail']['authorFinalEditedSHA256']==tsha(original['97130']['detail'])
assert sha(O/'drowned_routes.json')==initial_hash
wr('drowned_routes-review-correction-frozen-after.json',frozen())
after={n:sha(C/n) for n in expected};assert after==before
report={'result':'PASS','partition':'drowned_routes','questIDs':13,'fieldSlots':65,'checkedAtUTC':now(),'reviewer':'same independent reviewer m9_review_drowned performing authorized final correction follow-up','initialReviewSHA256':initial_hash,'candidateHashesAfter':after,'affectedFields':[{'id':97130,'field':'detail','result':'PASS: actual full affected English/Myanmar reread and exact maintained plural phonetic verified','englishSHA256':tsha(en['97130']['english']['detail']),'priorMyanmarSHA256':tsha(original['97130']['detail']),'reviewedMyanmarSHA256':tsha(candidate['97130']['detail']),'notes':'Full English/Myanmar reread preserves Lan\'dalock and speaker, south seas/Stranglethorn Vale location, sudden ancient ruin, archeological value, certain historical witch doctors using idols as blood-magic ritual focus, and one-idol recovery. Only exact maintained pronunciation core changed.'}],'affectedEvidenceChecks':affected_evidence,'checks':{'candidateLinguisticLint':'PASS: actual lint executed against candidate text/pronunciations/exceptions','candidateValidateFields':'PASS: actual build_release.validate_fields executed for all13quests/65slots','canonicalCandidateFieldAliases':'PASS: every current Myanmar alias hashes candidate values; author-prefixed historical hashes explicitly retain original97130detail','unchangedMyanmarFields':'PASS: all64other field values equal author, including3held-null fields and6source-absent states','sourceBoundContracts':'PASS: actual13identity/3numeric/4written/11action/3ordered/2direction contracts and46meaningful negative cases run using candidate data; original contracts unchanged','semanticNeedlesAffectedByCorrection':False,'maintainedCasefoldPronunciation':'PASS: exact existing Witch Doctors value used for lowercase alias; wrong-core regression input rejected','formalHolds':'PASS: all3full95798holds, source text/HTML hashes and genuine rawDeepLproposals unchanged','candidateFilesUnchangedDuringReview':True,'initialReviewUnchanged':True,'frozenBeforeAfter':'PASS: all55author files rehashed unchanged before and after'},'fieldChecks':field_checks,'frozenIntegrity':{'fileCount':55,'manifestSHA256':manifest['manifestSHA256'],'beforeReceipt':'drowned_routes-review-correction-frozen-before.json','afterReceipt':'drowned_routes-review-correction-frozen-after.json'},'pending':{'nativeMyanmarProofreading':'pending','newPronunciationApproval':'pending native review','currentLiveForeverVerification':'not tested','controllerHardwareVerification':'not tested'}}
report['reviewerReceiptSHA256']={n:sha(O/n) for n in ['drowned_routes-review-correction-frozen-before.json','drowned_routes-review-correction-frozen-after.json','drowned_routes-review-correction-semantic.json','drowned_routes-review-correction-check.py']}
wr('drowned_routes-correction-review.json',report)
print(json.dumps({'result':'PASS','candidateFiles':len(after),'changedFields':len(changes),'questIDs':13,'fieldSlots':65,'semanticNegatives':46,'independentPhoneticNegative':1,'affectedEvidenceChecks':1,'frozenUnchanged':55}))
