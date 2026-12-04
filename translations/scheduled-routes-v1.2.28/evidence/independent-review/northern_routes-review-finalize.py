import json,re,hashlib,datetime,sys,copy
from pathlib import Path
W=Path("work/morning-2026-12-04").resolve();P=W/"northern_routes";O=W/"independent-review";R=W.parent/"Myanmar-Forever-v1.2.28"
rd=lambda p:json.loads(p.read_text(encoding="utf-8"));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda t:hashlib.sha256(t.encode("utf-8")).hexdigest()if t is not None else None
e=rd(P/"english-sources.json");m=rd(P/"edited.json");sel=rd(W/"selection.json");checks=rd(O/"northern_routes-review-checks.json");freeze=rd(P/"frozen-artifact-hashes.json");maintained=rd(W/"maintained-pronunciations.json")
assert maintained["shamans"]=="ရှာမန်ဇ်"
old=m["675"]["complete"]
new=old.replace("နတ်ဝိညာဉ်ဆက်သွယ်သူတွေရဲ့","shamans (ရှာမန်ဇ်) တွေရဲ့")
assert old!=new and old.count("နတ်ဝိညာဉ်ဆက်သွယ်သူတွေရဲ့")==1
issue={"field":"complete","englishSHA256":ts(e["675"]["english"]["complete"]),"reviewedMyanmarSHA256":ts(old),"old":old,"new":new,"proposedFullField":new,"proposedMyanmarSHA256":ts(new),"candidateMyanmarSHA256":ts(new),"severity":"required identity correction","reason":"The source explicitly says 'power of the shamans' in Tor'gan's explanation of renewed Orc shaman powers, introduced in 672.detail. This is the Shaman class/lore tradition, not a generic description of unrelated practitioners. The role-only Myanmar phrase omits the recognizable English class identity required by the style guide. Retain exact lowercase source plural shamans plus the existing maintained whole pronunciation ရှာမန်ဇ် once in this displayed completion. Preserve the unsuccessful amulet, future hope and all other sound wording.","sourceHTMLFile":"675-wowhead.html","sourceHTMLSHA256":sha(P/"675-wowhead.html"),"sourcePhrase":"showing him the power of the shamans","pronunciationOverrides":{"shamans":"ရှာမန်ဇ်"},"pronunciationReason":"Reuses existing released-maintained plural spelling; no new pronunciation invented."}
notes={
538:"Conditional long journey, again, cultural-loss lament, book-recovery route and three completion paragraphs retained. Saved538.detail source-match receipt read; no new live test.",
681:"Stalemate, dwindling army, uncertain supply relief and hope preserved; exact 10 Highwaymen/6 Mercenaries and Refuge Pointe recipient, no count-target swap.",
676:"Contemptuous assessor then skeptical soldier voices preserved; unless-help condition, test-before-report, northeast Stromgarde and 8 Ogres/10 Enforcers, axe and no-shortage meaning read.",
677:"Refusal to die, conditional food/bedding threat, south attack and only-return-after-blood condition preserved; 10/10/8 targets bound to objective-table names.",
671:"West Northfold Manor, blood-triggered rage, depleted earlier amulet, fear of returning, someone/something uncertainty and 10 Bloodstone Amulets retained. Descriptive unlinked amulet phrase is not expanded to an invented name.",
635:"Four offer paragraphs, pleading/as-if communication, northern Arathi mountains and drawn-place sensation retained. Crystal is descriptive; objective-table Pendant of Myzrael is not inserted into prose.",
655:"Gor'mul's despair and Doomhammer's death from behind preserved; Thrall/Orgrim free the camp but Gor'mul was left behind, not falsely included in escape.",
672:"Separate eye-gathering Raising Spirits ID: 10 Highland Raptor Eyes from both named creatures, Orgrimmar/Kalimdor, Warchief/Thrall/Orgrim, uncertain shamanistic demonstration and sympathetic voice preserved.",
674:"Separate Raising Spirits delivery ID: Raptor Talon Amulet to Gor'mul; hope question, spirit awakening conjecture and polished-bone/trinket sarcasm retained.",
675:"Separate Raising Spirits return ID: stage brackets, thrown amulet, denied mercy, fallen Warchief and ineffective amulet/future hope preserved. Required correction: retain shamans class/lore identity in completion.",
659:"Initial New Plague investigation ID: undead suspicion, Stanley's growth and attack, cousin killing him, two missing companions and near-Go'Shek route retained.",
658:"Courier New Plague ID: Kin nickname, south house, claimed sighting, trusted senses despite talkativeness, possible notes, proof before rash action and Forsaken Courier/Sealed Folder retained.",
657:"Folder New Plague ID: stage, Apothecary Jorell then narrow surname reference, uncertain Hillsbrad relation, not-yet-sent research, injured Quae and protection contingency retained; objective only says speak to Kinelory.",
533:"Narrowing ongoing search and just-north camp retained; current primary final Go-there/name paragraph included although UA omits it; Syndicate Missive table item is not invented in prose.",
503:"Most-likely Alterac and northern base retained; free then returnKrusk objective preserved separately from Gol'dir progress/completion and metadata endpoint. Current source/state-route caveat explicit.",
506:"Self-styled lord, father plus mentor Blackmoore, slavery, mistress Elysa rather than neutral companion, pendant, own later departure and permanent refusal to submit retained.",
510:"Foreboding Plans title is item identity; urgency, mundane/exotic examples, Southshore mission, Maleb stage and warranted assumption retained. Current own-ID Alliance differs from UA Both, not broadened.",
511:"Encrypted Letter identity, inscrutability and incomplete encryption knowledge retained. Progress remains null under plain-sir/name/gender-branch source hold; both genuine proposals read and verified.",
514:"Independent letter step: Library within Hall of Explorers/Ironforge; speak, identify sender, show letter; north-of-Blackrock-Spire conditional praise and Dibbs nickname retained.",
525:"Own-source eligible514 followup replacing deferred636; cryptic decrypted letter, uncertain threat, closest Southshore, neither thief nor noble and fearful uncertain other power retained."
}
screen=rd(W/"maintained-identity-screen.json")["partitions"]["northern_routes"]
def disposition(row):
 q=row["id"];f=row["field"]
 if (q,f)==(675,"complete"):
  return "Required correction proposed: source shamans denotes the class/lore group whose renewed powers Tor'gan demonstrates; generic role wording loses that identity. Reuse maintained shamans (ရှာမန်ဇ်)."
 if (q,f)==(538,"detail"):
  return "Source has lower-case great war as historical narrative, not an explicit named Great War identity. Existing semantic translation preserves the meaning; do not infer a formal lore title."
 if (q,f)==(655,"detail"):
  return "Ran matches ordinary past-tense verb ran in his lance ran him through, not a character named Ran. Existing Myanmar preserves impalement."
 if q==672:
  return "raptor/raptors are generic animal descriptions and eyes/spirits references in this prose, not shortened exact named Highland Striders/Thrashers targets. Those full target/item identities are retained in the objective. Hammer is an ordinary weapon here; Orgrim is retained. No extra dictionary-forced annotation."
 if (q,f)==(674,"detail"):
  return "warrior is the metaphorical former fighting spirit of Gor'mul, not an explicit player-class identity. raptors is a generic animal-strength reference; item Raptor Talon Amulet remains exact in the objective."
 if q==676 and f=="title":
  return "Hammer is ordinary meaningful title wording/pun in The Hammer May Fall; semantic title retained, no isolated item-name inference."
 if q==676 and f in ["detail","complete"]:
  return "Current source lower-case ogre mound is a descriptive creature-inhabited mound, not a named Ogre Mound place. Generic ogre(s) prose is descriptive; exact Boulderfist tribe/objective targets and named route identities remain retained."
 if (q,f)==(676,"progress"):
  return "grunt is generic low-level infantry experience contrasted with a full-fledged <class>, not a named Grunt NPC or title/rank attached to a named person; semantic infantry wording is apt."
 if (q,f)==(506,"detail"):
  return "lord is Aliden's generic self-styled territorial claim, not the literal English name Lord Aliden or a separately named identity; semantic lord wording preserves the claim."
 if q in [657,658,659] and f=="title":
  return "Hints of a New Plague? is an uncertain meaningful question title, not the exact name of a quest item/target/spell. Semantic question retained separately for all three IDs; no title-only invented formal New Plague identity."
 if (q,f)==(674,"progress"):return "Hand is ordinary hand of a coward in a rhetorical sentence, not a named item or entity."
 if (q,f)==(677,"detail"):return "Hand is ordinary agent/body-part idiom at their or anyone else's hand, not a named item/entity."
 if (q,f)==(677,"progress"):return "Well is the ordinary connective as well as, not a named Well place/object."
 if (q,f)==(506,"complete"):return "Mission is the ordinary new task in addition to recovering the trinket, not a named quest/item."
 if (q,f)==(510,"detail"):return "Well occurs in as well as; Mission is ordinary quoted important mission against Southshore. Southshore is retained; neither generic word names a separate entity."
 if (q,f)==(533,"detail"):return "Hands is the get-your-hands-on idiom, not a named item or entity."
 if (q,f)==(533,"complete"):return "Well is the adverb in well prepared, not a named place/object."
 if (q,f)==(658,"detail"):return "Hands and Light are get our hands on and shed some light idioms, not named items/spells; exact Tarren Mill/Hillsbrad and Kin identities are retained."
 if (q,f)==(659,"detail"):return "Well is the greeting well met, not a named place/object."
 if (q,f)==(659,"complete"):return "Well is the adverb in don't take too well, not a named place/object."
 raise AssertionError(row)
screen_out=[dict(row,englishSHA256=ts(e[str(row["id"])]["english"][row["field"]]),reviewedMyanmarSHA256=ts(m[str(row["id"])][row["field"]]),disposition=disposition(row))for row in screen]
assert len(screen_out)==25
# Recheck exact upstream package/catalog independently of derived selection.
sys.path.insert(0,str(R/"tools"))
from audit_coverage import load_ua,compare_upstream
upath=W.parent/"upstream/1.1.4/UA_Forever/entries/forever/cliend_db/quests.lua";package=W.parent/"upstream/UA_Forever-1.1.4.zip"
ua,_=load_ua(upath);prev,_=load_ua(W.parent/"upstream/1.1.2/UA_Forever/entries/forever/cliend_db/quests.lua");up=rd(W/"upstream-reference.json")
assert sha(upath)==up["catalogSHA256"]and sha(package)==up["assetSHA256"]
assert all(row["uaVariants"]==ua[row["id"]]for row in sel["groups"]["northern_routes"])
changes=compare_upstream(prev,ua);assert not any(changes.values())
# Proposals only in memory: source-backed text correction passes existing semantics and lint.
proposed=copy.deepcopy(m);proposed["675"]["complete"]=new
sp=P/"check_semantics.py";s=sp.read_text(encoding="utf-8");ns={"__file__":str(sp),"__name__":"independent_definition_only"}
exec(compile(s[:s.index("\ncheck(m)")],str(sp),"exec"),ns)
ns["check"](proposed)
sys.path.insert(0,str(R/"Myanmar_Forever_NorthshireTest/BuildSource"))
from linguistic_lint import lint
pr=rd(P/"pronunciations.json");pr["shamans"]=maintained["shamans"]
assert not lint(proposed,pr,rd(P/"annotation-exceptions.json"))
def identity_guard(text):assert "shamans (ရှာမန်ဇ်)"in text
identity_guard(new)
for bad in [old,new.replace("shamans (ရှာမန်ဇ်)","နတ်ဝိညာဉ်ဆက်သွယ်သူ"),new.replace("shamans (ရှာမန်ဇ်)","shamans (မှား)")]:
 try:identity_guard(bad)
 except AssertionError:pass
 else:raise AssertionError("Identity negative control incorrectly passed")
def frozen():
 return {"manifestSHA256":sha(P/"frozen-artifact-hashes.json"),"files":len(freeze["sha256"]),"mismatches":[n for n,h in freeze["sha256"].items()if sha(P/n)!=h]}
after=frozen();assert not after["mismatches"]
report={
"result":"CHANGES_REQUIRED","partition":"northern_routes","questIDs":20,"fieldSlots":100,"sourcedFields":93,"enabledFields":92,"unavailableFields":7,"formalHolds":[[511,"progress"]],"reviewer":"Fresh independent source-aware assisted reviewer; did not author this partition","checkedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),
"quests":[{"id":q,"fieldsReviewed":["title","detail","objective","progress","complete"],"issues":[issue]if q==675 else[],"reviewNotes":notes[q],"reviewedFields":[{"field":f,"englishSHA256":ts(e[str(q)]["english"][f]),"reviewedMyanmarSHA256":ts(m[str(q)][f]),"status":"unavailable"if e[str(q)]["english"][f]is None else("formal hold"if m[str(q)][f]is None else("required correction proposed"if(q,f)==(675,"complete")else"reviewed"))}for f in ["title","detail","objective","progress","complete"]]}for group in sel["reviewGroups"]["northern_routes"]for q in group],
"issueCount":1,"evidenceIssues":[],"pronunciationOverrides":{"shamans":"ရှာမန်ဇ်"},"pronunciationOverrideReason":"Existing maintained spelling of the exact source plural; addition to the derived candidate pronunciation map required to support the reviewed correction. Native approval is still pending.",
"reviewGroups":[{"group":i,"questIDs":qs,"fieldSlots":len(qs)*5,"fieldsActuallyRead":["title","detail","objective","progress","complete"],"englishMyanmarReread":"All five slots for every ID actually read, in four readable five-quest sets. Every available paragraph was compared for voice, identity, negation, condition, uncertainty, quantities, direction, order and markers; unavailable/held slots explicitly reviewed.","result":"CHANGES_REQUIRED"if i==1 else"PASS","sourceReview":"Exact own-ID primary metadata, type5 Gatherer and installed chain schema separately checked; every primary/secondary field reparsed, objective-table targets checked, UA variants/English aliases checked against exact pinned catalog."}for i,qs in enumerate(sel["reviewGroups"]["northern_routes"],1)],
"sourceReview":{"upstreamReference":up,"actualPackageSHA256":sha(package),"actualCatalogSHA256":sha(upath),"exactSelectedUAVariantsMatchPinnedCatalog":True,"parsedChangesSinceUA112":changes,"currentPrimaryOwnIDMetadata":"20/20 exact own g_quests records and all own type5 Gatherer entries match the root/source-boundaries records; title/required level/quest level match installed metadata. All current primary reqclass/reqrace are zero; faction sides remain recorded separately from installed race masks.","installedMetadataReference":rd(W/"metadata-reference.json"),"rawSourceReceipt":"northern_routes-review-checks.json","rawSourceReceiptSHA256":sha(O/"northern_routes-review-checks.json"),"linkedIdentities":"All actual linked NPC/item/object/spell/faction labels in extracted prose retained; no missing linked identity.","sameTitleIDsNotCollapsed":{"Raising Spirits":[672,674,675],"Hints of a New Plague?":[659,658,657]},"knownSourceDispositions":["511.progress primary plain sir differs from secondary <name> and UA gender branch; whole field remains held, no literal primary marker invented and no generalization of1274.detail runtime capability.","676.progress current primary <class> versus secondary fixed warrior: current primary controls supported dynamic marker.","510 and511 UA Both differs from current own-ID Alliance and installed Alliance masks; preserve current restriction evidence without runtime eligibility claims.","503 objective returnKrusk versus current endNPC Gol'dir and captive speaker: preserve exact prose/states and document endpoint distinction; no invented chain.","635 current source envChange only rewards; no dialogue/eligibility rewrite.","636 primary inaccessible/UA NYI was not drafted; connected525 has independently verified own-source metadata.","538.detail root hash-only saved-capture receipt confirms exact English/title after supported normalization; no new live playtest claimed."]},
"maintainedIdentityScreenDispositions":screen_out,
"semanticContractChanges":[],"semanticContractChangeDisposition":"None required:675.complete existing needles for did not work and insufficient amulet power remain verbatim in the proposed correction.",
"authorHistoricalNoteDisposition":"675 semantic-notes/source-sanity note that the author rendered shamans by role remains historical evidence; this independent review supersedes its class-identity disposition. Frozen author history is not rewritten.",
"genuineDeepLReview":{"successfulPrimaryTexts":93,"successfulAdditionalHeldVariants":1,"successfulTotal":94,"failedContextRequestCount":1,"failedRequestExcludedFromSuccessfulCount":True,"allActualTextsAccountedOnce":True,"originalStructuredResponsesEqualStoredResponses":True,"requestsSourceUnset":True,"allSuccessfulCallsTargetMY":True,"literalSourceContextSupplied":True,"contextAppliedByDeepL":False,"serviceLimitation":"Original tool responses explicitly report ignoredParameters=context on DeepL Free; no claim that context affected drafts. Local glossary editorially applied; no cloud glossary support claimed.","receipt":"northern_routes-review-raw.json","receiptSHA256":sha(O/"northern_routes-review-raw.json"),"canonicalFieldHashAliases":"All current English/myanmar/edited/finalEdited aliases independently match100 reviewed slots, including held null."},
"checks":{"actualScopedVerifier":"Executed original W/verify_workers.py northern_routes validation logic unchanged, redirecting only its final report destination to independent-review/northern_routes-review-raw.json.","actualSemanticChecks":"Executed original check_semantics.py positive and11 negative controls unchanged, redirecting only its final report destination to independent-review/northern_routes-review-semantics.json.","semanticReceiptSHA256":sha(O/"northern_routes-review-semantics.json"),"proposedCorrectionCheckedInMemoryOnly":"Full proposed675.complete passes original semantic contracts and actual linguistic_lint with maintained shamans pronunciation; no candidate mutation.","supplementalIdentityBadControls":"Original role-only field, removed English identity and wrong pronunciation each rejected by the source-bound shamans identity guard.","nativeProofreadingClaim":False,"currentLiveTestClaim":False},
"supplementalSourceBoundIdentityProposals":[{"id":675,"field":"complete","englishTerms":["shamans"],"terms":["shamans"],"englishSHA256":ts(e["675"]["english"]["complete"]),"reviewedMyanmarSHA256":ts(old),"proposedMyanmarSHA256":ts(new),"candidateMyanmarSHA256":ts(new),"sourceHTMLSHA256":sha(P/"675-wowhead.html"),"wholeAnnotation":"shamans (ရှာမန်ဇ်)","meaningfulBadControl":"Remove the English class/lore identity while retaining its Myanmar role description: must fail; wrong pronunciation must also fail."}],
"frozenIntegrityBefore":checks["frozenBefore"],"frozenIntegrityAfter":after,"authorSourceHashes":checks["sourceFileHashes"],"noAuthorCandidateProductStateGitMutations":True,
"pending":{"nativeMyanmarProofreading":"pending","newPronunciationApproval":"pending native review; reused maintained spelling is not native certification","currentLiveForeverVerification":"not tested","controllerHardwareVerification":"not tested","rootCorrectionApplicationAndRereview":"Required before enabled fields can be considered free of unresolved known errors"}}
out=O/"northern_routes.json";out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
assert frozen()==after
print(json.dumps({"result":report["result"],"quests":20,"slots":100,"issues":1,"reviewFile":str(out),"reviewSHA256":sha(out),"frozenFiles":91,"frozenMismatches":0,"proposalEnglishSHA256":issue["englishSHA256"],"reviewedMyanmarSHA256":issue["reviewedMyanmarSHA256"],"proposedMyanmarSHA256":issue["proposedMyanmarSHA256"]},ensure_ascii=False))
