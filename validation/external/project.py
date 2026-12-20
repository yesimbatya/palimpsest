"""Extract all eligible tags without knowing which name the statements use."""
from pathlib import Path
from hashlib import sha256
import json
import sys

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]/'scripts'))
import universe as u
TARGETS={'BAX':(10456,2024),'DHR':(313616,2023),'BDX':(10795,2022),'RTX':(101829,2020),
         'DD':(1666700,2025),'K':(55067,2023),'DOV':(29905,2018),'FBIN':(1519751,2022)}

def records(source):
    for ticker,(cid,year) in TARGETS.items():
        cik=str(cid).zfill(10)
        u.PANEL[ticker]=cik
        path=Path(source)/('CIK'+cik+'.json')
        raw=path.read_bytes()
        item=u.project(raw,ticker)
        yield dict(year=year,sha256=sha256(raw).hexdigest(),url=u.BASE+path.name,issuer=item)

if __name__=='__main__':
    if len(sys.argv) not in (2,3):sys.exit('python validation/external/project.py RAW_DIR [--create]')
    data=u.encode(list(records(sys.argv[1])))
    dest=ROOT/'inputs.json'
    if sys.argv[2:]==['--create']:
        with dest.open('xb') as f:f.write(data)
    if dest.read_bytes()!=data:sys.exit('Outside panel inputs differ')
    print('Reproduced 8 separate issuers',sha256(data).hexdigest())
