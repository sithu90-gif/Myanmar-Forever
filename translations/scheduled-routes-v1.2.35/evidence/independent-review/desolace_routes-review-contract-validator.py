from pathlib import Path
import json,copy,re,sys,hashlib
D=Path(__file__).resolve().parent;W=D.parent;R=W.parent/'Myanmar-Forever-v1.2.35';read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
s=read(D/'semantic-contracts.json');identity=read(D/'identity-contracts.json');primaryIds=identity['contracts'];extraIds=identity.get('additionalContracts',[]);ids=primaryIds+extraIds;d=read(D/'edited.json');src=read(D/'english-sources.json')
for c in ids:
 en=src[str(c['id'])]['english'][c['field']]
 assert all(term.casefold() in en.casefold() for term in c.get('englishTerms',c['terms'])),(c['id'],'Canonical English terms unsupported')
 assert hashlib.sha256(en.encode()).hexdigest()==c['englishSHA256']
for k,h in s['englishSHA256'].items():
 q,f=k.split('.');en=src[q]['english'][f];assert (hashlib.sha256(en.encode()).hexdigest() if en is not None else None)==h,(q,f,'Source hash binding changed')
def check(values):
 for c in ids:
  t=values[str(c['id'])][c['field']];assert t and all(x.casefold() in t.casefold() for x in c['terms']),(c['id'],'source identity')
 for c in s['numeric']:
  t=values[str(c['id'])][c['field']];bs=c['bindings'];cursor=0
  for i,b in enumerate(bs):
   if b.get('span'):
    span=b['span'];assert span in t and b['term'] in span and [int(x) for x in re.findall(r'\d+',span)]==[b['quantity']],(c['id'],b['term'],'source quantity span')
    continue
   a=t.index(b['term'],cursor)+len(b['term']);z=t.index(bs[i+1]['term'],a) if i+1<len(bs) else len(t)
   n=re.search(r'\d+',t[a:z]);assert n and int(n.group())==b['quantity'],(c['id'],b['term'],'target quantity')
   cursor=a
 for c in s['written']+s['actions']:
  t=values[str(c['id'])][c['field']];assert all(x in t for x in c['needles']) and not any(x in t for x in c.get('forbidden',[])),(c['id'],'written quantity/action/condition')
 for c in s['ordered']:
  t=values[str(c['id'])][c['field']];at=-1
  for term in c['terms']:
   at=t.find(term,at+1);assert at>=0,(c['id'],'task order')
 for c in s['directions']:
  t=values[str(c['id'])][c['field']]
  for b in c['bindings']:
   if b.get('needle'):assert b['needle'] in t,(c['id'],'direction/place span')
   elif b.get('span'):assert b['span'] in t,(c['id'],'direction/place span')
   else:assert re.search(re.escape(b['direction'])+r'\s*'+re.escape(b['place']),t),(c['id'],'direction/place')
 for q,f in s['formalHolds']:assert values[str(q)][f] is None,(q,f,'unsupported field enabled')
 for q,row in src.items():
  for f,en in row['english'].items():
   if en is None:assert values[q][f] is None,(q,f,'invented source state')
check(d);cases=[]
def negative(name,q,f,fn):
 x=copy.deepcopy(d);x[q][f]=fn(x[q][f]);assert x[q][f]!=d[q][f],('negative no-op',name)
 try:check(x)
 except (AssertionError,ValueError,TypeError):cases.append({'case':name,'result':'rejected'});return
 raise AssertionError('Bad control accepted: '+name)
# Wrong targets must fail even when numeric totals and player markers remain valid.
for c in ids:
 term=c['terms'][0]
 negative('Wrong objective identity '+str(c['id']),str(c['id']),c['field'],lambda t,term=term:re.sub(re.escape(term),'WRONG_SOURCE_TARGET',t,flags=re.I))
for c in s['numeric']:
 q=str(c['id']);f=c['field'];first=c['bindings'][0];term=first['term'];number=first['quantity']
 def mutate(t,term=term,number=number,span=first.get('span')):
  at=t.index(span) if span else t.index(term)+len(term);region=t[at:at+len(span)] if span else t[at:];m=re.search(r'\d+',region);assert m
  return t[:at+m.start()]+str(number+1)+t[at+m.end():]
 negative('Wrong target quantity '+q,q,f,mutate)
for c in s['written']+s['actions']:
 needle=c['needles'][0]
 negative('Remove reviewed condition '+str(c['id'])+'.'+c['field'],str(c['id']),c['field'],lambda t,needle=needle:t.replace(needle,'REMOVED_CONDITION'))
for c in s['ordered']:
 a,b=c['terms'][:2]
 negative('Swap task stages '+str(c['id']),str(c['id']),c['field'],lambda t,a=a,b=b:t.replace(a,'STAGE_TMP').replace(b,a).replace('STAGE_TMP',b))
for c in s['directions']:
 for binding in c['bindings']:
  direction=binding['direction']
  negative('Wrong direction/place binding '+str(c['id'])+'.'+c['field'],str(c['id']),c['field'],lambda t,direction=direction:t.replace(direction,'WRONG_DIRECTION'))
for q,f in s['formalHolds']:negative('Enable unsupported field '+str(q)+'.'+f,str(q),f,lambda t:'Unsupported invented branch')
# Only unequal source target counts can form a meaningful same-multiset swap.
for c in s['numeric']:
 bs=c['bindings']
 if len(bs)<2 or bs[0]['quantity']==bs[1]['quantity']:continue
 qa,qb=str(bs[0]['quantity']),str(bs[1]['quantity'])
 negative('Swap unequal target counts '+str(c['id']),str(c['id']),c['field'],lambda t,qa=qa,qb=qb:t.replace(qa,'COUNT_TMP',1).replace(qb,qa,1).replace('COUNT_TMP',qb,1))
out={'result':'PASS','sourceIdentityContracts':len(primaryIds),'additionalIdentityContracts':len(extraIds),'numericTargetBindings':sum(len(c['bindings']) for c in s['numeric']),'writtenTargetBindings':len(s['written']),'orderedTaskContracts':len(s['ordered']),'actionContracts':len(s['actions']),'directionBindings':sum(len(c['bindings']) for c in s['directions']),'negativeCases':cases,'guardedFieldHashes':{q:{f:hashlib.sha256(t.encode()).hexdigest() if t else None for f,t in fs.items()} for q,fs in d.items()},'claim':'Source-grounded regressions supplement separate assisted bilingual review; not native proofreading or current live verification.'}
(W/'independent-review/desolace_routes-review-contracts.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
print(json.dumps({k:v for k,v in out.items() if k not in ['negativeCases','guardedFieldHashes']}));print('Rejected negative controls:',len(cases))
