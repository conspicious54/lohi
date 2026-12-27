"""North-up plan, two cap tests and local sections from handoff.py."""
import json
import numpy as np
import shapely as sh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import patheffects as pe
from matplotlib.lines import Line2D

ink='#13303e'
blue='#285e9a'
teal='#00796b'
gold='#d47a0e'
red='#b43c28'
pale='#f2f4ef'
muted='#576972'


def fill(ax,geom,color,z=1):
    for poly in sh.get_parts(geom):
        if poly.is_empty or poly.geom_type!='Polygon':continue
        ax.fill(*poly.exterior.xy,fc=color,ec='none',zorder=z)
        for hole in poly.interiors:ax.fill(*hole.xy,fc=pale,ec='none',zorder=z)

def window(ax,x0,x1,y0,y1):
    ax.set_facecolor(pale)
    ax.set_xlim(x0,x1)
    ax.set_ylim(y1,y0)
    ax.set_aspect('equal')
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():spine.set_visible(False)

def draw(report,data,out,district):
    plt.rcParams.update({'font.family':'DejaVu Sans','text.color':ink,'axes.labelcolor':ink,
                         'xtick.color':muted,'ytick.color':muted,'axes.titleweight':'bold'})
    fig=plt.figure(figsize=(16,12.8),facecolor='white')
    fig.text(.042,.957,'South Platte    /    19th Street to Cuernavaca',fontsize=23,weight='bold')
    fig.text(.043,.929,'The route lines meet. The two exported walk surfaces do not. Keep both transfers disabled.',fontsize=13,color=muted)
    fig.text(.958,.959,'NORTH   /   ACCESS REVIEW',ha='right',fontsize=11,color=red,weight='bold')
    lines=data['lines']
    ax=fig.add_axes((.036,.377,.57,.512))
    window(ax,371,710,-154,100)
    crop=sh.box(371,-154,710,100)
    if district:
        from shapely.geometry import shape
        water=json.loads(district.read_text())['layers']['Water']
        for item in water:
            kind,coords=item['geom']
            fill(ax,shape(dict(type=kind,coordinates=coords)).intersection(crop),'#cee2e7')
    for entry in data['bridges']:
        if entry['id'] in (393,394,398,422):
            fill(ax,sh.Polygon(entry['outline']),'#bdc8cb',2)
    fill(ax,data['commons'].intersection(crop),blue,3)
    fill(ax,data['teamC'].intersection(crop),teal,3)
    union=data['commons'].union(data['teamC'])
    for k in ('2869a','4334','424','2871','4329','4330'):
        for l in sh.get_parts(lines[k].difference(union)):
            if l.length>.05:ax.plot(*l.xy,color=gold,lw=2.5,ls=(0,(4,2)),zorder=4)
    for k in ('6127','6128','2872'):
        ax.plot(*lines[k].xy,color=red,ls=(0,(2,2)),lw=2,zorder=4)
    def label(xy,pos,text,color=ink,align='left'):
        ax.scatter(*xy,ec='white',fc=color,s=48,zorder=6)
        ax.annotate(text,xy,xytext=pos,fontsize=10.4,weight='bold',ha=align,va='center',color=color,
                    bbox=dict(fc='white',ec='none',alpha=.93,pad=2.7),
                    arrowprops=dict(arrowstyle='-',color=color,lw=1.15),zorder=5)
    label(lines['4334'].coords[0],(388,-74),'0.144 m survey break',red)
    label(lines['4417'].coords[0],(414,-121),'B   West join at 4417',teal)
    label(lines['4419'].coords[0],(555,-139),'4417 / 4419 join paved',teal)
    label(lines['4333'].coords[0],(686,7),'East join at 4333',teal,'right')
    label(lines['2871'].coords[0],(503,58),'19th east landing')
    label(lines['6127'].coords[-1],(380,-35),'9.366 m break',red)
    label(data['details'][0][0].coords[0],(474,86),'A   Commons cut',blue)
    for x,y,txt in [(422,78,'Ramp toe'),(470,-24,'2869'),(503,1,'2871'),(590,-16,'4329'),
                    (575,-74,'4417'),(642,-83,'398'),(550,-94,'4418'),(664,-143,'422'),(477,-12,'394'),(662,-107,'4419'),(680,-48,'4333')]:
        ax.text(x,y,txt,fontsize=9.6,ha='center',color=ink,zorder=7,
                path_effects=[pe.withStroke(linewidth=3,foreground=pale)])
    ax.plot([383,433],[-139,-139],lw=2,color=ink)
    ax.text(408,-143,'50 m',ha='center',fontsize=10)
    ax.annotate('N',(695,-147),xytext=(695,-124),ha='center',weight='bold',arrowprops=dict(arrowstyle='-|>',color=ink))
    ax.legend(handles=[Line2D([],[],color=c,lw=3,ls=ls,label=t) for c,t,ls in
        [(blue,'Commons mesh','-'),(teal,'Cuernavaca mesh','-'),(gold,'Uncovered route','--'),(red,'Held crossing',':')]],
        loc='upper left',bbox_to_anchor=(0,-.016),borderaxespad=0,frameon=False,ncol=4,fontsize=10.2)
    for i,(point,existing,extension,lost) in enumerate(data['details']):
        top=.883-.248*i
        right=fig.add_axes([.626,top-.167,.325,.14])
        window(right,-6.4,6.4,-2.25,2.25)
        from shapely.affinity import translate
        def local(g):
            return translate(g.intersection(point.buffer(9)),-point.x,-point.y)
        fill(right,local(existing),blue if i==0 else teal)
        fill(right,local(extension),'#ecc37a',2)
        fill(right,local(lost),red,3)
        fill(right,local(existing.intersection(extension)),'#61367d',4)
        right.scatter(0,0,s=40,fc='white',ec=ink,zorder=5)
        right.plot([4.85,5.85],[1.7,1.7],color=ink,lw=2)
        right.text(5.35,1.49,'1 m',ha='center',fontsize=9)
        title=['A    Diagonal cut through 424','B    West fork at 4334 and 4417'][i]
        fig.text(.625,top,title,fontsize=14,weight='bold')
        if i==0:
            note=f"Flat extension leaves {report['commonsFlatCapWedgeM2']:.2f} m² open (red) and covers\n{report['commonsFlatCapOverlayM2']:.2f} m² twice (purple). Match the full cut edge."
        else:
            note=f"Stopping at first axis contact leaves {report['seams']['westStart']['areaMissedByAxisTrimM2']:.2f} m² open.\nPreserve branch 4418. Taper to the existing fork."
        fig.text(.626,top-.205,note,fontsize=10.8,linespacing=1.4)
    fig.text(.627,.385,'Tan shows hypothetical pavement. White dots mark axis joins.',color=muted,fontsize=10)
    fig.text(.043,.312,'Elevation near the joins',weight='bold',fontsize=15)
    fig.text(.252,.313,'Team C surface + 1,570 m',color=teal,fontsize=11.4,weight='bold')
    fig.text(.462,.313,'USGS terrain',color=muted,fontsize=11.4,weight='bold')
    fig.text(.59,.313,'Dotted line marks the survey junction',color=muted,fontsize=10.8)
    for i,(k,heading) in enumerate([('east','East  ·  4330 to 4333'),('westStart','West  ·  4334 to 4417'),
                                     ('westNominal','West  ·  4417 to 4419')]):
        values=report['seams'][k]
        before,after=lines[values['fromTrail']],lines[values['toTrail']]
        stations=np.linspace(-10,10,201)
        pts=np.array([(before.interpolate(before.length+t) if t<0 else after.interpolate(t)).coords[0] for t in stations])
        surface=data['z'](pts)
        bare=data['terrain'](pts)
        x=.074+i*.307
        ax=fig.add_axes((x,.132,.258,.128))
        ax.set_title(heading,fontsize=11.8,loc='left',pad=10)
        ax.plot(stations,bare,color=muted,lw=1.5)
        ax.plot(stations,surface,color=teal,lw=2.7)
        ax.scatter([0],[surface[100]],s=45,fc=teal,ec='white',zorder=5)
        ax.axvline(0,lw=1,color=ink,ls=':')
        ax.set_xlim(-10,10)
        ax.set_ylim(min(np.nanmin(surface),bare.min())-.045,max(np.nanmax(surface),bare.max())+.045)
        ax.grid(axis='y',color='#dee5e4')
        ax.tick_params(labelsize=9.5)
        ax.ticklabel_format(axis='y',useOffset=False)
        ax.set_xticks([-10,-5,0,5,10])
        for side in ('top','right','left'):ax.spines[side].set_visible(False)
        ax.spines['bottom'].set_color('#bdc8cb')
        fig.text(x,.081,f"First 10 m    {values['first10mAverageGradePct']:+.2f}% mean   /   {values['peakAlongAndAcrossPct'][0]:.2f}% peak",fontsize=10.5)
    fig.text(.043,.036,'Metres along route and elevation in metres. Vertical scales vary. Bare earth cannot verify bridge levels or game heights.',fontsize=11,color=muted)
    fig.savefig(out/'North.png',dpi=150)
    plt.close(fig)
