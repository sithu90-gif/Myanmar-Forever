from pathlib import Path
import json,hashlib,sys,io,contextlib,datetime
P=Path(__file__).resolve().parents[3];W=P/'work/morning-2026-12-08';A=W/'gnomeregan_scarlet';O=W/'independent-review'
j=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
f=j(A/'frozen-artifact-hashes.json');assert sha(A/'frozen-artifact-hashes.json')=='fa3a4850b648b0be5c360eb01794a05d4b0f23f3661a2b26aeb3c77b5d288dc8'
def frozen():
 current={n:sha(A/n) for n in f['sha256']};assert current==f['sha256'];return current
def save(n,d):(O/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
before=frozen();save('gnomeregan_scarlet-review-frozen-before.json',{'result':'PASS','manifestSHA256':sha(A/'frozen-artifact-hashes.json'),'files':before})
runs=[]
for source,old,new,name,args in [(W/'verify_workers.py','(W/filename if len(groups)==3 else W/groups[0]/filename)',"(W/'independent-review/gnomeregan_scarlet-review-raw.json')",'scopedRootValidator',['gnomeregan_scarlet']),(A/'check_gnome.py','write("gnome-check-receipt.json",out)',"(W/'independent-review/gnomeregan_scarlet-review-contracts.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\\n',encoding='utf8',newline='\\n')",'actualSourceBoundContracts',[])]:
 text=source.read_text(encoding='utf8');assert text.count(old)==1;(newtext,count)=(text.replace(old,new),text.count(old));out=io.StringIO();sys.argv=[str(source),*args]
 with contextlib.redirect_stdout(out):exec(compile(newtext,str(source),'exec'),{'__file__':str(source),'__name__':'__main__'})
 runs.append({'name':name,'source':str(source),'sourceSHA256':sha(source),'onlyReplacement':{'old':old,'new':new,'count':count},'stdout':out.getvalue(),'result':'PASS'})
 frozen()
save('gnomeregan_scarlet-review-validator-execution.json',{'result':'PASS','runs':runs,'frozenAfter':frozen(),'checkedAtUTC':datetime.datetime.now(datetime.timezone.utc).isoformat()})
print(json.dumps({'result':'PASS','frozenFiles':len(before),'runs':[r['name'] for r in runs]}))
