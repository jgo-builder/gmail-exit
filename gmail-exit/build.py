import csv,json,sys,collections,re
sys.path.insert(0,'.'); from buckets import B,OVR
FREE={'gmail.com','yahoo.com','aol.com','hotmail.com','icloud.com','charter.net','att.net','gmx.de','outlook.com'}
msgs=list(csv.DictReader(open('messages.csv')))
sent=[r for r in msgs if r['sent']=='1']
sent_addrs=set(t for r in sent for t in r['to'].split(';') if t)
sent_doms=set(a.split('@')[-1] for a in sent_addrs)
def base(d): p=d.split('.'); return '.'.join(p[-2:])
sent_base=set(base(d) for d in sent_doms if d not in FREE)
LU={}
for r in csv.DictReader(open('list_unsub.csv')): LU[r['id']]=r
S=list(csv.DictReader(open('senders_all.csv')))
# map addr->lastid per account for LU (LU checked on lastid)
out=[]
for d in S:
    n=int(d['count']); a=d['addr']
    if n<2: continue
    b=OVR.get((d['account'],a)) or B[a]
    dom=d['domain']
    replied = a in sent_addrs or (dom not in FREE and dom in sent_doms and not re.search(r'no-?reply|donotreply|do-not-reply|notification|mailer|news|info|support', a))
    lu=LU.get(d['lastid'])
    lus='not checked' if not lu else ('yes, one-click' if lu['oneclick']=='1' else ('yes' if lu['lu']=='1' else 'no'))
    out.append(dict(account=d['account'],sender=d['name'],address=a,domain=dom,count=n,last=d['last'],opened=int(d['opened']),
        replied='yes' if replied else 'no',list_unsub=lus,bucket=b[0],archive='yes' if b[1] else 'no',note=b[2]))
out.sort(key=lambda r:(r['account'],r['bucket'],-r['count']))
with open('senders_final.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(out[0].keys()));w.writeheader();w.writerows(out)
c=collections.Counter((r['account'],r['bucket']) for r in out); print(sorted(c.items()))
print('archive',collections.Counter(r['account'] for r in out if r['archive']=='yes'))
print('replied',[(r['account'][:3],r['address']) for r in out if r['replied']=='yes'])
json.dump(out,open('senders_final.json','w'))
