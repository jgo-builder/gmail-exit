import os, json,glob,csv,re,collections,email.utils
def _load_senders():
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            return json.load(open(p, encoding='utf-8'))
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')
_PREFIX = _load_senders()['account_prefix']
rows=[];seen=set()
for f in sorted(glob.glob('raw/*.json')):
    lab=f.split('/')[-1][:-5]; acct=_PREFIX['account-a'] if lab.startswith('account-a') else _PREFIX['account-b']
    sent='sent' in lab
    for m in json.load(open(f)).get('messages',[]):
        k=(acct,m['id'])
        if k in seen: continue
        seen.add(k)
        name,addr=email.utils.parseaddr(m.get('from',''))
        tos=[a for n,a in email.utils.getaddresses([m.get('to','')])]
        rows.append(dict(account=acct,src=lab,sent=int(sent),id=m['id'],date=m['date'],from_name=name,from_addr=addr.lower(),
            to=';'.join(tos).lower(),subject=m.get('subject',''),labels=' '.join(m.get('labelIds',[]))))
with open('messages.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
c=collections.Counter((r['account'],r['sent'],r['src'].split('_')[1] if not r['sent'] else 'sent') for r in rows)
for k,v in sorted(c.items()): print(k,v)
