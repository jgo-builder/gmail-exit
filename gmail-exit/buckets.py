import os

def _load_senders():
    """Private sender lists live in senders.json next to this file (gitignored). See senders.example.json."""
    import json as _json
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, 'senders.json'), os.path.join(os.path.dirname(here), 'senders.json')):
        if os.path.isfile(p):
            with open(p, encoding='utf-8') as fh:
                return _json.load(fh)
    raise SystemExit('senders.json not found: copy senders.example.json to senders.json and fill in your own sender lists')

# addr: (bucket, archive_candidate, category/note)
J,K,D='Junk','Keep','Decide'
_SENDERS = _load_senders()
B = _SENDERS['buckets']
OVR = {(o[0], o[1]): tuple(o[2]) for o in _SENDERS.get('overrides', [])}
