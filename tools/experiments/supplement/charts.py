"""Plot the measured results for the discussion report."""
from analyze import D, load
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator
from matplotlib import font_manager
F=D.parent/'figures'
F.mkdir(exist_ok=True)
navy='#142e45';blue='#145b9c';orange='#b04a21';muted='#526579';teal='#007764'
mpl.rcParams.update({'font.family':'Microsoft YaHei','axes.unicode_minus':False,
    'font.size':11,'text.color':navy,'axes.edgecolor':'#bfcbd4','xtick.color':muted,
    'ytick.color':muted,'axes.spines.top':False,'axes.spines.right':False,
    'axes.spines.left':False,'axes.labelcolor':muted})
def figure(title,subtitle):
    fig,axes=plt.subplots(1,2,figsize=(12.4,4.8))
    fig.subplots_adjust(left=.074,right=.968,bottom=.18,top=.696,wspace=.27)
    fig.text(.035,.898,title,fontsize=19,weight='bold')
    fig.text(.035,.82,subtitle,fontsize=11,color=muted)
    for ax in axes:
        ax.tick_params(length=0,pad=7)
        ax.set_axisbelow(True)
        ax.grid(axis='y',color='#e1e9ee',lw=.85)
    return fig,*axes
def headers(a,b,left,right):
    for ax,title in [(a,left),(b,right)]:
        ax.set_title(title,loc='left',fontsize=12.5,pad=13,weight='bold')
def finish(fig,name,note):
    fig.text(.035,.038,note,fontsize=10,color=muted)
    fig.savefig(F/(name+'.png'),dpi=145)
    plt.close(fig)
def latency():
    rows=load('latency.csv')
    fig,a,b=figure('多算两轮，耗时与误差各变了多少？','SEA-RAFT-S    /    RTX 3050 Laptop    /    512 × 320    /    自然裁剪，向右平移 24 px')
    headers(a,b,'完整前向耗时  ·  ms','平均终点误差  ·  px，局部放大第 1–4 轮')
    y=np.array([float(r['median']) for r in rows])
    hi=np.array([float(r['p90']) for r in rows])
    x=np.arange(6)
    a.bar(x,y,color=['#536f84']+[blue]*5,width=.58)
    a.vlines(x,y,hi,color=navy,lw=1.3);a.scatter(x,hi,s=95,marker='_',color=navy)
    a.set_xticks(x,['仅初值','0 轮','1 轮','2 轮','3 轮','4 轮']);a.set_ylim(0,135)
    for i,v in enumerate(y):
        a.text(i,v-7,f'{v:.1f}',ha='center',va='center',size=10,color='white',weight='bold')
    for n,c in [('pilot6',blue),('extra44',orange)]:
        stats=load('summary.csv')
        z=[float(r['epe']) for r in stats if r['group']==n and r['region']=='full' and r['step']!='0']
        b.plot(range(1,5),z,marker='o' if n=='pilot6' else 's',ms=7,color=c,lw=2)
        for i,value in enumerate(z):
            b.annotate(f'{value:.3f}',(i+1,value),xytext=(0,-19 if n=='pilot6' else 10),textcoords='offset points',ha='center',color=c,fontsize=10)
    b.set_xticks(range(1,5),['1 轮','2 轮','3 轮','4 轮']);b.set_xlim(.67,4.33);b.set_ylim(0,.765)
    b.text(.97,.90,'新增 44 图',ha='right',transform=b.transAxes,color=orange,weight='bold',backgroundcolor='white')
    b.text(.97,.78,'原 6 图',ha='right',transform=b.transAxes,color=blue,weight='bold',backgroundcolor='white')
    finish(fig,'cost','左图仅对原 6 图计时，每档 30 次。柱高为中位数，短横为 P90。仅初值跳过建表，0 轮仍建表。右图按底图等权平均。')
def uncertainty():
    def take(file):
        return [r for r in load(file+'.csv') if r['region']=='full' and r['group']=='extra44']
    fig,a,b=figure('不确定性提示 U 与误差的关系随轮次变化','新增 44 张底图    /    每张图在重叠区独立计算相关性及 U 的五分位组，再按图汇总')
    headers(a,b,'图内秩相关  ·  Spearman ρ','第 4 轮各组平均终点误差  ·  px')
    rng=np.random.default_rng(7)
    for i,row in enumerate(take('summary')):
        r=[float(d['rho']) for d in take('per_image') if int(d['step'])==i]
        a.scatter(i+rng.uniform(-.18,.18,len(r)),r,s=14,color='#94afc2',alpha=.67,linewidth=0)
        v=float(row['rho_mean'])
        a.scatter(i,v,s=52,marker='D',color=blue,zorder=5)
        a.text(i,.91,f'{v:+.3f}',ha='center',color=blue,fontsize=10.5,weight='bold')
    a.set_ylim(-.82,1.05);a.set_xlim(-.51,4.51)
    a.set_yticks([-.75,-.5,-.25,0,.25,.5,.75])
    a.axhline(0,color=muted,ls='--',lw=.85)
    a.set_xticks(range(5),['初值','1 轮','2 轮','3 轮','4 轮'])
    q=[r for r in take('quintiles') if r['step']=='4']
    for include,c in [(True,blue),(False,orange)]:
        y=[np.mean([float(r['epe']) for r in q if int(r['quintile'])==k and (include or r['name']!='fullmoon')]) for k in range(1,6)]
        b.plot(range(5),y,marker='o' if include else 's',ms=7,color=c,lw=2,label='全部 44 图' if include else '暂去月亮图 · 43 图')
    b.legend(loc='upper center',ncol=2,frameon=True,framealpha=1,edgecolor='white',fontsize=10)
    b.set_ylim(0,.56);b.set_xlim(-.3,4.3)
    b.set_xticks(range(5),['低 U','Q2','Q3','Q4','高 U'])
    finish(fig,'uncertainty','左图每点代表一张图，菱形为图均值。右图分组按各自图内相对顺序，橙线仅作敏感性检查，主结果保留月亮图。')
if __name__=='__main__':
    latency();uncertainty()
