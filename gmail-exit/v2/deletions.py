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

import json,collections,csv,re
from xml.sax.saxutils import quoteattr
rows=json.load(open('inventory.json')); M=json.load(open('messages_v2.json'))
AN={k: _ACCT_EMAILS[v] for k, v in _load_senders()['account_prefix'].items()}
byk=collections.defaultdict(list)
for m in M:
    L=(m.get('l') or '').split()
    if 'SPAM' in L or 'TRASH' in L: continue
    byk[(AN[m['a']],m['addr'])].append(m)
T2='2024/12/16'; T7='2019/12/16'; T3m='2026/09/16'; T10='2016/12/16'
POL={ # category: (cutoff or None=all, rec, why, personal_info)
'Retail and brand promos':(None,'delete','Store promotions. Short-lived by nature; never worth archiving.','no'),
'Other promos and newsletters':(None,'delete','Newsletters and bulk promotions. Short-lived; never worth archiving.','no'),
'Professional newsletters (pharmacy and medical)':(None,'delete','Bulk pharmacy and medical newsletters. The content is online if ever needed.','no'),
'Bank promos':(None,'delete','Bank and card marketing (the account alerts are a separate batch).','no'),
'Gaming promos':(None,'delete','Game marketing.','no'),
'Shopping promos':(None,'delete','Store marketing.','no'),
'Utilities, promos':(None,'delete','Utility marketing.','no'),
'Spam folder':(None,'delete','Senders whose mail mostly landed in Spam.','no'),
'Social and dating':(None,'delete','2008-2010 social and dating notifications. Dead accounts; holds personal details.','yes'),
'Bank and card alerts':(T2,'delete','Balance, transaction and statement alerts older than 2 years. They show balances, card endings and spending; the bank keeps the real statements.','yes'),
'Utilities, phone and internet':(T2,'delete','Bills and usage notices older than 2 years. They carry account details and addresses; the provider keeps billing history.','yes'),
'Shopping orders and shipping':(T2,'delete','Order, shipping and delivery notices older than 2 years. Shipping notices are short-lived and include your home address; order history lives on each store site.','yes'),
'Gaming accounts':(T2,'delete','Game account notices older than 2 years (many for games that shut down). Short-lived.','some'),
'Account security and sign-in':(T3m,'delete','Sign-in alerts, codes and password notices older than 3 months. Short-lived and sensitive.','yes'),
'Travel':(T2,'delete','Trip receipts and booking mail older than 2 years. The trips are over.','yes'),
'Bills, loans and taxes':(T7,'delete','Bills, loan and tax-filing notices older than 7 years (past the usual 7-year record window). Carries account and loan details.','yes'),
'Medical and pharmacy':(T7,'delete','Medical portal and supplier mail older than 7 years. Carries health details; your providers keep the records.','yes'),
'Insurance':(T7,'delete','Insurance notices older than 7 years, for policies long renewed. Carries policy details.','yes'),
'Old school (ULM and pharmacy school)':(None,'delete','2008-2011 school lists, class notices and grades. Finished and holds personal details (grades, schedules).','yes'),
'Old work':(None,'delete','Old employer mail (HR paperwork, schedules, trainings). Finished; HR mail holds personal details.','yes'),
'Job search':(None,'delete','Old job applications and job alerts. Finished; applications hold personal details.','yes'),
'Misc sign-up sites':('INACTIVE','delete','Mail from sign-up sites that stopped writing more than 2 years ago.','some'),
'Account notices (sign-up sites)':(T2,'delete','Account notices older than 2 years from sites you signed up for.','some'),
'People-search opt-out mail':(None,'keep','Opt-out confirmations from people-search sites. They include your home address, but they are proof of opt-out; keep them until the re-check in 2027, then delete.','yes'),
'People (personal addresses)':(T10,'archive','Personal mail from people, older than 10 years. Some may have lasting personal value, so archive the ones you care about first.','yes'),
'Personal and business correspondence':(T10,'archive','One-to-one business and personal threads older than 10 years (agents, stores, contractors). Archive anything you want, then delete.','some'),
}
batches=[]
for acct in AN.values():
    for cat,(cut,rec,why,pi) in POL.items():
        snd=[r for r in rows if r['account']==acct and r['category']==cat]
        if cut=='INACTIVE': snd=[r for r in snd if r['still_sending']=='no']
        items=[]
        for r in snd:
            ms=byk[(acct,r['raw_address'])]
            if cut and cut!='INACTIVE':
                c=cut.replace('/','-'); ms=[m for m in ms if (m['d'] or '')[:10]<c]
            if ms: items.append((r,ms))
        if not items: continue
        items.sort(key=lambda x:-len(x[1]))
        # chunk by query length
        chunks=[];cur=[]
        for it in items:
            q=it[0]['search'][5:]
            if cur and (len(' OR '.join(x[0]['search'][5:] for x in cur+[it]))>700 or len(cur)>=20): chunks.append(cur);cur=[]
            cur.append(it)
        if cur: chunks.append(cur)
        for i,ch in enumerate(chunks):
            terms=sorted(set(x[0]['search'][5:] for x in ch))
            q='from:('+' OR '.join(terms)+')' if len(terms)>1 else 'from:'+terms[0]
            if cut and cut!='INACTIVE': q+=' before:'+cut
            allm=[m for x in ch for m in x[1]]; ds=sorted((m['d'] or '')[:10] for m in allm)
            batches.append(dict(account=acct,category=cat,part=i+1,parts=len(chunks),senders=len(ch),count_scan=len(allm),first=ds[0],last=ds[-1],
              search=q,recommendation=rec,why=why,personal_info=pi,
              sender_list=' ; '.join('%s <%s> (%d)'%(x[0]['sender'][:30],x[0]['address'],len(x[1])) for x in ch),
              samples=[(m['d'][:10],m.get('s') or '') for m in sorted(allm,key=lambda m:m['d'] or '',reverse=True)[:12]],
              raw_terms=terms))
# spam/trash sample batches
for a,acct in AN.items():
    for lab,q in (('SPAM','in:spam'),('TRASH','in:trash')):
        ms=[m for m in M if m['a']==a and lab in (m.get('l') or '').split()]
        if ms:
            ds=sorted((m['d'] or '')[:10] for m in ms)
            batches.append(dict(account=acct,category=('Spam folder (all)' if lab=='SPAM' else 'Trash folder (all)'),part=1,parts=1,senders=len(set(m['addr'] for m in ms)),count_scan=len(ms),first=ds[0],last=ds[-1],search=q,recommendation='delete',why='Already in %s; Gmail empties it on its own after 30 days. Deleting now just clears it sooner. Sample check only.'%lab.title(),personal_info='unknown',sender_list='',samples=[(m['d'][:10],m.get('s') or '') for m in sorted(ms,key=lambda m:m['d'] or '',reverse=True)[:12]],raw_terms=[]))
for i,b in enumerate(batches): b['id']='X%02d'%(i+1)
json.dump(batches,open('batches.json','w'))
print(len(batches), sum(b['count_scan'] for b in batches), collections.Counter(b['recommendation'] for b in batches))
print('maxlen',max(len(b['search']) for b in batches))
for b in sorted(batches,key=lambda b:-b['count_scan'])[:8]: print(b['id'],b['account'][:3],b['category'],b['part'],b['count_scan'],b['recommendation'])
