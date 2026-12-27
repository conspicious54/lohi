"""Extract a small review region from an existing Survey/DistrictXY.json."""
import json, sys
from pathlib import Path

def extract(survey):
    atlas=json.loads((survey/'DistrictXY.json').read_text())
    if atlas['axes']!=['east','south'] or atlas['units']!='m' or atlas['origin']!=[-105.0093008,39.76018]:
        raise ValueError('Unexpected survey frame')
    doc=dict(axes=atlas['axes'],origin=atlas['origin'],units='m',sources={},Trails={},Bridges={})
    for layer,ids in [('Trails',{6127,6128,2869,2872,424,426,2871}),('Bridges',{393,394})]:
        meta=json.loads((survey/'Source'/f'{layer}_metadata.json').read_text())
        doc['sources'][layer]={k:meta[k] for k in ('id','title','url','layer','modified','accessInformation','licenseInfo')}
        for row in atlas['layers'][layer]:
            p=row['props']
            if p['OBJECTID'] in ids:
                geom,pts=row['geom']
                assert geom==('LineString' if layer=='Trails' else 'Polygon')
                if p['OBJECTID']==2869:
                    pts=pts[pts.index([485.428,-35.166]):pts.index([376.126,105.925])+1]
                doc[layer][str(p['OBJECTID'])]=dict(**p,xy=pts)
        assert set(map(int,doc[layer]))==ids
    return doc

if __name__=='__main__':
    data=extract(Path(sys.argv[1]))
    Path('city19.json').write_text(json.dumps(data,indent=2)+'\n')
