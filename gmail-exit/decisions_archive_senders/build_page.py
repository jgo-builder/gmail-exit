
def _load_senders():
    """Private sender lists live in senders.json next to this file (gitignored). See senders.example.json."""
    import json as _json
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as fh:
                return _json.load(fh)
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')

PORT=8819
import csv, json, re, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFont
WS = os.environ.get('WORKSPACE', os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))).rstrip('/')
SRC = WS + '/gmail-exit'
D=os.path.dirname(os.path.abspath(__file__))
msgs=list(csv.DictReader(open(f'{SRC}/messages.csv')))
sf=list(csv.DictReader(open(f'{SRC}/senders_final.csv')))
ac=list(csv.DictReader(open(f'{SRC}/archive_candidates.csv')))

def mask(s):
    s=re.sub(r'\d{6,}', lambda m: m.group(0)[:2]+'\u2022\u2022\u2022\u2022', s)
    s=re.sub(r'\b(?=[A-Z0-9]*\d)(?=[A-Z0-9]*[A-Z])[A-Z0-9]{9,}\b', '[ref hidden]', s)
    s=re.sub(r'\[\d[\d\-]+\]', '[ref hidden]', s)
    s=re.sub(r'\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b','[id hidden]',s,flags=re.I)
    return s
def clean(s):
    s=re.sub(r'[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]', '', s)
    return re.sub(r'\s+',' ',s).strip()
def full(acc): return acc+'@gmail.com'
def info(acc,addr):
    return [r for r in sf if r['account']==acc and r['address'].lower()==addr.lower()][0]
def mlist(acc,addr):
    ms=[m for m in msgs if m['account']==acc and m['from_addr'].lower()==addr.lower()]
    if addr.lower()==_SENDERS.get('notes_to_self_sender','').lower() and acc==_SENDERS.get('notes_to_self_account'):
        ms=[m for m in ms if m['sent']=='0']   # notes to self only
    ms.sort(key=lambda m:m['date'], reverse=True)
    return ms
def disp_addr(a):
    if 'voice.google.com' in a: return '[Google Voice text address, numbers hidden]@txt.voice.google.com'
    return mask(a)

F='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'; FB='/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
def font(sz,b=False):
    try: return ImageFont.truetype(FB if b else F, sz)
    except Exception: return ImageFont.load_default()
def wrap(draw,text,fnt,width):
    words=text.split(); lines=[]; cur=''
    for w in words:
        t=(cur+' '+w).strip()
        if draw.textlength(t,font=fnt)<=width: cur=t
        else:
            if cur: lines.append(cur)
            cur=w
    if cur: lines.append(cur)
    return lines or ['']
def render(path, head, rows, accent, footer):
    W=780; pad=22
    tmp=Image.new('RGB',(W,10)); dr=ImageDraw.Draw(tmp)
    fh=font(24,True); fs=font(19); fm=font(17); fr=font(20)
    blocks=[]
    for d,s in rows:
        blocks.append((d,wrap(dr,s,fr,W-2*pad-130)))
    hlines=wrap(dr,head,fh,W-2*pad)
    H=pad+len(hlines)*32+34+8
    for d,ls in blocks: H+=max(1,len(ls))*27+12
    H+=pad+26
    im=Image.new('RGB',(W,H),'white'); dr=ImageDraw.Draw(im)
    dr.rectangle([0,0,W,8],fill=accent)
    y=pad
    for l in hlines: dr.text((pad,y),l,font=fh,fill='#111827'); y+=32
    dr.text((pad,y+2),'Rendered from the saved audit data (messages.csv), not a live screenshot',font=fm,fill='#6b7280'); y+=34
    dr.line([pad,y,W-pad,y],fill='#d1d5db',width=2); y+=8
    for i,(d,ls) in enumerate(blocks):
        if i%2==0: dr.rectangle([pad-8,y-4,W-pad+8,y+len(ls)*27+6],fill='#f3f4f6')
        dr.text((pad,y),d,font=fs,fill='#374151')
        for j,l in enumerate(ls): dr.text((pad+130,y+j*27),l,font=fr,fill='#111827')
        y+=len(ls)*27+12
    dr.text((pad,y+2),footer,font=fm,fill='#6b7280')
    im.save(path, optimize=True)

def slug(acc,addr):
    return (acc.split('.')[0])+'_'+re.sub(r'[^a-z0-9]+','_',addr.lower()).strip('_')[:40]

# ---------- archive picks ----------
_SENDERS = _load_senders()
ARCH = {tuple(k.split('|', 1)): tuple(v) for k, v in _SENDERS['archive_decisions'].items()}
items=[]
ARCH_CH=lambda rec: sorted([
  {"id":"archive","label":"Archive","color":"green"},
  {"id":"dont_archive","label":"Don't archive","color":"gray"}], key=lambda c: 0 if c['id']==rec else 1)
for i,a in enumerate(ac,1):
    acc,addr=a['account'],a['address']
    s=info(acc,addr); rec,why,_=ARCH[(acc,addr.lower())]
    for c in ARCH_CH(rec):
        if c['id']==rec: c['hint']='Recommended'
    ms=mlist(acc,addr)
    name=s['sender'] or addr
    subs=[mask(clean(m['subject'])) for m in ms]
    img=f"arch_{i:02d}_{slug(acc,addr)}.png"
    render(f'{D}/img/{img}', f"{name} <{disp_addr(addr)}>  to  {full(acc)}",
           [(m['date'][:10], mask(clean(m['subject']))) for m in ms[:10]], '#2563eb' if rec=='archive' else '#6b7280',
           f"{len(ms)} message(s) in the scanned mail" + ('; showing the 10 newest' if len(ms)>10 else ''))
    items.append({
      "id": f"A{i:02d}",
      "category": f"1. Archive picks ({acc})",
      "badges": [f"A{i:02d}", full(acc), f"{s['count']} emails", f"Last {s['last']}", "Replied: "+s['replied']],
      "title": f"{name} <{disp_addr(addr)}>",
      "question": "Archive these emails before most Gmail is deleted?",
      "summary": [f"What it is: {s['note']}.",
                   f"Sender: {name}, {disp_addr(addr)} ({s['domain']}). Account: {full(acc)}. Bucket in the audit: {s['bucket']}.",
                   f"{s['count']} emails, last on {s['last']}. Opened: {s['opened']} of {s['count']}. Replied: {s['replied']}.",
                   "Sample subjects: " + "; ".join('\"'+x+'\"' for x in subs[:3])],
      "table": {"Account": full(acc), "Address": disp_addr(addr), "Domain": s['domain'], "Count": s['count'], "Last date": s['last'],
                 "Opened": f"{s['opened']} of {s['count']}", "Replied": s['replied'], "Audit bucket": s['bucket']},
      "images": [{"src": img, "caption": f"Subjects from {name} in {full(acc)}, rendered from the saved audit data. Long numbers are masked."}],
      "compare": {"sides": [
          {"label": "Archive", "color": "green" if rec=='archive' else "gray", "text": "Kept in the lasting-value archive (text copy) before Gmail is cleaned out."},
          {"label": "Don't archive", "color": "gray" if rec=='archive' else "blue", "text": "Not archived. It goes with the rest of the mail when Gmail is cleaned out."}]},
      "recommend": ("Archive. " if rec=='archive' else "Don't archive. ") + why,
      "details": [{"summary": f"All subjects found ({len(subs)})", "text": [f"{m['date'][:10]}  {mask(clean(m['subject']))}" for m in ms]}],
      "choices": ARCH_CH(rec)})
narch=len(items)

# ---------- decide senders ----------
DEC = {tuple(k.split('|', 1)): tuple(v) for k, v in _SENDERS['decide_decisions'].items()}
def DEC_CH(rec):
    L=[{"id":"keep","label":"Keep & migrate to iCloud","color":"green"},
       {"id":"junk","label":"Junk (filter it)","color":"red"},
       {"id":"ignore","label":"Ignore","color":"gray"}]
    L=[dict(c) for c in L]
    for c in L:
        if c['id']==rec: c['hint']='Recommended'
    return sorted(L,key=lambda c:0 if c['id']==rec else 1)
WHAT={"keep":"Keep & migrate to iCloud: added to the list of sites and senders to move to your iCloud address; mail is kept.",
      "junk":"Junk (filter it): added to the proposed Gmail filter list for that account. No filter is created until you approve that batch.",
      "ignore":"Ignore: left as it is. No migration entry and no filter."}
NAME={"keep":"Keep & migrate to iCloud","junk":"Junk (filter it)","ignore":"Ignore"}
dec=[r for r in sf if r['bucket'].lower()=='decide']
for i,s in enumerate(dec,1):
    acc,addr=s['account'],s['address']
    rec,why=DEC[(acc,addr.lower())]
    ms=mlist(acc,addr)
    name=s['sender'] or addr
    subs=[]
    for m in ms:
        x=mask(clean(m['subject']))
        if x not in subs: subs.append(x)
    img=f"dec_{i:02d}_{slug(acc,addr)}.png"
    render(f'{D}/img/{img}', f"{name} <{disp_addr(addr)}>  to  {full(acc)}",
           [(m['date'][:10], mask(clean(m['subject']))) for m in ms[:8]], '#d97706',
           f"{len(ms)} message(s) in the scanned mail" + ('; showing the 8 newest' if len(ms)>8 else ''))
    unread=sum(1 for m in ms if 'UNREAD' in m['labels'])
    items.append({
      "id": f"D{i:02d}",
      "category": f"2. Undecided senders ({acc})",
      "badges": [f"D{i:02d}", full(acc), f"{s['count']} emails", f"Last {s['last']}", f"Opened {s['opened']}/{s['count']}", "Replied: "+s['replied']],
      "title": f"{name} <{disp_addr(addr)}>",
      "question": "Keep and migrate this sender to iCloud, treat it as junk, or ignore it?",
      "summary": [f"What it is: {s['note']}.",
                   f"Sender: {name}. Address: {disp_addr(addr)}. Domain: {s['domain']}. Account: {full(acc)}.",
                   f"{s['count']} emails, last on {s['last']}. Opened: {s['opened']} of {s['count']}. Replied: {s['replied']}. Still unread in the scan: {unread}.",
                   "Sample subjects: " + "; ".join('\"'+x+'\"' for x in subs[:2])],
      "table": {"Sender": name, "Address": disp_addr(addr), "Domain": s['domain'], "Account": full(acc), "Count": s['count'],
                 "Last date": s['last'], "Opened": f"{s['opened']} of {s['count']}", "Replied": s['replied']},
      "images": [{"src": img, "caption": f"Subjects from {name} in {full(acc)}, rendered from the saved audit data."}],
      "compare": {"sides": [{"label": NAME[k], "color": c, "text": WHAT[k].split(': ',1)[1]} for k,c in (("keep","green"),("junk","red"),("ignore","gray"))]},
      "recommend": NAME[rec] + ". " + why,
      "details": [{"summary": "What each option does", "text": [WHAT[k] for k in ("keep","junk","ignore")]},
                   {"summary": f"All subjects found ({len(ms)})", "text": [f"{m['date'][:10]}  {mask(clean(m['subject']))}" for m in ms]}],
      "choices": DEC_CH(rec)})

data={"title":"Gmail Archive & Sender Decisions",
 "subtitle":"Move off Gmail: archive picks and undecided senders",
 "bot":"Gmail Exit",
 "app":"gmail-exit-archive-senders",
 "port": PORT,
 "local_only": True,
 "header_color":"#1d4ed8","header_color2":"#0ea5e9",
 "intro": f"Two sections: {narch} archive picks (Archive / Don't archive), then {len(dec)} undecided senders (Keep & migrate to iCloud / Junk / Ignore). The first button on each card is my recommendation. Your archive rule: only lasting-value mail; never spam, promotions, or short-lived mail. Tapping only records your choice. Nothing is archived, filtered, blocked or deleted.",
 "category_colors": {f"1. Archive picks ({_SENDERS['account_labels'][0]})":"blue", f"1. Archive picks ({_SENDERS['account_labels'][1]})":"indigo",
                     f"2. Undecided senders ({_SENDERS['account_labels'][0]})":"orange", f"2. Undecided senders ({_SENDERS['account_labels'][1]})":"purple"},
 "items": items}
json.dump(data, open(f'{D}/items.json','w'), indent=1, ensure_ascii=False)
print('archive',narch,'decide',len(dec),'total',len(items))
