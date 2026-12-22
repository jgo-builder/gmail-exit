import os
import sys as _sys
_sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def _load_senders():
    """Private sender lists and account addresses live in senders.json (gitignored). See senders.example.json."""
    import json as _json
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as fh:
                return _json.load(fh)
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')
_ACCT_EMAILS = _load_senders()['account_emails']

import json,re,collections
from xml.sax.saxutils import quoteattr
rows=json.load(open('inventory.json'))
lu={}
import csv,email.utils
for r in csv.DictReader(open('../list_unsub.csv')):
    lu[email.utils.parseaddr(r['frm'].strip())[1].lower()]=(r['lu']=='1', r['oneclick']=='1')
for r in json.load(open('list_unsub_v2.json')): lu[r['addr']]=(r.get('lu')==1, r.get('oneclick')==1)
# optional export of the filters you already have in account A (Gmail > Settings > Filters > Export)
dtxt=open('../existing_filters.json').read().lower() if os.path.exists('../existing_filters.json') else ''
REPUTABLE=re.compile(r'(etsy|capitalone|google|patreon|wolterskluwer|theupsstore|newegg|samsclub|xbox|blizzard|battle\.net|ridgid|nfl\.com|ring\.com|citi|aa\.com|grok\.com|claude|tradingview|toyota|reyrey|fieldsupply|techguy|shopifyemail|moviesanywhere|leviton|sparrows|strength\.club|tripmasters|totaram|zizzle|ebay|chrono24|sermo|ajmc|entergy|ssa\.gov|cabelas|midwayusa|brownells)')
out={}
recs=[]
for acct in (_ACCT_EMAILS[k] for k in _load_senders()['account_labels']):
    js=[r for r in rows if r['account']==acct and r['bucket']=='junk' and r['last_date']>='2023-01-01']
    trash=[];skip=[]
    for r in js:
        ad=r['raw_address']; term=r['search'][5:]
        covered = acct == _ACCT_EMAILS[_load_senders()['account_prefix']['account-a']] and ad in dtxt
        has_lu,oc=lu.get(ad,(None,None))
        rep=bool(REPUTABLE.search(ad))
        never = r['opened'].startswith('no')
        action='trash' if (never or not rep) else 'skip'
        unsub = 'yes (reputable, real List-Unsubscribe header%s)'%(', one-click' if oc else '') if (rep and has_lu) else ('no: header not checked' if (rep and has_lu is None) else ('no: no header' if rep else 'no: unknown/shady sender, filter or block instead'))
        recs.append(dict(account=acct,sender=r['sender'],address=r['address'],count=r['count'],last=r['last_date'],opened=r['opened'],filter_action=('already covered by your existing trash filter' if covered else ('Delete it (trash)' if action=='trash' else 'Skip inbox + mark read')),unsubscribe=unsub,category=r['category']))
        if covered: continue
        (trash if action=='trash' else skip).append(term)
    out[acct]={'trash':trash,'skip':skip}
def chunks(L,n=700):
    res=[];cur=[]
    for t in sorted(set(L)):
        if cur and len(' OR '.join(cur+[t]))>n: res.append(cur);cur=[]
        cur.append(t)
    if cur: res.append(cur)
    return res
strings={}
def entry(terms,trash):
    props=["<apps:property name='from' value=%s/>"%quoteattr(' OR '.join(terms))]
    if trash: props.append("<apps:property name='shouldTrash' value='true'/>")
    else: props+=["<apps:property name='shouldArchive' value='true'/>","<apps:property name='shouldMarkAsRead' value='true'/>"]
    props.append("<apps:property name='sizeOperator' value='s_sl'/><apps:property name='sizeUnit' value='s_smb'/>")
    return "<entry><category term='filter'></category><title>Mail Filter</title><content></content>"+''.join(props)+"</entry>"
HEAD="<?xml version='1.0' encoding='UTF-8'?><feed xmlns='http://www.w3.org/2005/Atom' xmlns:apps='http://schemas.google.com/apps/2006'><title>Mail Filters</title>"
allents=[]
for acct,d in out.items():
    ents=[];strings[acct]={'trash':[],'skip':[]}
    for k in('trash','skip'):
        for ch in chunks(d[k]):
            strings[acct][k].append('from:('+' OR '.join(ch)+')'); ents.append(entry(ch,k=='trash'))
    allents+=ents
    open('mailFilters-%s.xml'%acct.split('@')[0],'w').write(HEAD+'\n'+'\n'.join(ents)+'\n</feed>\n')
open('mailFilters-combined.xml','w').write(HEAD+'\n'+'\n'.join(allents)+'\n</feed>\n')
json.dump(strings,open('filter_strings.json','w'),indent=1)
with open('filter_recommendations.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=list(recs[0])); w.writeheader(); w.writerows(recs)
json.dump(recs,open('filter_recs.json','w'))
import xml.dom.minidom
for f in tuple('mailFilters-%s.xml' % _ACCT_EMAILS[k].split('@')[0] for k in _load_senders()['account_labels']) + ('mailFilters-combined.xml',): xml.dom.minidom.parse(f)
print({a:{k:len(v) for k,v in d.items()} for a,d in out.items()}, {a:{k:len(v) for k,v in d.items()} for a,d in strings.items()})
print(collections.Counter((r['account'][:3],r['filter_action']) for r in recs))
print('unsub yes',sum(r['unsubscribe'].startswith('yes') for r in recs))
