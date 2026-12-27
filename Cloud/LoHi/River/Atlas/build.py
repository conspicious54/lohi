"""Create a self-contained route survey from reviewed references only."""
import argparse,csv,json,math
from pathlib import Path
from collections import defaultdict
from shapely.geometry import shape, mapping
from shapely import box
ROOT=Path(__file__).resolve().parent
R=ROOT.parent
def load(p):
    return json.loads(p.read_text(encoding='utf-8'))
def rounded(x):
    if isinstance(x,(list,tuple)):return [rounded(a) for a in x]
    return round(x,3)
def xy(u,v,*_):
    return [.402+(u+v)*math.sqrt(.5),205.975+(v-u)*math.sqrt(.5)]
def cut(g,mask):
    if not g.intersects(mask):return
    item=g.intersection(mask)
    if item.is_empty:return
    if item.geom_type in ['Polygon','LineString']:
        yield rounded(mapping(item.simplify(.22))['coordinates'])
    elif hasattr(item,'geoms'):
        for piece in item.geoms:yield from cut(piece,mask)
def build(survey,street):
    out=defaultdict(list)
    for k in ('parks','water','trails','roads','bridges','buildings'):
        out[k]=[]
    river=box(-1130,-890,1910,2490)
    if survey:
        city=load(survey/'DistrictXY.json')
        if city['axes']!=['east','south'] or city['origin']!=[-105.0093008,39.76018] or city['units']!='m':
            raise ValueError('Expected LoHi district coordinates')
        layers=city['layers']
        for layer in ['Parks','Water','Trails','Streets','Bridges']:
            for row in layers[layer]:
                p=row['props']
                geom=shape(dict(zip(('type','coordinates'),row['geom'])))
                for g in cut(geom,river):
                    if layer=='Trails':
                        out['trails'].append([p['OBJECTID'],(p['WIDTH_FT'] or 0)*.3048,g])
                    elif layer=='Streets':
                        out['roads'].append([p['VOLCLASS']=='ARTERIAL',g])
                    else:out[layer.lower()].append(g)
    if street:
        for row in load(street)['layers']['footprints']:
            for g in cut(shape(row['geometry']),river):out['buildings'].append([row['props']['BUILDING_I']==28964,g])
    commons=load(R/'Commons/Routes.json')
    out['pad']=rounded([xy(*p) for p in commons['pad421']])
    out['trees']=[[p['x'],p['y'],p['group']=='Pine'] for p in load(R/'Commons/Trees.json')]
    out['deck']=load((R.parent/'Survey')/'Bridge15.json')['deck_xy']
    out['ramp']=rounded([xy(*p) for p in load(R/'Ramp19/game19.json')['pedestrian_anchors']])
    def add(group,key,title,points,src,expected=None):
        length=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        if expected is not None and abs(length-expected)>.12:raise ValueError((key,length,expected))
        assert length>1 and all(math.isfinite(c) for p in points for c in p)
        out['routes'].append(dict(group=group,key=key,name=title,p=rounded(points),length=round(length,2),ids=list(dict.fromkeys(src))))
    walks=defaultdict(list)
    with (R/'Commons/WalkTargets.csv').open() as f:
        for row in csv.DictReader(f):walks[row['route']].append(row)
    for i,(title,rows) in enumerate(walks.items()):
        add('Commons Park','commons'+str(i),title,[[float(r['district_x_m']),float(r['district_y_m'])]for r in rows],[int(r['trailId'])for r in rows])
    names={'west':'West bank to Colfax','east':'East bank to Colfax','loop':'Two-bank stadium loop','east_outer':'East bank via outer fork','gulch':'West bank to Lakewood Gulch','long_south':'Confluence to Lakewood Gulch','colfax_access':'Colfax ramp','first_street':'First Street access','park_loop':'Cuernavaca park loop','north_bend':'North bend via bridge 290','downstream':'Downstream trail','d5_south':'D-5 south of Rockmont','d5_north':'D-5 north of Rockmont','east_return':'Upper east return'}
    for k,area in [('Central','Confluence'),('South','Stadium & Colfax'),('North','Cuernavaca')]:
        path=R/k/(k+'.json')
        d=load(path)
        for key,r in d['routes'].items():
            points=[];ids=[]
            for entry in r['sequence']:
                line_key=str(entry)
                line=d['lines'][line_key.lstrip('-')]
                pts=line['xy'][::-1] if line_key.startswith('-') else line['xy']
                if points and points[-1]!=pts[0]:raise ValueError(f'Broken link {key} / {entry}')
                points.extend(pts[1 if points else 0:])
                ids.append(line['id'])
            add(area,k.lower()+'_'+key,names.get(key,r.get('name',key.replace('_',' ').capitalize())),points,ids,r['length_m'])
        for gap in d.get('gaps',[]):
            if 'xy' in gap and not gap.get('enabled',False):
                out['gaps'].append(gap['xy'])
                out['reasons'].append(gap['reason'])
        if k=='North':
            g=d['d5_break'];out['gaps'].append([g['south'],g['north']])
            out['reasons'].append('D-5 stops on both sides of Rockmont. Check visibility and road levels before connecting.')
    if len(out['routes']) != 27 or len({r['key'] for r in out['routes']})!=27:
        raise ValueError('Expected 27 distinct reference routes')
    if not survey:
        out['trails']=[[0,2,r['p']] for r in out['routes']]
    return out

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument('--survey',type=Path)
    a.add_argument('--street',type=Path,help='Optional Platte/Corridor.json from the separate street study')
    a.add_argument('--out',type=Path,required=True)
    args=a.parse_args()
    payload=build(args.survey,args.street)
    content=(ROOT/'view.in').read_text()
    for key,value in [('__INTAKE__',(ROOT/'intake.js').read_text()),('__COMPARE__',(ROOT/'compare.js').read_text()),('__ATLAS__',json.dumps(payload,ensure_ascii=False,separators=(',',':'),allow_nan=False).replace('<',r'\u003c'))]:
        assert content.count(key)==1
        content=content.replace(key,value)
    with args.out.open('x',encoding='utf8') as f:f.write(content)
    print('Routes',len(payload['routes']),'City trails',len(payload['trails']),'Footprints',len(payload['buildings']))
