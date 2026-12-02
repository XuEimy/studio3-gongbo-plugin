import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from heatcore import station_real as SR
for sid in 'ABC':
    st = SR.STATIONS[sid]
    print(sid, [ (it[0], tuple(round(v, 1) for v in SR.to_world(sid, it[2], it[3]))) for it in st['items']][:3])
