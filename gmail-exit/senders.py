import csv,collections
R=[r for r in csv.DictReader(open('messages.csv')) if r['sent']=='0']
g=collections.defaultdict(list)
for r in R: g[(r['account'],r['from_addr'])].append(r)
out=[]
for (a,addr),ms in g.items():
    ms.sort(key=lambda r:r['date'])
    cats=collections.Counter(l for r in ms for l in r['labels'].split() if l.startswith('CATEGORY_') or l in('SPAM','TRASH'))
    out.append(dict(account=a,addr=addr,domain=addr.split('@')[-1],name=ms[-1]['from_name'],count=len(ms),
      opened=sum('UNREAD' not in r['labels'].split() for r in ms),last=ms[-1]['date'][:10],
      cat=','.join(k.replace('CATEGORY_','')[:4] for k,_ in cats.most_common(2)),subj=ms[-1]['subject'][:60],lastid=ms[-1]['id']))
out.sort(key=lambda d:(d['account'],-d['count']))
with open('senders_all.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(out[0].keys()));w.writeheader();w.writerows(out)
import sys
for d in out:
    if d['count']>=2: print(d['account'][:3],d['count'],d['opened'],d['last'],d['addr'],'|',d['name'][:25],'|',d['cat'],'|',d['subj'][:45])
print('recurring',collections.Counter(d['account'] for d in out if d['count']>=2), 'singles',collections.Counter(d['account'] for d in out if d['count']<2))
