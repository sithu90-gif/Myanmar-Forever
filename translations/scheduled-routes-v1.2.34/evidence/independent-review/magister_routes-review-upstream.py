from pathlib import Path
import ast,base64,struct,json,sys,hashlib,urllib.request,zipfile,re,datetime
root=Path.cwd();w=root/'work/morning-2026-12-07';p=w/'magister_routes';r=root/'work/Myanmar-Forever-v1.2.34';o=w/'independent-review';read=lambda p:json.loads(p.read_text(encoding='utf8'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ref=read(w/'upstream-reference.json');sel=read(w/'selection.json')
def get(u):return json.load(urllib.request.urlopen(urllib.request.Request(u,headers={'User-Agent':'MyanmarForever-independent-source-review','Cache-Control':'no-cache'}),timeout=25))
release=get('https://api.github.com/repos/sysrover/UA_Forever/releases/latest');assert release['tag_name']==ref['version'] and release['published_at']==ref['publishedAtUTC']
tag=get('https://api.github.com/repos/sysrover/UA_Forever/git/ref/tags/'+release['tag_name']);obj=tag['object']
while obj['type']=='tag':obj=get(obj['url'])['object']
assert obj['type']=='commit' and obj['sha']==ref['commit']
asset=next(x for x in release['assets'] if x['name'].endswith('.zip'));package=root/'work/upstream'/asset['name'];catalog=root/'work/upstream/1.2.1/UA_Forever/entries/forever/cliend_db/quests.lua';assert sha(package)==ref['assetSHA256'] and asset['digest']=='sha256:'+sha(package) and sha(catalog)==ref['catalogSHA256']
with zipfile.ZipFile(package) as z:
    name=next(x for x in z.namelist() if x.endswith('entries/forever/cliend_db/quests.lua'));assert z.read(name)==catalog.read_bytes()
sys.path.insert(0,str(r/'tools'));from audit_coverage import load_ua
ua,_=load_ua(catalog)
for row in sel['groups']['magister_routes']:assert ua[row['id']]==row['uaVariants']
toc=Path('C:/Program Files (x86)/World of Warcraft/_forever_/Interface/AddOns/QuestieDB/QuestieDB_Forever.toc');raw=toc.read_text(encoding='utf-8-sig');mp=read(w/'metadata-reference.json');assert sha(toc)==mp['tocSHA256'] and re.search(r'^## Version:\s*(.+)',raw,re.M)[1]==mp['version']
tree=ast.parse((root/'work/skyborne/decode_questie.py').read_text(encoding='utf-8-sig'));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='decode');scope={'base64':base64,'struct':struct};exec(compile(ast.Module(body=[fn],type_ignores=[]),'<decoder>','exec'),scope);decoded={}
for line in raw.splitlines():
    m=re.match(r'## X-Quest-(\d+)-(\w+): (.+)',line)
    if m:q,k,v=m.groups();decoded.setdefault(q,{})[k]=scope['decode'](v)
decoded=json.loads(json.dumps(decoded))
for q,row in decoded.items():
    if isinstance(row.get('S'),list):row['S']={str(i+1):v for i,v in enumerate(row['S'])}
assert decoded==read(w/'metadata.json') and len(decoded)==mp['questCount']==6098
rawresponse=[]
for fn in sorted(p.glob('deepl-*-response.json')):
    data=read(fn);assert not data['isError'];payload=data['structuredContent'];js=[json.loads(t['text']) for t in data['content'] if t['type']=='text' and t['text'].lstrip().startswith('{')];assert any(v==payload for v in js)
    assert payload['ignoredParameters']==['context'];rawresponse.append({'file':fn.name,'sha256':sha(fn),'contentMirrorsStructuredPayload':True,'ignoredParameters':payload['ignoredParameters']})
receipt={'result':'PASS','checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'officialLatest':{k:release[k] for k in ['tag_name','published_at','html_url']},'commit':obj['sha'],'asset':{k:asset[k] for k in ['name','digest','browser_download_url']},'packageSHA256':sha(package),'catalogSHA256':sha(catalog),'packageCatalogByteEquality':True,'selectedUAVariantsCompared':20,'installedVersion':mp['version'],'installedTOCSHA256':sha(toc),'decodedInstalledRecordsCompared':6098,'rawDeepLResponseEnvelopeChecks':rawresponse,'cacheCaveat':'Web search cached latest redirected to1.1.4; direct uncached GitHub API confirms1.2.1, matching actual package/catalog.'}
(o/'magister_routes-review-upstream.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(receipt,ensure_ascii=False))
