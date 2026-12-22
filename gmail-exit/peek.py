import sys,json
for f in sys.argv[1:]:
    t=open(f).read(); d=json.loads(t[t.index('{'):t.rindex('}')+1])
    print(f.split('/')[-1][:8], len(d.get('messages',[])), d.get('nextPageToken'), d.get('resultSizeEstimate'))
