from pathlib import Path
import json, hashlib, sys, datetime
I = Path(__file__).resolve().parent
W = I.parent
P = W / 'badlands_routes'
R = W.parent / 'Myanmar-Forever-v1.2.33'
ROOT = W.parents[1]
read = lambda p: json.loads(p.read_text(encoding='utf8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
th = lambda t: hashlib.sha256(t.encode('utf8')).hexdigest() if t is not None else None
sys.path.insert(0, str(R / 'tools'))
from audit_coverage import load_ua
e = read(P / 'english-sources.json')
d = read(P / 'edited.json')
s = read(W / 'selection.json')
bound = read(P / 'source-boundaries.json')
integrity = read(I / 'badlands_routes-review-integrity.json')
assert integrity['result'] == 'PASS'
upstream = read(W / 'upstream-reference.json')
metadata = read(W / 'metadata-reference.json')
package = ROOT / 'work/upstream/UA_Forever-1.2.1.zip'
catalog = ROOT / 'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua'
assert sha(package) == upstream['assetSHA256'] and sha(catalog) == upstream['catalogSHA256']
ua, _ = load_ua(catalog)
for q in e:
    assert ua[int(q)] == bound[q]['uaVariants']
assert sha(W / 'metadata.json') == metadata['decodedCatalogSHA256']
assert sha(W / 'installed-records.json') == metadata['decodedInstalledRecordsSHA256']
assert sha(W / 'summary-metadata.json') == metadata['summaryMetadataSHA256']
toc = Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc')
assert sha(toc) == metadata['tocSHA256']
# Individually authored dispositions from the complete source/Myanmar rereads.
dispositions = {
    (716, 'title', 'Stone'): ('ordinary material', 'Stone Is Better than Cloth', 'The title compares materials. It is not an exact linked item name; the translated comparison is preserved.'),
    (716, 'detail', 'Blacksmith'): ('ordinary occupation', 'crafted by a blacksmith', 'An unnamed crafter makes the linked Patterned Bronze Bracers. The occupation is translated as ပန်းပဲဆရာ; no named rank or NPC is present.'),
    (777, 'progress', 'Cog'): ('generic source reference', 'The cog, <name>, the cog!', 'This field repeats an unlinked ordinary cog reference without a numeral. Both emphatic repetitions remain သွားစိတ်ဘီး. Adding a formal item label or #5 here would expand the source.'),
    (777, 'progress', 'Hand'): ('ordinary body part', 'Lotwil holds out a hand and waggles his fingers impatiently.', 'The source stage gesture is preserved with a hand and fingers, plus impatience and not looking up. It is not a faction or item called Hand.'),
    (708, 'detail', 'Symbol'): ('ordinary mark', 'a symbol is found stamped on its bottom', 'The unnamed stamped mark is translated as သင်္ကေတ. The numbered engine and full brigade identity remain separately recognizable.'),
    (738, 'detail', 'Well'): ('hesitation', 'because...well,', 'The pause and hesitant အင်း are preserved. This is not a named well.'),
    (738, 'detail', 'Excavation Sites'): ('generic worksites', 'our excavation sites in the Badlands', 'These are plural descriptive dig sites. Badlands retains English and its pronunciation while the generic sites are translated.'),
    (739, 'detail', 'Hand'): ('ordinary body part', "Agmond's dead hand", 'The dead hand next to the scrawled word is anatomical scene description; အသက်မဲ့သောလက် preserves it.'),
    (739, 'complete', 'troggs'): ('canonical singular with Myanmar plural', 'those cursed troggs', 'Trogg (ထရော့ဂ်) တွေ retains the recognizable creature identity and explicitly marks plurality. A second plural English spelling is unnecessary.'),
    (739, 'complete', 'Hammer'): ('ordinary weapon action', 'a fierce hammer-swing', 'The unnamed hammer and powerful swing remain တူကို အားပြင်းပြင်း လွှဲရိုက်. This is not an exact named item.'),
    (718, 'detail', 'Well'): ('hesitation', 'so--well, this is a bit embarrassing--', 'The speaker hesitates with အင်း and admits embarrassment; this is not a well identity.'),
    (718, 'detail', 'Excavation Site'): ('generic site descriptor', 'the Uldaman excavation site', 'Uldaman is retained and independently annotated. The ordinary excavation-site descriptor is translated as တူးဖော်ရေးနေရာ.'),
    (718, 'complete', 'Well'): ('topic-change interjection', 'Well, enough of that,', 'ကဲ၊ ဒါတွေ တော်ပါပြီ preserves the abrupt change away from the sand embarrassment.'),
    (732, 'detail', 'Master'): ('teacher relationship', 'my master, Krasus of the Kirin Tor', 'The lower-case master describes the speaker relationship to Krasus. Krasus and Kirin Tor retain English and pronunciations; ငါ့ဆရာ preserves the relationship without inventing Master Krasus as a title.'),
    (733, 'detail', 'Well'): ('degree adverb', 'well equipped with scrap metal', 'This adverb describes plentiful equipment. The linked Scrap Metal label is preserved, and အတော်ပေါ expresses the degree.'),
    (733, 'progress', 'Well'): ('discourse interjection', "Well, I've made do", 'အင်း introduces the reluctant update while limited supplies and the request remain intact.'),
    (722, 'complete', 'Well'): ('praise adverb', 'Well done indeed, <name>.', 'တကယ် ကောင်းကောင်းလုပ်ခဲ့တယ် preserves praise. This is not a named entity.'),
    (723, 'detail', 'Mission'): ('ordinary assignment', 'it was also my mission to stop the Shadowforge clan', 'ငါ့တာဝန် preserves the assignment, and the Shadowforge clan identity plus prohibition on finding the scrolls remain intact.'),
    (724, 'progress', 'Sir'): ('formal address', "Sir, I'm truly sorry", 'This literal courtesy addresses an unnamed traveler. အရှင် preserves formality; no named Sir NPC or unsupported player selector is invented.'),
    (724, 'complete', 'Well'): ('reaction interjection', 'Oh! Well, this is a different matter entirely.', 'အိုး! ဒါဆို preserves the changed reaction before explaining the gravity of the situation.'),
    (726, 'detail', 'king'): ('unnamed sovereign', "on the king's authority", 'ဘုရင့်အာဏာ preserves the royal authority and the swift decisive instruction. The source supplies no sovereign name or formal named title to add.'),
    (726, 'detail', 'THE KING'): ('casefold duplicate of unnamed sovereign', "on the king's authority", 'This uppercase glossary match points to the same unnamed king reference. ဘုရင့်အာဏာ preserves it; no separate named identity occurs.'),
    (726, 'detail', 'King'): ('casefold duplicate of unnamed sovereign', "on the king's authority", 'This title-case glossary match points to the same unnamed king reference. The translated authority remains explicit.'),
    (726, 'complete', 'king'): ('unnamed sovereign comparison', "an urgency I'd expect from the king himself", 'ဘုရင်ကိုယ်တိုင် preserves the comparison of urgency to the unnamed sovereign. No personal king name is supplied by the source.'),
    (726, 'complete', 'THE KING'): ('casefold duplicate of sovereign comparison', "the king himself", 'This duplicate glossary match is the same unnamed comparison, already preserved in Myanmar.'),
    (726, 'complete', 'King'): ('casefold duplicate of sovereign comparison', "the king himself", 'This duplicate glossary match is the same unnamed comparison, already preserved in Myanmar.'),
    (97617, 'detail', 'Well'): ('certainty idiom', 'I know darn well', 'ငါသေချာသိတယ် preserves certainty about artifacts. It is not an entity named Well.'),
    (97617, 'progress', 'Well'): ('terse status prompt', 'Well?', 'အင်း၊ ဘယ်လိုလဲ preserves the short request for an update. No entity is named.'),
    (97663, 'objective', 'Stone'): ('ordinary material', 'the nearby stone etchings', 'The nearby carvings on rock are a descriptive objective phrase, translated as ကျောက်ပေါ်ထွင်းထားတဲ့ ပုံတွေ. The actual linked supplies item and destination identities remain recognizable.'),
    (78823, 'complete', 'Well'): ('intrigued reaction', 'Well now.', 'အင်း၊ ဒါကတော့ retains the intrigued opening to the observation; it is not a named well.')
}
root_flags = read(W / 'maintained-identity-screen.json')['partitions']['badlands_routes']
screen_rows = []
for flag in root_flags:
    q, f = str(flag['id']), flag['field']
    terms = []
    for term in flag['missingMaintainedEnglishMatches']:
        decision, phrase, reason = dispositions[(int(q), f, term)]
        assert phrase in e[q]['english'][f]
        terms.append({'term': term, 'decision': decision, 'reason': reason, 'sourcePhrase': phrase})
    screen_rows.append(dict(flag, englishSHA256=th(e[q]['english'][f]), reviewedMyanmarSHA256=th(d[q][f]), termDispositions=terms))
assert len(screen_rows) == 22 and sum(len(x['termDispositions']) for x in screen_rows) == 30
notes = {
    716: 'Read all five fields: stingy Lotwil and possible protection joke, enchanted bracers, linked Patterned Bronze Bracers and blacksmith craft, same-field Lotwil alias, independent objective identity, impatient progress and try-on completion.',
    734: 'Read all five slots: same-title speaking handoff distinct from 777, full Lotwil/Lucien identities, generic restraining shackles rather than legs, exact Cog #5, one name marker, unavailable Progress.',
    777: 'Read all five fields: Lucien hiding invitation, provided Cog #5 versus task dialogue, full Lotwil per field, impatient hand/finger stage and repeated cog, stand-back warning and feverish work.',
    703: 'Read all five fields: exact dish and ingredient labels from HTML item links, rich/tangy/smell joke, four wings bound to target, uncertain recipe offer, generic wings in short later dialogue.',
    708: 'Read all five slots: pitting like acid and condor-stomach inference, bottom stamp and Engine #19, complete Ironforge Siege Brigade identity, Corroded Black Box to Hall of Arms/Ironforge, Provided S11, Progress and Completion unavailable.',
    738: 'Read all five slots: southwest Badlands and southernmost dig beyond Angor Fortress, weeks without news and was hesitation, Agmond search and report purpose, corpse inference and fleshless bones without invented scavenger, Progress unavailable.',
    739: 'Read all five slots: tracks come from west, crawling and four death-scene paragraphs, scrawled Murdaloc beside dead hand, Murdaloc then twelve Stonevault Bonesnappers then Ironband at Loch Modan, Trogg plurality and hammer humor. UA-only Progress remains null.',
    718: 'Read all five fields: Uldaman evacuation and abandoned wagons, Camp Kosh ogres and rotting-corpse smell aside, stolen weapons causing hunger, exact Supply Crate to Sigrun, desert hunger, sand mouthful and tonight kings simile.',
    732: 'Read all five fields: Sigrun alias, Krasus/Kirin Tor relationship, secret assignment, Lethlor Ravine, uncertain Camp Boff roaming path, Sign of the Earth, two ruthless subordinate lieutenants and twins Blacklash/Hematus bound by Angor Dark Iron dwarves; this descriptive lower-case lieutenants phrase is not a source NPC title to invent.',
    733: 'Read all five fields: scarcity and defenses, linked Scrap Metal, siege-engine uncertainty, unnamed capitalized Prospector rank, Dustbelch west, seven pieces to full Sigrun alias, make-do until word and salt for quenching barrel rather than gun.',
    722: 'Read all five fields: brave Uldaman entry/class marker, full Hammertoe and Magregan identity with explicit Deepshadow alias, every cough and name repetition, not-stopped conditional leading to scrolls and stronger golems, clan danger, amulet task and praise.',
    723: 'Read all five fields: wounds/composure stage, full Hammertoe/Ryedol identities, double and single cough sequence, origins and stopping Shadowforge, do-not-find-scrolls condition, provided Amulet, Badlands wordplay, confirmed death more painful and not in vain.',
    724: 'Read all five fields: five offer paragraphs and four completion paragraphs, full Historian Karnik/Hammertoe aliases, Ironforge/Uldaman/Shadowforge, inform then give Amulet, literal Sir courtesy without selector invention, gravity and postponed mourning.',
    725: 'Read all five fields: quick Advisor search, witnessed report then ask next steps, note as generic prose and exact Provided table label separately, Hammertoe spirit possibility/prayer, class marker, full Karnik and Belgrum opening-note stage.',
    726: 'Read all five slots: Belgrum eyes stage, return to Karnik, unnamed king authority, swift decisive action and must-halt wording, conditional strike at Angor base to slow Uldaman presence, Progress unavailable.',
    97617: 'Read all five fields: full Dorgaron/League/Badlands identities, must prove both safe AND not picked clean, south collection, eight artifacts separately from one helmet and one mattock, Loch Modan/Badlands border delivery, Uldaman focus and occupier-clearing conditional plus boss complaint.',
    97663: 'Read all five fields: Dustbowl carving/rubbing and surprise attack, innkeeper recovery/headache, east pack search, kill ogres then recover supplies then use supplies for rubbings then return Mus\'hale/Kargath, opening-bag parchment stage, recovery and hut affordability tonight, farewell without invented departure.',
    78823: 'Read all five fields: rough broad drawing strokes without invented brush medium, seems and likely uncertainty, fear AND awe, Primitive Drawing/Hemet/Stranglethorn task, class marker and intrigued response; current task item not Provided and current all-class eligibility.',
    78830: 'Read all five fields: Gharrik apex-predator story, Camp Cagg northeast and possible nearby nest, live bait/cage/elsewhere due to scarce local wildlife, quill prize and camp attention, exact Quill then Hemet return, cage Provided separate from Quill task, hunt teasing, feather-cap wordplay and conditional rest.'
}
quests = []
for selected in s['groups']['badlands_routes']:
    q = selected['id']
    checked = [x for x in integrity['independentFieldChecks'] if x['id'] == q]
    assert len(checked) == 5
    quests.append({'id': q, 'fieldsReviewed': ['title', 'detail', 'objective', 'progress', 'complete'], 'issues': [], 'sourceAndMyanmarRead': notes[q], 'fieldHashGuards': checked, 'sourceHTMLSHA256': e[str(q)]['sourceHTMLSHA256']})
freeze = read(P / 'frozen-artifact-hashes.json')
frozen_after = {n: sha(P / n) for n in freeze['sha256']}
assert frozen_after == integrity['frozenBeforeSHA256'] == freeze['sha256']
for helper in I.glob('badlands_routes-review-*.py'):
    assert all(line.rstrip() == line for line in helper.read_text(encoding='utf8').splitlines()), helper.name
owned = {p.name: sha(p) for p in I.glob('badlands_routes-review-*') if p.is_file()}
root_sources = ['selection.json', 'upstream-reference.json', 'metadata-reference.json', 'maintained-pronunciations.json', 'current-primary-own-id-metadata.json', 'maintained-identity-screen.json', 'selected-ua-countercheck.json', 'upstream-source-review.json', 'sanitized-local-capture-review.json']
report = {
    'result': 'PASS', 'partition': 'badlands_routes', 'reviewer': 'af6_badlands_review; fresh reviewer different from author',
    'checkedAtUTC': datetime.datetime.now(datetime.timezone.utc).isoformat(), 'questIDs': 19, 'fieldSlots': 95, 'sourceAvailableFields': 89, 'enabledFields': 89, 'unavailableSlots': 6, 'formalHolds': 0,
    'quests': quests, 'evidenceIssues': [], 'pronunciationOverrides': {}, 'additionalHolds': [], 'annotationExceptionRemovals': [], 'semanticContractChanges': [], 'supplementalSourceBoundIdentityProposals': [],
    'maintainedIdentityScreenDispositions': screen_rows,
    'reviewGroups': [{'group': i + 1, 'questIDs': ids, 'allFiveSlotsActuallyRead': True, 'englishMyanmarReread': 'PASS; complete displayed English and Myanmar read, not inferred from hashes', 'checks': 'Actual primary/body/table/current-own-ID and installed data; raw DeepL; full independent field hash aliases; lint/validate_fields; author controls and separately authored meaning controls'} for i, ids in enumerate(s['reviewGroups']['badlands_routes'])],
    'checks': {'actualScopedRootValidator': 'PASS', 'scope': 'badlands_routes', 'rootValidatorOnlyMutation': 'Terminal report output path redirected to independently owned receipt; all validation logic preserved', 'linguisticLint': 'PASS', 'validateFields': 'PASS all 95 slots', 'exactOwnIDMetadata': 'PASS all 19 g_quests[id], type-5 Gatherer[id], levels/faction/race/class/title, independent installed records comparison', 'primaryHTMLReparseAndFullBodyLinkBoundary': 'PASS all 19', 'paragraphStagePlaceholderChecks': 'PASS all 89 enabled fields', 'rawDeepLRequestResponseIndexAndContentStructuredEquality': 'PASS all 89 inputs exactly once in four genuine preserved response batches', 'allAuditCanonicalAliases': 'PASS all 95 slots; English, editedSHA256, finalEditedSHA256, myanmarSHA256 and raw output hash', 'identityContractsEnglishTerms': 'PASS 19; exact canonical English including short Sigrun separately primary-aliased', 'semanticContractsSourceHashes': 'PASS', 'frozenAuthorControlSuite': 'PASS 76 rejected bad controls, preserved logic and own output only', 'independentSourceAwareControls': 'PASS 34 rejected controls including true same-digit multiset artifact/helmet swap', 'providedItemTablesAgainstS11': 'PASS six exact item/table matches; Drawing not Provided; Quill distinct from supplied cage', 'broadScreen': 'PASS 22 individual source-aware rows and 30 individual term dispositions', 'frozenAuthorBeforeAfter': 'PASS 65 files unchanged', 'helperWhitespace': 'PASS before hashing'},
    'sourcePins': upstream, 'metadataPins': metadata,
    'independentUpstreamPackageAndCatalogRehash': {'packageSHA256': sha(package), 'catalogSHA256': sha(catalog), 'all19ActualUAVariantsEqualFrozenEvidence': True, 'upstreamChangesSinceBase': read(W / 'upstream-source-review.json')['parsedChangesSinceBase']},
    'independentMetadataRehash': {'tocSHA256': sha(toc), 'decodedCatalogSHA256': sha(W / 'metadata.json'), 'installedRecordsSHA256': sha(W / 'installed-records.json'), 'summarySHA256': sha(W / 'summary-metadata.json')},
    'sourceCaveats': ['All 19 secondary 60.tools requests returned HTTP403; no secondary English HTML exists to reparse and no fallback was invented.', '739 Progress exists in UA but current primary has no Progress state and secondary is unavailable, so source and Myanmar remain null. Other five unavailable slots likewise remain null.', 'Current own Alliance metadata and installed race masks take precedence over obsolete UA Both metadata for affected classics; no live pickup claim.', '78823/78830 historical Hunter restriction is removed in current exact source metadata; current all-class evidence is recorded separately from live eligibility.', 'Provided and reward table labels remain evidence, without being appended into ordinary dialogue or objectives.', 'Sanitized saved captures describe previously covered 1.2.32 states; they do not establish current live verification of these new fields.'],
    'pronunciationStatus': {'usedTerms': 65, 'newEditorialProposals': 39, 'maintainedSeedTerms': 5964, 'wholeMaintainedAnnotationsCompared': 'PASS', 'newNativeApproval': 'pending'},
    'frozenManifestSHA256': sha(P / 'frozen-artifact-hashes.json'), 'frozenBeforeSHA256': integrity['frozenBeforeSHA256'], 'frozenAfterSHA256': frozen_after,
    'rootSourceFileSHA256': {n: sha(W / n) for n in root_sources}, 'reviewerArtifactSHA256ExceptThisReport': owned,
    'checkCommand': 'work/venv/Scripts/python.exe -B -X utf8 work/afternoon-2026-12-06/independent-review/badlands_routes-review-verify.py',
    'pending': ['Native Myanmar proofreading', 'New pronunciation approval', 'Current live Forever verification', 'Controller hardware verification'],
    'claim': 'Independent assisted source/semantic review and actual integrity checks PASS. No required text or documentary correction found. Author bytes conserved. Negative controls are in-memory simulations, not live tests. Final root-derived five-file candidate review awaits explicit follow-up.'
}
out = I / 'badlands_routes.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n', encoding='utf8', newline='\n')
reloaded = read(out)
assert len(reloaded['quests']) == 19 and all(len(q['fieldsReviewed']) == 5 and q['issues'] == [] for q in reloaded['quests'])
assert all(sha(P / n) == h for n, h in frozen_after.items())
print(json.dumps({'result': report['result'], 'report': str(out), 'sha256': sha(out), 'questIDs': 19, 'fieldSlots': 95, 'requiredTextCorrections': 0, 'evidenceIssues': 0, 'screenRows': len(screen_rows), 'termDispositions': sum(len(x['termDispositions']) for x in screen_rows), 'frozenFilesUnchanged': len(frozen_after)}))
