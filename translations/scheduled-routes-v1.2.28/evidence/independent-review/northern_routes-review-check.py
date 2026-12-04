import json,re,hashlib,datetime,sys,copy
from pathlib import Path
W=Path("work/morning-2026-12-04").resolve();P=W/"northern_routes";O=W/"independent-review";R=W.parent/"Myanmar-Forever-v1.2.28"
rd=lambda p:json.loads(p.read_text(encoding="utf-8"))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
ts=lambda t:hashlib.sha256(t.encode("utf-8")).hexdigest() if t is not None else None
freeze=rd(P/"frozen-artifact-hashes.json")
def frozen():
 return {"manifestSHA256":sha(P/"frozen-artifact-hashes.json"),"files":len(freeze["sha256"]),"mismatches":[n for n,h in freeze["sha256"].items() if sha(P/n)!=h]}
before=frozen();assert before["manifestSHA256"]=="859c0e4e7ccc2d2cb584273050b62007caf4bae04b5dd1c8ca011c19f7e09e7a" and not before["mismatches"]
sys.path.insert(0,str(R/"tools"))
from fetch_quest_sources import parse_wowhead,clean,fields as headings
sel=rd(W/"selection.json");e=rd(P/"english-sources.json");m=rd(P/"edited.json");bd=rd(P/"source-boundaries.json");rootmeta=rd(W/"current-primary-own-id-metadata.json")["records"];installed=rd(W/"metadata.json");audit={str(x["id"]):x for x in rd(P/"review-audit.json")};prov=rd(P/"comparison-provenance.json")
metadata=[];second_diffs=[];linked=[];objective_tables=[];provenance=[]
for row in sel["groups"]["northern_routes"]:
 q=str(row["id"]);raw=(P/(q+"-wowhead.html")).read_text(encoding="utf-8")
 own=json.loads(re.search(r"\$\.extend\(g_quests\["+q+r"\], (\{[^\n]+\})\);",raw)[1])
 gathers=[]
 for match in re.finditer(r"WH\.Gatherer.addData\(5, 16, (\{[^\n]+\})\);",raw):
  data=json.loads(match[1])
  if q in data:gathers.append(data[q])
 assert own["id"]==int(q) and gathers
 assert own==bd[q]["ownQuestMetadata"]==rootmeta[q]["ownQuest"]
 assert gathers==bd[q]["ownGathererRecords"] and all(g["reqclass"]==0 and g["reqrace"]==0 for g in gathers)
 assert installed[q]==row["installedRecord"]==bd[q]["installedMetadata"]
 assert (own["name"],own["level"],own["reqlevel"])==(installed[q]["S"]["1"],installed[q]["S"]["5"],installed[q]["S"]["4"])
 assert e[q]["english"]==parse_wowhead(raw)
 assert all(x["en"]==own["name"] for x in row["uaVariants"])
 assert row["uaVariants"]==bd[q]["uaVariants"]
 assert sha(P/(q+"-wowhead.html"))==e[q]["sourceHTMLSHA256"]==rootmeta[q]["sourceHTMLSHA256"]
 secondary=(P/(q+"-sixty.html")).read_text(encoding="utf-8")
 patterns={"title":r"<h1[^>]*>(.*?)</h1>","objective":r'<article[^>]*>\s*<p class="preserve-lines">(.*?)</p>'}
 patterns.update({f:rf'<h2>{h}</h2>\s*<p class="preserve-lines">(.*?)</p>' for f,h in headings.items()})
 sec={f:clean(mt[1])or None if (mt:=re.search(pat,secondary,re.S)) else None for f,pat in patterns.items()}
 assert sec==e[q]["references"]["sixty"]["english"]
 assert sha(P/(q+"-sixty.html"))==e[q]["references"]["sixty"]["sha256"]
 for f,en in e[q]["english"].items():
  if sec[f]!=en:
   second_diffs.append({"id":int(q),"field":f,"primary":en,"secondary":sec[f]})
  for alias in ["englishSHA256"]:
   assert audit[q]["fields"][f][alias]==ts(en)
  for alias in ["myanmarSHA256","editedSHA256","finalEditedSHA256"]:
   assert audit[q]["fields"][f][alias]==ts(m[q][f])
  if m[q][f] is not None:
   assert en is not None and len(en.split("\n\n"))==len(m[q][f].split("\n\n"))
  fragment=bd[q]["fields"][f]["rawHTML"]or""
  for href,label in re.findall(r'<a[^>]*href="([^"]+)"[^>]*>(.*?)</a>',fragment,re.S):
   text=clean(label)
   if re.search(r"/(?:npc|item|object|spell|faction)=",href):linked.append({"id":int(q),"field":f,"label":text,"href":href,"retained":text in (m[q][f]or"")})
 body=re.search(r'<h1[^>]*class="heading-size-1"[^>]*>.*?</h1>(.*?)<h2[^>]*>Description</h2>',raw,re.S)
 if body:
  beforedesc=re.sub(r"<script\b[^>]*>.*?</script>","",body[1],flags=re.S|re.I)
  tables=re.findall(r"<table\b.*?</table>",beforedesc,re.S)
  objective_tables.append({"id":int(q),"tables":[clean(x) for x in tables],"objective":e[q]["english"]["objective"]})
 metadata.append({"id":int(q),"name":own["name"],"level":own["level"],"requiredLevel":own["reqlevel"],"side":own.get("side"),"gathererSide":[g.get("_side") for g in gathers],"requiredRace":[g["reqrace"]for g in gathers],"requiredClass":[g["reqclass"]for g in gathers],"installedRaceMask":installed[q]["S"].get("6"),"preQuestGroup":installed[q].get("12"),"preQuestSingle":installed[q].get("13"),"nextQuestInChain":installed[q]["S"].get("22"),"UA":[{"en":u["en"],"faction":u.get("faction"),"availableFields":[f for f in ("title","detail","objective","progress","complete")if u[f]is not None]}for u in row["uaVariants"]],"change":own.get("envChange")})
# Execute the actual root scoped verifier with ONLY final report receiver redirected.
vp=W/"verify_workers.py";v=vp.read_text(encoding="utf-8")
target="(W/filename if len(groups)==3 else W/groups[0]/filename).write_text"
replacement="(W/'independent-review/northern_routes-review-raw.json').write_text"
assert v.count(target)==1;v=v.replace(target,replacement)
saved_argv=sys.argv;sys.argv=[str(vp),"northern_routes"]
exec(compile(v,str(vp),"exec"),{"__file__":str(vp),"__name__":"__main__"})
sys.argv=saved_argv
# Execute all original semantic positive/negative controls, redirecting only its final receipt.
sp=P/"check_semantics.py";s=sp.read_text(encoding="utf-8")
target="(P/'semantic-check-receipt.json').write_text"
assert s.count(target)==1;s=s.replace(target,"(W/'independent-review/northern_routes-review-semantics.json').write_text")
exec(compile(s,str(sp),"exec"),{"__file__":str(sp),"__name__":"__main__","W":W})
# Original unflattened tool responses must contain the identical translated target object.
for batch in prov["batchFiles"]:
 original=batch.get("originalResponseFile")
 assert original,(batch,"missing original tool response")
 orig=rd(P/original);processed=rd(P/batch["responseFile"])
 structured=orig.get("structuredContent")
 if structured is None:
  parsed=[json.loads(c["text"])for c in orig.get("content",[])if c.get("type")=="text" and c["text"].lstrip().startswith("{")]
  structured=next(x for x in parsed if "translations"in x)
 assert structured==processed
 request=rd(P/batch["requestFile"])
 assert request.get("sourceLang")is None and request.get("sourceLangs")is None
 assert request["targetLangs"]==["MY"] and not request.get("customInstructions")
 context=request.get("context")
 assert context and any(context in en for entry in e.values()for en in entry["english"].values()if en)
 provenance.append({"request":batch["requestFile"],"texts":len(request["text"]),"characters":sum(map(len,request["text"])),"originalResponse":original,"originalResponseSHA256":sha(P/original),"structuredEqualsStoredResponse":True,"literalSourceContextSupplied":True,"ignoredParameters":processed.get("ignoredParameters",[])})
after=frozen();assert not after["mismatches"]
result={"result":"PASS","checkedAtUTC":datetime.datetime.now(datetime.timezone.utc).isoformat(),"frozenBefore":before,"frozenAfter":after,"metadata":metadata,"secondaryDifferences":second_diffs,"linkedIdentities":linked,"objectiveTables":objective_tables,"genuineDeepLOriginalResponses":provenance,"sourceFileHashes":{n:sha(P/n)for n in ["edited.json","english-sources.json","review-audit.json","comparison-provenance.json","source-boundaries.json","source-sanity.json","semantic-notes.json","maintained-identity-screen.json"]},"pending":["Native Myanmar proofreading","New pronunciation approval","Current live Forever verification","Controller hardware verification"]}
(O/"northern_routes-review-checks.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8",newline="\n")
print(json.dumps({"result":"PASS","metadata":metadata,"linkedMissing":[x for x in linked if not x["retained"]],"objectiveTables":objective_tables,"deepl":provenance},ensure_ascii=False,indent=2))
