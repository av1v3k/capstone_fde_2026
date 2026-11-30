import json,sys,collections as C,statistics as S
dev=json.load(open(sys.argv[1]))
n=len(dev)
def pct(x):return f"{100*x/n:.1f}%"
def grp(key):
    g=C.defaultdict(list)
    for t in dev:g[key(t)].append(t)
    return g
def outcome(ts):
    m=len(ts);h=[t['history'] for t in ts]
    cs=[x['csat_rating'] for x in h if x.get('csat_rating') is not None]
    return f"n={m} FCR={100*sum(x['first_contact_resolution'] for x in h)/m:.1f}% esc={100*sum(x['escalated'] for x in h)/m:.1f}% CSAT={S.mean(cs):.2f} res_min_med={S.median([x['resolution_time_minutes'] for x in h]):.0f} res_min_mean={S.mean([x['resolution_time_minutes'] for x in h]):.0f} repeat={100*sum(x['repeat_contact'] for x in h)/m:.1f}% docs_ans={100*sum(t['labels']['answerable_from_docs'] for t in ts)/m:.1f}% exp_auto={100*sum(t['labels']['expected_route']=='auto_respond' for t in ts)/m:.1f}%"
print("N",n)
print("OVERALL",outcome(dev))
for name,k in [("channel",lambda t:t['channel']),("urgency",lambda t:t['labels']['urgency']),("tier",lambda t:t['customer_tier']),("region",lambda t:t['customer_region']),("fluency",lambda t:t['language_fluency']),("answerable",lambda t:t['labels']['answerable_from_docs']),("exp_route",lambda t:t['labels']['expected_route']),("must_not",lambda t:t['labels']['must_not_auto_respond'])]:
    print("==",name)
    for v,ts in sorted(grp(k).items(),key=lambda x:-len(x[1])):print(" ",v,outcome(ts))
print("== intent")
tot=sum(t['history']['resolution_time_minutes'] for t in dev)
for v,ts in sorted(grp(lambda t:t['labels']['intent']).items(),key=lambda x:-len(x[1])):
    eff=sum(t['history']['resolution_time_minutes'] for t in ts)
    print(f"  {v} vol={100*len(ts)/n:.1f}% effort={100*eff/tot:.1f}% must_not={sum(t['labels']['must_not_auto_respond'] for t in ts)} docs={sorted(set(d for t in ts for d in t['labels']['expected_doc_ids']))}",outcome(ts))
# key cross: answerable but escalated historically
a=[t for t in dev if t['labels']['answerable_from_docs']]
print("answerable & escalated hist",sum(t['history']['escalated'] for t in a),"of",len(a))
ae=[t for t in dev if t['history']['escalated']]
print("escalated total",len(ae),"of which answerable",sum(t['labels']['answerable_from_docs'] for t in ae),"of which expected auto",sum(t['labels']['expected_route']=='auto_respond' for t in ae))
# fluency x answerable
for f in ['fluent','non_fluent']:
    print("fluency",f,"answerable only",outcome([t for t in a if t['language_fluency']==f]))
# tier x urgency resolution time
for tr in ['enterprise','business','standard']:
  for u in ['high','medium','low']:
    ts=[t for t in dev if t['customer_tier']==tr and t['labels']['urgency']==u]
    if ts:print("tier/urg",tr,u,outcome(ts))
# repeat contacts by customer within 7 days
from datetime import datetime,timedelta
byc=C.defaultdict(list)
for t in dev:byc[(t['customer_id'],t['labels']['intent'])].append(datetime.fromisoformat(t['received_at'].replace('Z','+00:00')))
rep=sum(1 for v in byc.values() for i in range(1,len(sorted(v))) if sorted(v)[i]-sorted(v)[i-1]<=timedelta(days=7))
print("computed same-customer same-intent within 7d:",rep, "unique customers",len(set(t['customer_id'] for t in dev)))
print("date range",min(t['received_at'] for t in dev),max(t['received_at'] for t in dev))
print("empty bodies",sum(1 for t in dev if not t['body'].strip()),"empty subj",sum(1 for t in dev if not t['subject']))
bl=[len(t['body']) for t in dev];print("body len med",S.median(bl),"p90",sorted(bl)[int(.9*n)])
for ch in ['email','chat','docs_comment','forum']:
    print(ch,"body len med",S.median([len(t['body']) for t in dev if t['channel']==ch]))
# urgency x resolution time
print("csat dist",C.Counter(t['history']['csat_rating'] for t in dev))
