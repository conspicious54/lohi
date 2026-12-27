"""Optional plot. Requires matplotlib."""
import os,tempfile
from pathlib import Path
from check import load,attempt
with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
    os.environ['MPLCONFIGDIR']=str(Path(tmp).resolve())
    os.environ['XDG_CACHE_HOME']=str(Path(tmp).resolve())
    import matplotlib as mpl
    mpl.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.patches import Circle,Patch
    ink='#173246'
    mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'text.color':ink,'axes.edgecolor':ink,
        'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink,'axes.spines.top':False,
        'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
    game=load('game19.json')
    fig,axes=plt.subplots(1,2,figsize=(11,6.6),facecolor='#f6f5f0')
    fig.subplots_adjust(left=.08,right=.96,bottom=.235,top=.79,wspace=.22)
    fig.text(.066,.915,'19th Street   /   Restart after the 90° turn',weight='bold',fontsize=22)
    fig.text(.067,.858,'Staged game geometry  •  3 cm forward step  •  Offsets from U 289, V 194.45 in centimetres',fontsize=12)
    colors=['#d5d7d0','#1c8b85','#d45534']
    for rev,ax in enumerate(axes):
        ax.set_aspect('equal');ax.set_facecolor('#f6f5f0')
        ax.set(xlim=(-28,28),ylim=(-28,28),xlabel='U offset (cm)',ylabel='V offset (cm)')
        ax.set_title(['West → East','East → West'][rev],fontsize=14,fontweight='bold')
        for k in [-20,-10,0,10,20]:
            ax.axvline(k,color='#dcded9',zorder=0,lw=.7);ax.axhline(k,color='#dcded9',zorder=0,lw=.7)
        grid=[]
        for i in range(-25,26):
            for j in range(-25,26):
                if i*i+j*j>=26**2:continue
                t=attempt(game,rev,i/100,j/100,.03)
                grid.append((i,j,colors[0 if not t['arrival_inside'] else 1 if t['restart_inside'] else 2]))
        x,y,c=zip(*grid);ax.scatter(x,y,c=c,s=16,marker='s',linewidths=0)
        for r in (10,26):ax.add_patch(Circle((0,0),r,fill=False,edgecolor=ink,lw=1.25,linestyle='--' if r==10 else '-'))
        ax.scatter(*[( -12,-18),(18,12)][rev],color=ink,edgecolor='white',s=66,zorder=5)
        ax.scatter(0,0,color='white',marker='+',s=80)
    fig.legend(handles=[Patch(color=c,label=t) for c,t in zip(colors,['Outside on arrival','Inside after restart','Rear tyre outside after restart'])],
               ncol=3,loc='lower center',bbox_to_anchor=(.5,.084),frameon=False)
    fig.text(.5,.05,'Dots mark test starts. The dashed 10 cm zone had no misses on this grid. This is a planar test only.',ha='center')
    fig.savefig('Restart.png',dpi=140)
