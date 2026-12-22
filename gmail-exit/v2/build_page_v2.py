import os  # WORKSPACE
WS = os.environ.get('WORKSPACE', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).rstrip('/')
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

import json,csv,re,os,shutil,collections,datetime
from PIL import Image, ImageDraw, ImageFont
V2=WS+'/gmail-exit/v2'; P=WS+'/gmail-exit/decisions_archive_senders'
stamp=datetime.datetime.now().strftime('%Y%m%d_%H%M')
bk=f'{P}/backup_{stamp}'
if not any(d.startswith('backup_') for d in os.listdir(P)):
    os.makedirs(bk); 
    for f in ('items.json','decisions.json','outbox.log','README.md','server.py','start_8819.sh'): 
        if os.path.exists(f'{P}/{f}'): shutil.copy2(f'{P}/{f}',bk)
    shutil.copytree(f'{P}/img',f'{bk}/img')
data=json.load(open(sorted([f'{P}/{d}/items.json' for d in os.listdir(P) if d.startswith('backup_')])[0]))  # always build from the first saved backup
old=[it for it in data['items'] if re.match(r'^[AD]\d\d$',it['id'])]
onpage=set((it.get('table') or {}).get('Address','').lower() for it in old)
rows=json.load(open(f'{V2}/inventory.json')); batches=json.load(open(f'{V2}/batches.json'))
def mask(s):
    s=s or ''
    if re.search(r'\b\d{4}-\d{2}-\d{2}\b',s): return ''.join(p if re.fullmatch(r'\d{4}-\d{2}-\d{2}',p) else mask(p) for p in re.split(r'(\b\d{4}-\d{2}-\d{2}\b)',s))
    if re.search(r'\bcode\b|passcode|\bpin\b|otp',s,re.I): s=re.sub(r'\b\d{4,8}\b','\u2022\u2022\u2022\u2022',s)
    def m(mo):
        dg=re.sub(r'\D','',mo.group(0)); return '\u2022\u2022\u2022'+dg[-4:] if len(dg)>=5 else mo.group(0)
    s=re.sub(r'\d[\d\-\s().]{3,}\d|\d{5,}',m,s)
    s=re.sub(r'\b(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])[A-Z0-9]{9,}\b','[ref hidden]',s)
    return s
def clean(s): return re.sub(r'\s+',' ',re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]','',s or '')).strip()
F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(sz,b=False): return ImageFont.truetype(FB if b else F,sz)
def wrap(dr,t,f,w):
    out=[];cur=''
    for x in t.split():
        y=(cur+' '+x).strip()
        if dr.textlength(y,font=f)<=w: cur=y
        else:
            if cur: out.append(cur)
            cur=x
    if cur: out.append(cur)
    return out or ['']
def render(path,head,sub,rows,accent,footer,lw=130):
    W=780;pad=22;tmp=ImageDraw.Draw(Image.new('RGB',(W,10)))
    fh=font(24,True);fs=font(18);fm=font(16);fr=font(19)
    blocks=[(d,wrap(tmp,clean(mask(s)),fr,W-2*pad-lw)[:3]) for d,s in rows]
    hl=wrap(tmp,head,fh,W-2*pad)
    H=pad+len(hl)*32+len(wrap(tmp,sub,fm,W-2*pad))*22+8+8+sum(len(b[1])*26+12 for b in blocks)+pad+26
    im=Image.new('RGB',(W,H),'white');dr=ImageDraw.Draw(im);dr.rectangle([0,0,W,8],fill=accent);y=pad
    for l in hl: dr.text((pad,y),l,font=fh,fill='#111827');y+=32
    for sl in wrap(dr,sub,fm,W-2*pad): dr.text((pad,y),sl,font=fm,fill='#6b7280');y+=22
    y+=8;dr.line([pad,y,W-pad,y],fill='#d1d5db',width=2);y+=8
    for i,(d,ls) in enumerate(blocks):
        if i%2==0: dr.rectangle([pad-8,y-4,W-pad+8,y+len(ls)*26+6],fill='#f3f4f6')
        dr.text((pad,y),clean(d if re.fullmatch(r'\d{4}-\d{2}-\d{2}',d) else mask(d)),font=fs,fill='#374151')
        for j,l in enumerate(ls): dr.text((pad+lw,y+j*26),l,font=fr,fill='#111827')
        y+=len(ls)*26+12
    dr.text((pad,y+2),footer,font=fm,fill='#6b7280'); im.save(f'{P}/img/{path}',optimize=True); return path
SUB='Rendered from the saved read-only audit data, not a live screenshot. Long numbers masked.'
SHORT={v: k for k, v in _ACCT_EMAILS.items()}  # full address -> short account name
def slug(s): return re.sub(r'[^a-z0-9]+','_',s.lower()).strip('_')[:38]
items=list(old)
# ---- Section 3: deletion candidates, one card per category (both accounts, all parts) ----
REC={'delete':('delete_batch','Delete this batch'),'keep':('keep','Keep'),'archive':('archive_first','Archive first')}
COL={'delete':'red','keep':'green','archive':'orange'}
bycat=collections.OrderedDict()
for b in sorted(batches,key=lambda b:-b['count_gmail']): bycat.setdefault(b['category'],[]).append(b)
dcards=[]
for n,(cat,bs) in enumerate(sorted(bycat.items(),key=lambda kv:-sum(b['count_gmail'] for b in kv[1])),1):
    rec=bs[0]['recommendation']; tot=sum(b['count_gmail'] for b in bs); first=min(b['first'] for b in bs); last=max(b['last'] for b in bs)
    accts=sorted(set(SHORT[b['account']] for b in bs)); nsend=sum(b['senders'] for b in bs)
    samples=sorted([s for b in bs for s in b['samples']],reverse=True)[:14]
    cid='X%02d'%n
    img=render(f'del_{n:02d}_{slug(cat)}.png',f'{cat}: {tot:,} emails','Sample subjects and dates. '+SUB,samples,'#dc2626' if rec=='delete' else '#d97706',f'{tot:,} emails from {nsend} senders, {first} to {last}. Accounts: {", ".join(accts)}.')
    order=[rec]+[r for r in ('delete','archive','keep') if r!=rec]
    choices=[dict(id=REC[r][0],label=REC[r][1],color=COL[r],**({'hint':'Recommended'} if r==rec else {})) for r in order]
    details=[]
    for b in bs:
        details.append({'summary':f"{SHORT[b['account']]}: part {b['part']} of {b['parts']}, {b['count_gmail']:,} emails, {b['senders']} senders",
          'text':[f"Exact Gmail search (paste into Gmail search in {b['account']}):",b['search'],f"Gmail count for this search today: {b['count_gmail']:,} (scan count {b['count_scan']:,}). Dates {b['first']} to {b['last']}.",'Senders: '+(mask(b['sender_list']) or 'whole folder')]})
    details.append({'summary':'What each button does','text':['Delete this batch: I add it to the delete list. Nothing is deleted until you approve that exact batch again in chat, and then only the messages matching the search above.','Keep: left in Gmail as is; it goes when the Gmail account is closed.','Archive first: I export these as a text archive on the box before any delete.','Follow my comment instead: I do what you write.']})
    why=bs[0]['why']; pi=bs[0]['personal_info']
    items.append(dict(id=cid,category='3. Deletion candidates',badges=[cid,f'{tot:,} emails',f'{nsend} senders',f'{first[:4]}-{last[:4]}',' + '.join(accts),'Personal info: '+pi],
      title=f'Delete batch: {cat}',question=f'Delete these {tot:,} emails?',
      summary=[f'What it is: {why}',f'Account(s): {", ".join(a+"@gmail.com" for a in accts)}. {len(bs)} search string(s), listed under the details.',f'Count: {tot:,} emails (Gmail count today), from {nsend} senders, dated {first} to {last}.','Your archive rule: only lasting-value mail is archived; spam, promotions and short-lived mail never are.'],
      recommend=f'{REC[rec][1]}. '+why,images=[{'src':img,'caption':f'Newest sample subjects in this batch ({cat}). Numbers masked.'}],
      table={'Emails':f'{tot:,}','Senders':str(nsend),'Date range':f'{first} to {last}','Accounts':', '.join(accts),'Personal info':pi,'First search string':bs[0]['search'][:300]+('...' if len(bs[0]['search'])>300 else '')},
      highlight=['Emails'],details=details,choices=choices))
    dcards.append(cid)
# ---- Section 4: sender inventory ----
K={'keep':('keep','Keep & migrate to iCloud','green'),'junk':('junk','Junk (filter it)','red'),'ignore':('ignore','Ignore','gray')}
def sch(rec):
    order=[rec]+[r for r in ('keep','junk','ignore') if r!=rec]
    return [dict(id=K[r][0],label=K[r][1],color=K[r][2],**({'hint':'Recommended'} if r==rec else {})) for r in order]
msgs=json.load(open(f'{V2}/messages_v2.json'))
AN={k: _ACCT_EMAILS[v] for k, v in _load_senders()['account_prefix'].items()}
subj=collections.defaultdict(list)
for m in msgs: subj[m['addr']].append(((m['d'] or '')[:10],m.get('s') or ''))
byaddr=collections.OrderedDict()
for r in sorted(rows,key=lambda r:-r['count']):
    if r['raw_address'] in onpage: continue
    byaddr.setdefault(r['raw_address'],[]).append(r)
indiv=[];groups=collections.defaultdict(list)
for ad,rs in byaddr.items():
    rec=rs[0]['recommendation']
    if rec=='keep': indiv.append((ad,rs))
    else: groups[(rs[0]['bucket'],rs[0]['category'],rec)].append((ad,rs))
PR={'High':0,'Medium':1,'':2}
indiv.sort(key=lambda x:(PR.get(x[1][0]['migrate_priority'],2),-sum(r['count'] for r in x[1])))
scards=[]
for i,(ad,rs) in enumerate(indiv,1):
    r0=rs[0]; tot=sum(r['count'] for r in rs); first=min(r['first_date'] for r in rs); last=max(r['last_date'] for r in rs)
    sid='S%03d'%i; accts=' + '.join(SHORT[r['account']] for r in rs)
    sm=sorted(subj[ad],reverse=True)[:12]
    img=render(f'snd_{i:03d}_{slug(r0["address"])}.png',f'{r0["sender"] or r0["address"]}','Newest subjects. '+SUB,sm,'#16a34a',f'{tot} emails, {first} to {last}. Account(s): {accts}.')
    items.append(dict(id=sid,category='4. Senders: keep & migrate',badges=[sid,r0['category'],f'{tot} emails','Last '+last,'Priority '+(r0['migrate_priority'] or 'n/a'),'Replied: '+('yes' if any(r['replied']=='yes' for r in rs) else 'no')],
      title=f'{r0["sender"] or r0["address"]} <{r0["address"]}>',question='Keep and migrate this sender to iCloud, treat it as junk, or ignore it?',
      summary=[f'What it is: {r0["category"]}.'+(f' {r0["note"]}' if r0['note'] else ''),f'Address: {r0["address"]} ({r0["domain"]}). Account(s): {accts}.',f'{tot} emails, {first} to {last}. Opened: '+'; '.join(r['opened'] for r in rs)+'. Replied: '+'; '.join(r['replied'] for r in rs)+'.','Latest subject: "'+clean(r0['last_subject'])+'"'],
      recommend=f'{K[r0["recommendation"]][1]}. {r0["reason"]}',images=[{'src':img,'caption':'Newest subjects from this sender, numbers masked.'}],
      table={'Address':r0['address'],'Domain':r0['domain'],'Accounts':accts,'Emails':str(tot),'First':first,'Last':last,'Bucket':r0['bucket'],'Migration priority':r0['migrate_priority'] or 'n/a','Gmail search':r0['search']},highlight=['Migration priority'],
      details=[{'summary':'What each button does','text':['Keep & migrate: added to the change-your-login-email checklist (you change it yourself; I never touch the account).','Junk: added to the proposed filter list; no filter is created until you approve that batch.','Ignore: left alone.']}],choices=sch(r0['recommendation'])))
    scards.append(sid)
gi=0
for (bucket,cat,rec),lst in sorted(groups.items(),key=lambda kv:(kv[0][0],-len(kv[1]))):
    for part in range(0,len(lst),40):
        chunk=lst[part:part+40]; gi+=1; gid='G%02d'%gi
        tot=sum(r['count'] for _,rs in chunk for r in rs); last=max(r['last_date'] for _,rs in chunk for r in rs); first=min(r['first_date'] for _,rs in chunk for r in rs)
        lines=[(f"{sum(r['count'] for r in rs)} msgs",f"{rs[0]['address']}  (last {max(r['last_date'] for r in rs)})") for _,rs in chunk]
        img=render(f'grp_{gi:02d}_{slug(cat)}.png',f'{len(chunk)} {cat} senders','Every sender in this group, by count. '+SUB,lines[:40],'#7c3aed' if bucket!='junk' else '#dc2626',f'{tot:,} emails, {first} to {last}.',lw=110)
        reason={'junk':'Promotional or bulk senders. Filter the ones still sending; the old mail is in a deletion batch.','ignore':'Nothing to migrate: these are inactive or finished (no account you still use, or old correspondence).'}.get(rec,'')
        items.append(dict(id=gid,category='4. Senders: grouped ('+('junk' if bucket=='junk' else 'inactive or finished')+')',badges=[gid,cat,f'{len(chunk)} senders',f'{tot:,} emails','Last '+last,'Bucket: '+bucket],
          title=f'{len(chunk)} {cat} senders'+(f' (part {part//40+1})' if len(lst)>40 else ''),question=f'One tap for all {len(chunk)} senders in this group?',
          summary=[f'Group: {cat}, audit bucket {bucket}.',f'{len(chunk)} senders, {tot:,} emails, {first} to {last}.','Every sender is listed in the picture and the details. If one should be different, type it in the comment box and tap Follow my comment instead.'],
          recommend=f'{K[rec][1]} for all. {reason}',images=[{'src':img,'caption':'Every sender in this group with message counts.'}],
          details=[{'summary':f'All {len(chunk)} senders','text':[f"{rs[0]['sender'][:30]} <{rs[0]['address']}>: {sum(r['count'] for r in rs)} emails, {min(r['first_date'] for r in rs)} to {max(r['last_date'] for r in rs)}, {' + '.join(SHORT[r['account']] for r in rs)}, opened {rs[0]['opened']}, replied {rs[0]['replied']}" for _,rs in chunk]}],
          choices=sch(rec)))
        scards.append(gid)
data['items']=items
data['title']='Gmail Cleanup Decisions'
data['subtitle']='Move off Gmail: archive picks, senders, and deletion batches (both accounts)'
data['intro']=f"Four sections: 1) 23 archive picks, 2) 20 undecided senders, 3) {len(dcards)} deletion batches (Delete this batch / Keep / Archive first), 4) {len(scards)} sender cards (Keep & migrate to iCloud / Junk / Ignore). The first button on each card is my recommendation. Tapping only records your choice: nothing is deleted, archived, filtered, blocked or unsubscribed until you approve that exact batch again in chat."
data['category_colors'].update({'3. Deletion candidates':'red','4. Senders: keep & migrate':'green','4. Senders: grouped (junk)':'pink','4. Senders: grouped (inactive or finished)':'gray'})
json.dump(data,open(f'{P}/items.json','w'),indent=1,ensure_ascii=False)
json.dump({'deletion_cards':dcards,'sender_cards':scards},open(f'{V2}/page_cards.json','w'))
print('cards',len(items),'del',len(dcards),'snd indiv',len(indiv),'groups',gi, 'imgs',len(os.listdir(P+'/img')))
