import datetime,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent;W=D.parent;P=W/'northern_routes'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tsha=lambda t:hashlib.sha256(t.encode('utf8')).hexdigest()
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
reportFile=D/'northern_routes.json';oldReportSHA=sha(reportFile);assert oldReportSHA=='df37ef948798a73054ff0993350c8d754d0fd13f0aacf8472fced65e9a0a3482'
frozen=read(P/'frozen-artifact-hashes.json');assert len(frozen['sha256'])==70
for n,h in frozen['sha256'].items():assert sha(P/n)==h
screenFile=W/'maintained-identity-screen.json';screenSHA=sha(screenFile);assert screenSHA=='3e5c5628e015149e3b2f9cbd29b583ebc5107604a7ebdc8803a17afda1446ff8'
rootRows=read(screenFile)['partitions']['northern_routes'];assert len(rootRows)==17
report=read(reportFile);en=read(P/'english-sources.json');my=read(P/'edited.json');ownRows=report['broadMaintainedIdentityScreen']['rows'];own={(x['id'],x['field']):x for x in ownRows};assert len(own)==len(rootRows)
bound=[]
for i,row in enumerate(rootRows):
 q,f=row['id'],row['field'];prior=own[q,f];assert row['missingMaintainedEnglishMatches']==prior['missingMaintainedEnglishMatches']
 eh=tsha(en[str(q)]['english'][f]);mh=tsha(my[str(q)][f]);assert eh==prior['englishSHA256'] and mh==prior['reviewedMyanmarSHA256']
 byTerm={x['term']:x for x in prior['dispositions']};assert set(byTerm)==set(row['missingMaintainedEnglishMatches'])
 termDispositions=[]
 for t in row['missingMaintainedEnglishMatches']:
  v=byTerm[t];assert v['sourceEnglish']==en[str(q)]['english'][f] and v['reason']
  termDispositions.append({'term':t,'result':'NO_CHANGE_REQUIRED','disposition':v['disposition'],'reason':v['reason'],'sourceEnglish':v['sourceEnglish'],'englishSHA256':eh,'reviewedMyanmarSHA256':mh})
 rowhash=tsha(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')))
 bound.append(dict(row,rootScreenRowIndex=i,rootScreenRowSHA256=rowhash,englishSHA256=eh,reviewedMyanmarSHA256=mh,termDispositions=termDispositions))
assert sum(len(x['termDispositions']) for x in bound)==22
stamp=datetime.datetime.now(datetime.timezone.utc).isoformat();rowsHash=tsha(json.dumps(rootRows,ensure_ascii=False,sort_keys=True,separators=(',',':')))
report['maintainedIdentityScreenSHA256']=screenSHA
report['rootScreenSHA256']=screenSHA
report['maintainedIdentityScreenDispositions']=bound
report['broadMaintainedIdentityScreen']['rootFinalScreenBinding']={'result':'PASS','file':'maintained-identity-screen.json','fileSHA256':screenSHA,'partition':'northern_routes','exactRootPartitionRowsSHA256':rowsHash,'rowsBound':17,'termsBound':22,'sourceAndAuthorFieldHashesMatch':True,'boundAtUTC':stamp}
report['fileHashes']['rootMaintainedIdentityScreen']=screenSHA
report['checks']['rootFinalMaintainedScreenBinding']='PASS17 exact rows/22 exact terms with per-row and source/author-field SHA256 guards;0 unresolved;0 required changes'
report['commands'].append('work/venv/Scripts/python.exe -B -X utf8 work/morning-2026-12-05/independent-review/northern_routes-review-bind-screen.py')
for n,h in frozen['sha256'].items():assert sha(P/n)==h
assert sha(screenFile)==screenSHA
write(reportFile,report)
receipt={'result':'PASS','partition':'northern_routes','rootScreenSHA256':screenSHA,'rootPartitionRowsSHA256':rowsHash,'rows':17,'terms':22,'initialReportBeforeSHA256':oldReportSHA,'updatedReportSHA256':sha(reportFile),'frozenAuthorFilesVerifiedBeforeAndAfter':70,'frozenManifestSHA256':sha(P/'frozen-artifact-hashes.json'),'requiredChanges':0,'unresolvedTerms':0,'nativeMyanmarProofreading':'pending','currentLiveVerification':'not tested','controllerHardwareVerification':'not tested','checkedAtUTC':stamp}
write(D/'northern_routes-review-root-screen-binding.json',receipt)
check=read(reportFile);assert check['maintainedIdentityScreenDispositions']==bound and check['result']=='PASS';assert all(sha(P/n)==h for n,h in frozen['sha256'].items())
print(json.dumps(receipt,ensure_ascii=False))
