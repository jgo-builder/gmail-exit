
import os, json,collections,csv,re,email.utils
from cats import classify, PROMO_ADDR
out=json.load(open('inv_stage.json'))
M=json.load(open('messages_v2.json'))
S=[json.loads(l) for l in open('raw_sent.jsonl') if l.strip()]
def _load_senders():
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            return json.load(open(p, encoding='utf-8'))
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')
AN=dict(_load_senders()['account_prefix'])
sent_to=collections.defaultdict(set); sent_thr=collections.defaultdict(set); sent_n=collections.Counter()
for s in S:
    a=AN[s['a']]
    for n,ad in email.utils.getaddresses([s.get('to') or '']):
        ad=ad.lower().strip()
        if ad: sent_to[a].add(ad); sent_n[(a,ad)]+=1
    sent_thr[a].add(s.get('t'))
thr=collections.defaultdict(set)
for r in M: thr[(AN[r['a']],r['addr'])].add(r.get('t'))
def mask(s):
    s=s or ''
    if re.search(r'\b\d{4}-\d{2}-\d{2}\b',s): return ''.join(p if re.fullmatch(r'\d{4}-\d{2}-\d{2}',p) else mask(p) for p in re.split(r'(\b\d{4}-\d{2}-\d{2}\b)',s))
    if re.search(r'\bcode\b|passcode|pin\b|otp',s,re.I): s=re.sub(r'\b\d{4,8}\b','••••',s)
    def m(mo):
        dg=re.sub(r'\D','',mo.group(0))
        return '•••'+dg[-4:] if len(dg)>=5 else mo.group(0)
    return re.sub(r'\d[\d\-\s().]{3,}\d|\d{5,}',m,s)
GAME2=r'(riftgame|digitalriver|endofnations|pathofexile|bioware|swtor|nasl\.tv|citystateentertainment|gamesurge|playonline|quakelive|idsoftware|innovyx|jinx\.com|fraps|beepa|curse|camelot)'
BILL2=r'(mycheckfree|customercenter\.net|ecsi\.net|intuit|turbotax|cingular|privateinternetaccess|godaddy|customsec|sedonaoffice|emmloans|ptitleinc|lpl\.com|selectquote)'
TRAV=r'(globalnotifications|booking\.com|delta\.com|valueplace|marriott|hilton|expedia|hotels\.com|airbnb|southwest|united\.com)'
LIC=r'(pmpaware|otech\.com|nabp|pearson\.com|cardiopartners|ceimpact|tcgrx|labppmp)'
ORDERW=re.compile(r'order|ship|receipt|confirm|payment|invoice|delivery|purchase|refund|return',re.I)
PROMOW=re.compile(r'sale|% ?off|\boff\b|deal|free shipping|newsletter|webinar|save|offer|promo|new arrivals|exclusive|limited|last chance|hurry|insider|introducing',re.I)
KEEPCATS={'Bank and card alerts','Shopping orders and shipping','Gaming accounts','Utilities, phone and internet','Government','Insurance','Medical and pharmacy','Account security and sign-in','Bills, loans and taxes','Travel','Professional licenses and CE'}
HIGH={'Bank and card alerts','Government','Insurance','Utilities, phone and internet','Medical and pharmacy','Account security and sign-in','Bills, loans and taxes','Professional licenses and CE'}
rows=[]
for d in out:
    subj=d['sample_subjects']; s=(d['address']+' '+d['sender']).lower()
    c,b=classify(d['address'],d['sender'],d['top_category'],d['spam'],d['count'])
    if not c:
        if re.search(GAME2,s): c,b='Gaming accounts','Keep'
        elif re.search(BILL2,s): c,b='Bills, loans and taxes','Keep'
        elif re.search(TRAV,s): c,b='Travel','Keep'
        elif re.search(LIC,s): c,b='Professional licenses and CE','Keep'
        elif d['address'].split('@')[-1].startswith('txt.voice.google'): c,b='Freemail person','Decide'
        elif len(re.findall(r'(^|\|\| )(re|fw|fwd):',subj,re.I))>=1 and not PROMOW.search(subj): c,b='Personal and business correspondence','Decide'
        elif ORDERW.search(subj): c,b='Shopping orders and shipping','Keep'
        elif PROMOW.search(subj): c,b='Other promos and newsletters','Junk'
        else: c,b='Misc sign-up sites','Decide'
    if d['src']=='v1':
        b=d['bucket']
        if b=='Junk' and c not in('Retail and brand promos','Other promos and newsletters','Professional newsletters (pharmacy and medical)','Social and dating','Bank promos','Gaming promos','Shopping promos','Utilities, promos','Spam folder'): c='Other promos and newsletters'
        if b=='Keep' and c in('Misc sign-up sites','Other promos and newsletters','Retail and brand promos','Personal and business correspondence','People (personal addresses)','Freemail person','Old work','Old school','Professional newsletters (pharmacy and medical)'): c='Account notices (sign-up sites)'
        if b=='Decide' and c in KEEPCATS: c='Misc sign-up sites'
    if c=='Freemail person': c='People (personal addresses)'
    a=d['account']; ad=d['address']
    replied = ad in sent_to[a] or bool(thr[(a,ad)] & sent_thr[a])
    last=d['last']; active = last>='2024-12-16'
    # recommendation
    if b=='Junk': rec='junk'; why='Promotional or bulk mail' + (', never opened' if d['opened']==0 else '') + '.'
    elif b=='Keep':
        if active: rec='keep'; why='Account-linked and still sending; change the login email to iCloud.'
        else: rec='ignore'; why='No mail since %s, so the account looks inactive; migrate only if you still use it.'%last[:4]
    else:
        if c=='People (personal addresses)':
            if _load_senders().get('family_name_hint','\0') in ad or active: rec='keep'; why='A person you still hear from; give them your iCloud address.'
            else: rec='ignore'; why='Personal mail, last in %s; nothing to migrate.'%last[:4]
        elif c in('Old school','Old work','Job search','Personal and business correspondence','Own address','Misc sign-up sites'):
            rec='keep' if (active and c=='Misc sign-up sites') else 'ignore'; why=('Still sending; looks like an account you signed up for.' if rec=='keep' else 'Old, finished correspondence (last %s); nothing to migrate.'%last[:4])
        elif c=='People-search opt-out mail': rec='ignore'; why='Opt-out confirmations; no account to migrate. Keep recent ones as proof, then delete.'
        else: rec='ignore'; why='Unclear and inactive.'
    if c in HIGH and b=='Keep': pr='High' if active else 'Low (inactive)'
    elif b=='Keep': pr='Medium' if active else 'Low (inactive)'
    else: pr=''
    digits=re.search(r'\d{7,}',ad.split('@')[0])
    search=('from:'+ad.split('@')[-1]) if digits else 'from:'+ad
    rows.append(dict(account=a+'@gmail.com',sender=mask(d['sender']),address=mask(ad),domain=d['domain'],count=d['count'],first_date=d['first'],last_date=last,
      opened='yes (%d of %d)'%(d['opened'],d['count']) if d['opened'] else 'no (0 of %d)'%d['count'],
      replied='yes' if replied else 'no', sent_to_count=sent_n[(a,ad)], top_gmail_category=d['top_category'], in_spam=d['spam'], in_trash=d['trash'],
      bucket={'Keep':'keep-and-migrate','Junk':'junk','Decide':'decide'}[b], category=c, migrate_priority=pr, recommendation=rec, reason=why,
      note=mask(d['note'] if d['src']=='v1' else ''), still_sending='yes' if active else 'no', search=mask(search) if digits else search,
      last_subject=mask(d['last_subject']), sample_subjects=mask(d['sample_subjects']), raw_address=ad))
json.dump(rows,open('inventory.json','w'))
f=[k for k in rows[0] if k!='raw_address']
with open('senders_inventory.csv','w',newline='') as fh:
    w=csv.DictWriter(fh,fieldnames=f,extrasaction='ignore'); w.writeheader(); w.writerows(rows)
C=collections.Counter((r['account'][:3],r['bucket']) for r in rows); print(sorted(C.items()))
print(collections.Counter(r['category'] for r in rows).most_common())
print('replied',collections.Counter((r['account'][:3],r['replied']) for r in rows))
print('rec',collections.Counter(r['recommendation'] for r in rows))
print('active junk',sum(r['bucket']=='junk' and r['still_sending']=='yes' for r in rows))
for r in rows:
    if r['category']=='Misc sign-up sites' and r['count']>=3: print(' misc',r['account'][:3],r['count'],r['address'],'|',r['last_subject'][:40])
