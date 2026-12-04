import json,sys,hashlib,copy,re,datetime
from pathlib import Path
W=Path("work/morning-2026-12-04").resolve();P=W/"northern_routes";C=W/"root-reviewed/northern_routes";O=W/"independent-review";R=W.parent/"Myanmar-Forever-v1.2.28"
rd=lambda p:json.loads(p.read_text(encoding="utf-8"));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda t:hashlib.sha256(t.encode("utf-8")).hexdigest()if t is not None else None
files=["edited.json","pronunciations.json","review-audit.json","annotation-exceptions.json","accepted-corrections.json"]
candidate_before={n:sha(C/n)for n in files};freeze=rd(P/"frozen-artifact-hashes.json")
def frozen():return {"manifestSHA256":sha(P/"frozen-artifact-hashes.json"),"files":len(freeze["sha256"]),"mismatches":[n for n,h in freeze["sha256"].items()if sha(P/n)!=h]}
before=frozen();assert not before["mismatches"]and before["manifestSHA256"]=="859c0e4e7ccc2d2cb584273050b62007caf4bae04b5dd1c8ca011c19f7e09e7a"
original=rd(P/"edited.json");m=rd(C/"edited.json");e=rd(P/"english-sources.json");audit={str(a["id"]):a for a in rd(C/"review-audit.json")};prov=rd(P/"comparison-provenance.json");accepted=rd(C/"accepted-corrections.json")
changed=[(q,f)for q in m for f in m[q]if m[q][f]!=original[q][f]]
assert changed==[("675","complete")]
en=e["675"]["english"]["complete"];old=original["675"]["complete"];new=m["675"]["complete"]
assert ts(new)=="0ce8f58b187253d5650184748ee95a49adf2fb71251878795e611a4e79a96bae"
assert new==old.replace("နတ်ဝိညာဉ်ဆက်သွယ်သူတွေရဲ့","shamans (ရှာမန်ဇ်) တွေရဲ့")
assert accepted["changes"]==[dict(accepted["changes"][0])] and len(accepted["changes"])==1
a=accepted["changes"][0];assert a["id"]==675 and a["field"]=="complete"and a["englishSHA256"]==ts(en)and a["priorMyanmarSHA256"]==ts(old)and a["correctedMyanmarSHA256"]==ts(new)
pr=rd(C/"pronunciations.json");op=rd(P/"pronunciations.json");assert pr==dict(op,shamans=rd(W/"maintained-pronunciations.json")["shamans"])
assert rd(C/"annotation-exceptions.json")==rd(P/"annotation-exceptions.json")
sys.path.insert(0,str(R/"tools"));import build_release as b
from fetch_quest_sources import parse_wowhead
sys.path.insert(0,str(R/"Myanmar_Forever_NorthshireTest/BuildSource"))
from linguistic_lint import lint
assert not lint(m,pr,rd(C/"annotation-exceptions.json"))
holds=rd(P/"held-fields.json");held={(str(h["id"]),h["field"])for h in holds}
pairs=set();canonical=0
for q in m:
 assert parse_wowhead((P/(q+"-wowhead.html")).read_text(encoding="utf-8"))==e[q]["english"]
 b.validate_fields(q,m[q],e[q],audit[q],held)
 for f,text in m[q].items():
  source=e[q]["english"][f];record=audit[q]["fields"][f];p=prov["fields"][q][f]
  assert record["englishSHA256"]==ts(source)
  for key in ["myanmarSHA256","editedSHA256","finalEditedSHA256"]:assert record[key]==ts(text),(q,f,key)
  if "readEnglishSHA256"in record:assert record["readEnglishSHA256"]==ts(source)
  if "readMyanmarSHA256"in record:assert record["readMyanmarSHA256"]==ts(text),(q,f,"stale readMyanmarSHA256")
  assert p["englishSHA256"]==ts(source)
  # Frozen author editedSHA remains historical; accepted correction is the sole guarded derivation.
  assert p["editedSHA256"]==ts(original[q][f])
  if (q,f)not in changed:assert p["editedSHA256"]==ts(text)
  canonical+=1
  if source is None:
   assert text is None and p["rawDeepLSHA256"]is None;continue
  request=rd(P/p["rawDeepLRequestFile"]);response=rd(P/p["rawDeepLResponseFile"]);index=rd(P/p["rawDeepLIndexFile"]);i=p["requestIndex"]
  assert request["text"][i]==source and request["targetLangs"]==["MY"]
  assert len(request["text"])<=50 and sum(map(len,request["text"]))<5000
  assert str(index[i]["id"])==q and index[i]["field"]==f and index[i]["englishSHA256"]==ts(source)
  out=response["translations"][p["responseTargetIndex"]]["translations"][p["responseIndex"]]["text"]
  assert ts(out)==p["rawDeepLSHA256"]==record["rawDeepLSHA256"]
  pair=(p["rawDeepLRequestFile"],i);assert pair not in pairs;pairs.add(pair)
for alt in prov["alternateHeldFieldProposals"]:
 assert (str(alt["id"]),alt["field"])in held and m[str(alt["id"])][alt["field"]]is None
 assert sha(P/alt["sourceHTMLFile"])==alt["sourceHTMLSHA256"]
 for kind in ["Request","Response","Index"]:assert sha(P/alt["rawDeepL"+kind+"File"])==alt["rawDeepL"+kind+"SHA256"]
 rq=rd(P/alt["rawDeepLRequestFile"]);rs=rd(P/alt["rawDeepLResponseFile"])
 assert rq["text"][alt["requestIndex"]]==alt["sourceEnglish"]
 assert ts(alt["sourceEnglish"])==alt["englishSHA256"]
 raw=rs["translations"][alt["responseTargetIndex"]]["translations"][alt["responseIndex"]]["text"]
 assert raw==alt["rawDeepLProposal"]and ts(raw)==alt["rawDeepLSHA256"]
 pair=(alt["rawDeepLRequestFile"],alt["requestIndex"]);assert pair not in pairs;pairs.add(pair)
assert len(pairs)==94
# Execute original positive and11 meaningful negative controls against actual candidate input.
sp=P/"check_semantics.py";s=sp.read_text(encoding="utf-8")
assert s.count("m=rd('edited.json')")==1
s=s.replace("m=rd('edited.json')","m=json.loads((C/'edited.json').read_text(encoding='utf-8'))")
s=s.replace("(P/'semantic-check-receipt.json').write_text","(O/'northern_routes-review-correction-semantics.json').write_text")
s=s.replace("(P/'edited.json').read_bytes()","(C/'edited.json').read_bytes()")
exec(compile(s,str(sp),"exec"),{"__file__":str(sp),"__name__":"__main__","C":C,"O":O})
# Supplemental source-bound class identity guard, with meaningful English and pronunciation removal controls.
assert "power of the shamans"in en and ts(en)=="1e6f19b63adac0e103c56dc80396fb6d354928fd9c0a4a54a8526797f98a589f"
def identity_guard(text):
 assert "shamans (ရှာမန်ဇ်)"in text
 assert text.count("shamans (ရှာမန်ဇ်)")==1
identity_guard(new);neg=[]
for name,text in [("English class identity removed",new.replace("shamans (ရှာမန်ဇ်)","နတ်ဝိညာဉ်ဆက်သွယ်သူ")),("whole pronunciation wrong",new.replace("shamans (ရှာမန်ဇ်)","shamans (မှား)"))]:
 try:identity_guard(text)
 except AssertionError:neg.append({"name":name,"result":"rejected as expected"})
 else:raise AssertionError(name)
assert m["511"]["progress"]is None and len(holds)==1 and holds[0]["id"]==511
assert e["511"]["english"]["progress"]=="Yes, sir?  Do you have some business with me?"
assert prov["alternateHeldFieldProposals"][0]["sourceEnglish"]=="Yes, <name>? Do you have some business with me?"
after=frozen();candidate_after={n:sha(C/n)for n in files}
assert before==after and not after["mismatches"]and candidate_after==candidate_before
report={"result":"PASS","partition":"northern_routes","checkedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"reviewer":"Same independent reviewer who requested the sole675.complete source-aware correction; not the author or root editor","questIDs":20,"fieldSlots":100,"sourcedFields":93,"enabledFields":92,"unavailableFields":7,"candidateHashesAfter":candidate_after,"candidateFilesExactly":files,"changedFields":[{"id":675,"field":"complete","englishSHA256":ts(en),"priorMyanmarSHA256":ts(old),"changedFieldSHA256":ts(new),"correctedMyanmarSHA256":ts(new),"reviewedEnglish":en,"reviewedMyanmar":new,"sourceAwareReread":"Actually reread corrected full English/Myanmar completion: Tor'gan observes failure, still hopes showing shaman power restores Gor'mul, and says this amulet lacked power. Exact source lowercase shamans and maintained whole pronunciation restored once; same speaker, future expectation, negative failure/sufficiency and Gor'mul identity preserved. All other wording is exact accepted proposal.","issues":[]}],"changedFieldCount":1,"unchangedFieldSlotCount":99,"unchangedEnabledFieldCount":91,"canonical100SlotHashAliases":"PASS: all englishSHA256/myanmarSHA256/editedSHA256/finalEditedSHA256 plus present readEnglishSHA256/readMyanmarSHA256 aliases match actual source/candidate fields.","actualChecks":{"linguistic_lint":"PASS against actual candidate text, pronunciations and annotation exceptions","validate_fields":"PASS actual build_release.validate_fields on all20 candidate records/100slots","provenance":"All93 actual primary request/response/index/source/raw-hash chains verified; sole candidate edited hash derived under accepted exact English/priorMy/newMy guard; all94 successful texts including secondary511 proposal accounted once; frozen author provenance remains historical.","primarySourceReparse":"PASS all20 actual current primary files equal pinned English source fields","semanticContracts":"PASS original candidate positive contracts and11 meaningful negative controls; only input/receipt paths redirected","semanticReceipt":"northern_routes-review-correction-semantics.json","semanticReceiptSHA256":sha(O/"northern_routes-review-correction-semantics.json"),"supplementalShamansIdentityGuard":"PASS source/candidate hash-bound guard","supplementalIdentityNegativeControls":neg},"formalHolds":[[511,"progress"]],"sourceHold511":{"stillNull":True,"primaryPlainSir":True,"secondaryNameVariantRetained":True,"actualAlternativeProposalRetained":True,"sourceEvidenceConflictUnchanged":True,"existing1274RuntimeCapabilityNotExtended":True},"frozenBefore":before,"frozenAfter":after,"all91FrozenOriginalsUnchanged":True,"noAuthorCandidateRepoStateGitMutations":True,"pending":{"nativeMyanmarProofreading":"pending","newPhoneticApproval":"pending; existing maintained spelling reuse is not native certification","currentLiveForeverVerification":"not tested","controllerHardwareVerification":"not tested"},"resolvedIssues":["675.complete missing recognizable shamans class/lore identity"],"unresolvedEnabledFieldIssues":[]}
out=O/"northern_routes-correction-review.json";out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
assert candidate_after=={n:sha(C/n)for n in files}and after==frozen()
print(json.dumps({"result":"PASS","reportSHA256":sha(out),"candidateHashesAfter":candidate_after,"changedFields":1,"unchangedFieldSlots":99,"frozenFiles":91,"frozenMismatches":0},ensure_ascii=False))
