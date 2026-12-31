import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def _load_senders():
    """Private sender lists live in senders.json next to this file (gitignored). See senders.example.json."""
    import json as _json
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as fh:
                return _json.load(fh)
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')

import json,collections
rows=json.load(open('senders_final.json'))
_SENDERS = _load_senders()
TRASH = set(_SENDERS['trash_senders'])
EXTRA_TRASH = list(_SENDERS.get('extra_trash_senders', []))
acc={}
for a in _SENDERS['account_labels']:
    j=[r for r in rows if r['account']==a and r['bucket']=='Junk']
    t=sorted({r['address'] for r in j if r['address'] in TRASH}); s=sorted({r['address'] for r in j if r['address'] not in TRASH})
    acc[a]=dict(trash=t,skip=s)
for a in acc: print(a,len(acc[a]['trash']),len(acc[a]['skip']))
def q(lst): return 'from:(' + ' OR '.join(lst) + ')'
def chunks(lst,n=12): return [lst[i:i+n] for i in range(0,len(lst),n)]
strings={}
for a,v in acc.items():
    strings[a]={'trash':[q(c) for c in chunks(v['trash'])],'skip':[q(c) for c in chunks(v['skip'])]}
alltrash=sorted(set(acc[_SENDERS['account_labels'][0]]['trash'])|set(acc[_SENDERS['account_labels'][1]]['trash'])|set(EXTRA_TRASH))
allskip=sorted(set(acc[_SENDERS['account_labels'][0]]['skip'])|set(acc[_SENDERS['account_labels'][1]]['skip']))
strings['combined']={'trash':[q(c) for c in chunks(alltrash)],'skip':[q(c) for c in chunks(allskip)]}
json.dump(strings,open('filter_strings.json','w'),indent=1)
from xml.sax.saxutils import quoteattr
def entry(frm,trash):
    props=[('from',frm)]
    props+= [('shouldTrash','true')] if trash else [('shouldArchive','true'),('shouldMarkAsRead','true')]
    props+=[('sizeOperator','s_sl'),('sizeUnit','s_smb')]
    return "<entry><category term='filter'></category><title>Mail Filter</title><content></content>"+''.join(f"<apps:property name='{k}' value={quoteattr(v)}/>" for k,v in props)+"</entry>"
def feed(tr,sk):
    es=[entry(' OR '.join(c),True) for c in chunks(tr)]+[entry(' OR '.join(c),False) for c in chunks(sk)]
    return "<?xml version='1.0' encoding='UTF-8'?><feed xmlns='http://www.w3.org/2005/Atom' xmlns:apps='http://schemas.google.com/apps/2006'><title>Mail Filters</title>\n"+'\n'.join(es)+"\n</feed>\n"
open('mailFilters.xml','w').write(feed(alltrash,allskip))
for a,v in acc.items(): open(f'mailFilters-{a}.xml','w').write(feed(v['trash'],v['skip']))
print(json.dumps(strings,indent=1))
