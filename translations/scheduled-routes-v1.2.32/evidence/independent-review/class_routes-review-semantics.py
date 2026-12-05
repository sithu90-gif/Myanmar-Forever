import json,hashlib,copy,re,datetime
from pathlib import Path
W=Path(__file__).resolve().parent.parent;P=W/'class_routes';O=Path(__file__).resolve().parent
L=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest();ts=lambda t:None if t is None else hashlib.sha256(t.encode()).hexdigest();write=lambda p,x:p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8',newline='\n')
e=L(P/'english-sources.json');m=L(P/'edited.json');selection=L(W/'selection.json');integrity=L(O/'class_routes-review-integrity.json');fields=['title','detail','objective','progress','complete']
# Independent source-bound checks chosen after the full bilingual read.
checks=[]
def add(q,f,source,needle,label):
 assert source in e[str(q)]['english'][f],(q,f,source)
 assert needle in m[str(q)][f],(q,f,needle)
 checks.append({'id':q,'field':f,'sourcePhrase':source,'requiredMyanmar':needle,'meaning':label,'englishSHA256':ts(e[str(q)]['english'][f]),'reviewedMyanmarSHA256':ts(m[str(q)][f])})
add(95771,'complete',"Perhaps after you've seen enough of the world",'နားလည်လာကောင်း လာလိမ့်မယ်','Understanding remains tentative')
add(95771,'complete','Perhaps a taste of this power will change your perspective.','ပြောင်းလဲစေကောင်း ပြောင်းလဲစေလိမ့်မယ်','Perspective change remains tentative')
add(4485,'detail','do not disappoint us by becoming arrogant.','မာနကြီးလာပြီး ငါတို့ကို စိတ်မပျက်စေနဲ့','Negative anti-arrogance command')
add(4486,'complete','if you prove worthy.','မင်းဟာ ထိုက်တန်သူဖြစ်ကြောင်း ပြနိုင်ရင်','Aid depends on proving worthy')
add(94971,'detail','our need for steeds to bear us into battle has not.','လိုအပ်နေဆဲပဲ','Need for mounts persists')
add(79939,'detail','return to Katherine with the broken hammer.','ကို ယူကာ Katherine the Pure','Current Katherine return with the weapon')
add(79945,'detail','It appears that he did not go down without a fight.','မတိုက်ခိုက်ဘဲ အညံ့ခံခဲ့တာတော့ မဟုတ်ပုံပဲ','Resisted capture remains an inference')
add(79946,'complete',"They didn't even... ask me any questions...",'မေးခွန်းတစ်ခွန်းတောင် မမေးခဲ့ဘူး','No questioning before injury')
add(79963,'detail','immediate healing or he will die.','ချက်ချင်း ကုသပေးဖို့ လိုတယ်။ မဟုတ်ရင် သူသေလိမ့်မယ်','Immediate heal or death')
add(96438,'detail','If one of our people was involved--or fell there...','ပါခဲ့ရင်ဖြစ်ဖြစ်၊ အဲဒီမှာ ကျဆုံးခဲ့ရင်ဖြစ်ဖြစ်','Either involvement or death is uncertain')
add(96449,'detail','far to the south of here.','ဒီကနေ တောင်ဘက် အဝေးကြီးမှာ','Named landing lies far south')
add(96449,'detail','just past the northernmost dock.','မြောက်ဘက်အစွန်ဆုံး ဆိပ်ခံတံတားကို နည်းနည်းကျော်ပြီး','Boat location beyond northernmost dock')
add(79970,'detail','I can find my way out of here on my own.','ဒီကနေ ကိုယ့်ဘာသာ ထွက်နိုင်တယ်','Aeonas can exit independently')
add(4964,'complete','both hands','လက်နှစ်ဖက်လုံး သုံးရမယ့် Staff of Dar\'Orahil','Two hands bound to staff')
add(4964,'complete','a felhound','Felhound (ဖဲလ်ဟောင်ဒ်)','Dar branch target is Felhound')
add(4975,'complete','the infernal','Infernal (အင်ဖာနယ်လ်)','Noh branch target is Infernal')
add(3631,'detail',"I say you're not prepared",'အသင့်မဖြစ်သေးဘူး','Trainer thinks player is unprepared')
add(4488,'detail',"If you're not careful",'သတိမထားရင်','Conditional corruption warning')
add(4489,'detail','perhaps you remember him?','သူ့ကို မင်းမှတ်မိကောင်း မှတ်မိမယ်','Recall remains tentative')
add(4490,'detail','it will not be easy.','လွယ်မှာတော့ မဟုတ်ဘူး','Future acquisition will not be easy')
ordered=[(79946,'objective',['Katherine the Pure','ထို့နောက်','Scarlet Monastery']),(96449,'complete',['အလောင်းက သင့်ရှေ့တွင်','သင်ကုန်းလိုက်စဉ်','သင့်နောက်ဘက်မှ','သတိထား']),(4964,'objective',['အပြီးသတ်ပေးသည်အထိ စောင့်ပါ','ထို့နောက်','ထပ်မံစကားပြောပါ']),(4975,'objective',['အပြီးသတ်ပေးသည်အထိ စောင့်ပါ','ထို့နောက်','ထပ်မံစကားပြောပါ'])]
def verify_semantic(d):
 for c in checks:assert c['requiredMyanmar'] in d[str(c['id'])][c['field']]
 for q,f,needles in ordered:
  positions=[d[str(q)][f].index(n) for n in needles];assert positions==sorted(positions) and len(set(positions))==len(positions)
 for q in [1661,4486,4487]:assert d[str(q)]['detail'] is None
verify_semantic(m)
def reject(d):
 try:verify_semantic(d)
 except (AssertionError,ValueError):return True
 return False
neg=[]
for c in checks:
 q=str(c['id']);f=c['field'];bad=copy.deepcopy(m);old=c['requiredMyanmar'];new=old.replace('တောင်ဘက်','မြောက်ဘက်').replace('မြောက်ဘက်အစွန်ဆုံး','တောင်ဘက်အစွန်ဆုံး').replace('လက်နှစ်ဖက်လုံး','လက်တစ်ဖက်သာ').replace('Felhound','Infernal').replace('Infernal (အင်ဖာနယ်လ်)','Felhound (အင်ဖာနယ်လ်)')
 if new==old:
  pairs=[('ပြောင်းလဲစေကောင်း ပြောင်းလဲစေလိမ့်မယ်','သေချာပေါက် ပြောင်းလဲစေမယ်'),('ကောင်း လာလိမ့်မယ်','မှာ သေချာတယ်'),('စိတ်မပျက်စေနဲ့','စိတ်ပျက်စေပါ'),('ပြနိုင်ရင်','ပြနိုင်သည်ဖြစ်စေ မပြနိုင်သည်ဖြစ်စေ'),('လိုအပ်နေဆဲပဲ','မလိုအပ်တော့ဘူး'),('Katherine the Pure','Duthorian Rall'),('မဟုတ်ပုံပဲ','ဟုတ်ပုံပဲ'),('မမေးခဲ့ဘူး','မေးခဲ့တယ်'),('ချက်ချင်း','နောက်မှ'),('ဖြစ်ဖြစ်','သေချာတယ်'),('ကိုယ့်ဘာသာ','အခြားသူမပါဘဲ မ'),('အသင့်မဖြစ်သေးဘူး','အသင့်ဖြစ်ပြီ'),('သတိမထားရင်','သတိထားလည်း'),('မှတ်မိကောင်း မှတ်မိမယ်','သေချာပေါက် မှတ်မိတယ်'),('လွယ်မှာတော့ မဟုတ်ဘူး','လွယ်လိမ့်မယ်')]
  for a,b in pairs:
   if a in new:new=new.replace(a,b,1);break
 assert new!=old,(q,f,old);bad[q][f]=bad[q][f].replace(old,new,1);assert reject(bad),(q,f,'bad control passed')
 neg.append({'id':c['id'],'field':f,'meaning':c['meaning'],'sourcePhrase':c['sourcePhrase'],'original':old,'mutant':new,'result':'rejected'})
# Real order reversal, preserving all same stage phrases, supplementing needle deletion tests.
ordered=[(79946,'objective',['Katherine the Pure','ထို့နောက်','Scarlet Monastery']),(96449,'complete',['အလောင်းက သင့်ရှေ့တွင်','သင်ကုန်းလိုက်စဉ်','သင့်နောက်ဘက်မှ','သတိထား']),(4964,'objective',['အပြီးသတ်ပေးသည်အထိ စောင့်ပါ','ထို့နောက်','ထပ်မံစကားပြောပါ']),(4975,'objective',['အပြီးသတ်ပေးသည်အထိ စောင့်ပါ','ထို့နောက်','ထပ်မံစကားပြောပါ'])]
for q,f,needles in ordered:
 t=m[str(q)][f];positions=[t.index(n) for n in needles];assert positions==sorted(positions);a,b=needles[0],needles[-1];mut=t.replace(a,'@@FIRST@@',1).replace(b,a,1).replace('@@FIRST@@',b,1);loc=[mut.index(n) for n in needles];assert loc!=sorted(loc);d=copy.deepcopy(m);d[str(q)][f]=mut;assert reject(d);neg.append({'id':q,'field':f,'case':'reverse first and final stage while keeping all phrases','sourceEnglish':e[str(q)]['english'][f],'needles':needles,'result':'rejected'})
# Actual source metadata and the full-field holds stay independent from text constraints.
for q,token in [(1661,'<brother/sister>'),(4486,'<his/her>'),(4487,'<succubus/infernal>')]:
 h=next(x for x in L(P/'held-fields.json') if x['id']==q);assert m[str(q)]['detail'] is None and token in h['sourceEnglish'] and h['rawDeepLProposal'];assert h['rawDeepLSHA256']==ts(h['rawDeepLProposal']);d=copy.deepcopy(m);d[str(q)]['detail']=h['rawDeepLProposal'];assert reject(d);neg.append({'id':q,'field':'detail','case':'enable genuine raw selector proposal','result':'rejected by formal full-field hold guard'})
write(O/'class_routes-review-semantics.json',{'result':'PASS','independentSourceBoundChecks':checks,'orderedChecks':[{'id':q,'field':f,'terms':n} for q,f,n in ordered],'negativeControls':neg,'count':len(neg),'scope':'Supplement to actual full English/Myanmar reread; no native or live claims.'})
print(json.dumps({'result':'PASS','independentSourceBoundChecks':len(checks),'realOrderReversals':len(ordered),'negativeControls':len(neg),'receiptSHA256':sha(O/'class_routes-review-semantics.json')}))
