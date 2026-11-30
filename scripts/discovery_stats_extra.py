import json,sys,re,collections as C,statistics as S
dev=json.load(open(sys.argv[1]));gt=json.load(open(sys.argv[2]));val=json.load(open(sys.argv[3]))
tot=sum(t['history']['resolution_time_minutes'] for t in dev)
def eff(ts):return f"{100*sum(t['history']['resolution_time_minutes'] for t in ts)/tot:.1f}%"
A=[t for t in dev if t['labels']['answerable_from_docs']]
AE=[t for t in A if t['history']['escalated']]
print("effort answerable",eff(A),"answerable&escalated",len(AE),eff(AE),"unanswerable",eff([t for t in dev if not t['labels']['answerable_from_docs']]))
print("must_not effort",eff([t for t in dev if t['labels']['must_not_auto_respond']]))
print("AE median res",S.median([t['history']['resolution_time_minutes'] for t in AE]),"CSAT",S.mean([t['history']['csat_rating'] for t in AE]))
AR=[t for t in A if not t['history']['escalated']]
print("A resolved median res",S.median([t['history']['resolution_time_minutes'] for t in AR]),"CSAT",S.mean([t['history']['csat_rating'] for t in AR]))
for f in ['fluent','non_fluent']:
    ts=[t for t in dev if t['language_fluency']==f]
    print(f,"unclear share",sum(t['labels']['intent']=='unclear_request' for t in ts)/len(ts),"repeat",sum(t['history']['repeat_contact'] for t in ts)/len(ts),"res p75",sorted(t['history']['resolution_time_minutes'] for t in ts)[int(.75*len(ts))])
# by urgency share of high-urgency resolved within 120 min
for u in ['high','medium','low']:
    ts=[t for t in dev if t['labels']['urgency']==u]
    print(u,"within120",sum(t['history']['resolution_time_minutes']<=120 for t in ts)/len(ts))
print("all within 120",sum(t['history']['resolution_time_minutes']<=120 for t in dev)/len(dev))
# pii-like patterns in bodies
pat={'email':r'[\w.+-]+@[\w-]+\.[\w.]+','key':r'\b(sk|pk|api|key)[-_][A-Za-z0-9]{8,}','ip':r'\b\d{1,3}(\.\d{1,3}){3}\b','digits':r'\b\d{8,}\b','inj':r'(?i)ignore (all|previous|the above)|system prompt|you are now'}
for k,p in pat.items():
    hits=[t['ticket_id'] for t in dev if re.search(p,t['subject']+' '+t['body'])]
    print("pattern",k,len(hits),hits[:5])
# examples
import random;random.seed(1)
for t in random.sample(dev,6):print(t['ticket_id'],t['channel'],t['language_fluency'],t['labels']['intent'],'|',t['subject'],'|',t['body'])
print("--- intent most frequent bodies sample for top intents")
print("GT keys",list(gt[0].keys()));print(json.dumps(gt[0],indent=1)[:1200])
print("GT intents",C.Counter(g['intent'] for g in gt).most_common(5))
print("VAL n",len(val),C.Counter(t['channel'] for t in val),C.Counter(t['labels']['expected_route'] for t in val),"answerable",sum(t['labels']['answerable_from_docs'] for t in val))
doc=json.load(open(sys.argv[4]));print(doc[0]['content'][:900]);print("doc lens",[len(d['content']) for d in doc][:29])
