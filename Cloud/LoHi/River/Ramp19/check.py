"""Compare Denver topology with LoHi's independent ramp and test lane-only restarts."""
import math, json, csv
from pathlib import Path
D=Path(__file__).resolve().parent
def load(n): return json.loads((D/n).read_text())
def rounded(x): return round(float(x),5)
def xy(u,v,*z): return [.402+math.sqrt(.5)*(u+v),205.975+math.sqrt(.5)*(v-u)]
def angle(a,b,c):
    x,y=b[0]-a[0],b[1]-a[1]
    u,v=c[0]-b[0],c[1]-b[1]
    return math.degrees(math.atan2(abs(x*v-y*u),x*u+y*v))
def length(points):
    return sum(math.dist(a[:2],b[:2]) for a,b in zip(points,points[1:]))
def planar_distance(pt,a,b):
    x,y=pt[0]-a[0],pt[1]-a[1]
    dx,dy=b[0]-a[0],b[1]-a[1]
    t=min(1,max(0,(x*dx+y*dy)/(dx*dx+dy*dy)))
    return math.hypot(x-dx*t,y-dy*t)

def city_report(city,game):
    row=city['Trails']
    ramp=row['6127']['xy']
    west=row['2869']['xy']
    head=row['6128']['xy'][-1]
    pivot=row['6128']['xy'][0]
    deck=row['2872']['xy']
    assert deck[-1]==pivot and pivot in west and ramp[0] in west
    assert city['Bridges']['393']['PRIMARY_ON']=='Pedestrian'
    assert deck[0]==row['2871']['xy'][0]==row['426']['xy'][-1]==row['424']['xy'][-1]
    j=west.index(ramp[0])
    return dict(pedestrian_bridge_id=393,excluded_vehicle_bridge_id=394,
                ramp_id=6127,concrete_width_m=row['6127']['WIDTH_FT']*.3048,
                ramp_length_xy_m=rounded(length(ramp)),grade_pct=None,
                bottom_xy=ramp[0],upper_xy=ramp[-1],deck_head_xy=head,
                approach_from_north_turn_deg=rounded(angle(west[j-1],ramp[0],ramp[1])),
                approach_from_south_turn_deg=rounded(angle(west[j+1],ramp[0],ramp[1])),
                endpoint_separation_m=rounded(math.dist(ramp[-1],head)),
                through_trail_and_bridge_same_xy=pivot,connected_in_z=None,
                deck_two_segments_m=rounded(length(deck)+length(row['6128']['xy'])),
                game_to_city_ramp_toe_offset_m=rounded(math.dist(xy(*game['bike_anchors_uv'][0]),ramp[0])),
                game_to_city_deck_east_offset_m=rounded(math.dist(xy(*game['bike_anchors_uv'][-1]),deck[0])))

def profile(game):
    line=game['pedestrian_anchors']
    pivot=game['bike_anchors_uv'][2]
    i=next(k for k,p in enumerate(line) if p[:2]==pivot)
    a,b,c=line[i-1:i+2]
    low,high=game['lower_west_at_deck']
    t=(pivot[0]-low[0])/(high[0]-low[0])
    assert 0<t<1
    v,z=[low[k]+t*(high[k]-low[k]) for k in (1,2)]
    foot=next((a,b) for a,b in zip(line,line[1:]) if a[0]==b[0]==pivot[0] and a[1]<=v<=b[1])
    p,q=foot
    top=p[2]+(v-p[1])*(q[2]-p[2])/(q[1]-p[1])
    grades=[100*(q[2]-p[2])/math.dist(p[:2],q[:2]) for p,q in zip(line,line[1:])]
    lane=game['lane']
    m=game['staged_measures']
    margins={}
    for metric,key in [('lateral_m','static_lateral_limit_m'),('detail_m','static_detail_limit_m'),
                       ('split_m','split_limit_m'),('step_m','static_step_limit_m')]:
        margins[metric]=rounded(lane[key]-m[metric])
    assert min(margins.values())>0
    return dict(pedestrian_anchor_count=len(line),plan_length_m=rounded(length(line)),
                upper_climb_U256_to_283_5_grade_pct=rounded(100*(a[2]-line[13][2])/length(line[13:i])),
                peak_pedestrian_segment_grade_pct=rounded(max(grades)),
                pivot_uvz=b,turn_deg=rounded(angle(a,b,c)),
                old_park_U_overshoot_m=rounded(b[0]-lane['park_limit_u']),
                levels_at_crossing_uv=[pivot[0],rounded(v)],
                upper_anchor_interpolated_z_m=rounded(top),lower_anchor_interpolated_z_m=rounded(z),
                surface_height_difference_m=rounded(top-z),
                reported_static_margins_m=margins,
                rider_profile_source='aggregate staged measures only',game_engine_ride_verified=False)

def attempt(game,reverse,du,dv,stride,shift=(0,0),yaw_error=0):
    """Stationary arrival, immediate straight restart aiming along the next segment.
    Gates only the plan view of the 19th lane, no floor, acceleration, or sweep.
    """
    w=game['lane']
    path=game['pedestrian_anchors']
    b=game['bike_anchors_uv'][2]
    i=next(n for n,p in enumerate(path) if p[:2]==b)
    a,b,c=[p[:2] for p in path[i-1:i+2]]
    if reverse:a,c=c,a
    if not (0<=stride<=w['max_stride_m'] and math.hypot(du,dv)<w['pivot_radius_m']):
        raise ValueError('Outside pivot acceptance or trial stride range')
    # Aim down the next segment, with no heading or steering error.
    aim=[b[k]+shift[k] for k in (0,1)]
    pos=[aim[0]+du,aim[1]+dv]
    reach=min(math.dist(pos,c),2.45)
    target=[pos[k]+(c[k]-pos[k])*reach/math.dist(pos,c) for k in (0,1)]
    def gaps(heading,step):
        wheel=w['tyre_offset_m']
        phi=math.radians(yaw_error)
        x,y=heading
        heading=[x*math.cos(phi)-y*math.sin(phi),x*math.sin(phi)+y*math.cos(phi)]
        out={}
        for which,offset in [('front',wheel),('center',0),('rear',-wheel)]:
            point=[pos[k]+heading[k]*(step+offset) for k in (0,1)]
            assert point[0]>w['park_limit_u']
            out[which]=min(planar_distance(point,a,b),planar_distance(point,b,c))
        return out
    on_arrival=gaps([(aim[k]-a[k])/math.dist(aim,a) for k in (0,1)],0)
    restart=gaps([(target[k]-pos[k])/math.dist(target,pos) for k in (0,1)],stride)
    return dict(direction='east_to_west' if reverse else 'west_to_east',du_m=du,dv_m=dv,
        stride_m=stride,arrival_inside=max(on_arrival.values())<=w['half_width_m']+1e-10,
        restart_inside=max(restart.values())<=w['half_width_m']+1e-10,
        **{which+'_distance_m':rounded(gap) for which,gap in restart.items()})

def sweep(game,shift=(0,0),yaw_error=0):
    summary=[];examples=[]
    for reverse in (False,True):
        for stride in (.001,.03,.06,.12):
            trials=inside=miss=early=safe=0
            for i in range(-25,26):
                for j in range(-25,26):
                    if i*i+j*j>=26**2: continue
                    r=attempt(game,reverse,i/100,j/100,stride,shift,yaw_error)
                    trials+=1
                    if not r['arrival_inside']:continue
                    inside+=1
                    if i*i+j*j<=10**2:
                        safe+=1
                        early+=not r['restart_inside']
                    miss+=not r['restart_inside']
            summary.append(dict(direction=r['direction'],stride_m=stride,grid_positions=trials,
                                arriving_inside=inside,restart_outside=miss,
                                inner_10cm_positions=safe,inner_10cm_outside=early))
            for du,dv in [(0.,0.),(.18,.12) if reverse else (-.12,-.18)]:
                examples.append(attempt(game,reverse,du,dv,stride,shift,yaw_error))
    return summary,examples

def calculate():
    city,game=load('city19.json'),load('game19.json')
    summary,examples=sweep(game)
    return dict(city_map=city_report(city,game),game_reference=profile(game),
                model='2D swept start positions, nominal outbound heading. No physical replay.',
                trial_grid=summary,examples=examples,
                shifted_aim_uv=[288.82,194.63],
                shifted_sweeps=[dict(yaw_error_deg=y,rows=sweep(game,(-.18,.18),y)[0]) for y in (-4,0,4)])
if __name__=='__main__':
    report=calculate()
    with open('restart.csv','w',newline='') as f:
        w=csv.DictWriter(f,lineterminator='\n',fieldnames=report['examples'][0].keys())
        w.writeheader();w.writerows(report['examples'])
    Path('results.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k!='examples'},indent=2))
