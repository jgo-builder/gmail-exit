import os
WS = os.environ.get('WORKSPACE', os.path.dirname(os.path.dirname(os.path.abspath(__file__)))).rstrip('/')
# usage: stash.py label=path ...   moves file to raw/label.json, prints label next token
os.makedirs(f'{WS}/gmail-exit/raw', exist_ok=True)
import sys,json,shutil,os
for a in sys.argv[1:]:
    lab,p=a.split('=',1)
    t=open(p).read(); d=json.loads(t[t.index('{'):t.rindex('}')+1])
    json.dump(d,open(f'{WS}/gmail-exit/raw/{lab}.json','w'))
    os.remove(p)
    print(lab,len(d.get('messages',[])),d.get('nextPageToken'))
