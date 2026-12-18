"""Recover the New York Fed inputs from the published manifest.
If an upstream file was regenerated, compare all fields used by the study.
No raw observations are included in the project.
"""
import hashlib,json,time
from pathlib import Path
from urllib.request import Request,urlopen
from panel import inputs

BASE=Path(__file__).resolve().parent.parent

def digest(b):
    return hashlib.sha256(b).hexdigest()

def semantic(loaded):
    h=hashlib.sha256()
    for part in loaded:
        for d,v in sorted(part.items()):
            z=json.dumps([d,sorted(v)],ensure_ascii=True,separators=(',',':'))
            h.update((z+'\n').encode())
    return h.hexdigest()

def acquire(cache,offline=False,strict=False):
    rec=json.loads((BASE/'data'/'sources.json').read_text('utf8'))
    cache.mkdir(parents=True,exist_ok=True)
    assert len(rec['sources'])==26
    changed=[]
    for entry in rec['sources']:
        k,url=entry['file'],entry['url']
        assert Path(k).name==k
        p=cache/k
        if not p.exists():
            if offline:
                raise FileNotFoundError(p)
            assert url.startswith(('https://markets.newyorkfed.org/','https://www.newyorkfed.org/'))
            req=Request(url,headers={'User-Agent':'Mozilla/5.0 (compatible; public economics research)'})
            for t in range(3):
                try:
                    with urlopen(req,timeout=90) as f:
                        raw=f.read()
                    if not (raw.lstrip().startswith(b'{') if k.endswith('.json') else raw.startswith(b'\xd0\xcf\x11\xe0')):
                        raise RuntimeError('Unexpected payload for '+url)
                    p.write_bytes(raw)
                    break
                except (OSError,RuntimeError):
                    if t==2:
                        raise
                    time.sleep(2**t)
            time.sleep(.25)
        if digest(p.read_bytes())!=entry['sha256']:
            changed.append(k)
    if changed:
        print('Byte digest changed:',','.join(changed),flush=True)
        if strict:
            raise RuntimeError('Byte mismatch in strict mode')
    panel=inputs(cache)
    got=semantic(panel)
    if got!=rec['panel_sha256']:
        raise RuntimeError('Parsed records changed. Recheck sources before using the study. '+got)
    print('Verified input records:',got,flush=True)
    return panel
