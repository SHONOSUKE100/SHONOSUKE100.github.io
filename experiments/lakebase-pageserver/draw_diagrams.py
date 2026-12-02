"""Generate the Japanese explanatory diagrams (matplotlib and Noto Sans CJK JP required)."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from matplotlib import font_manager
IMAGES=Path(__file__).resolve().parents[2] / 'public/images/writings/lakebase-storage'
fonts={f.name for f in font_manager.fontManager.ttflist}
plt.rcParams['font.family']='Noto Sans CJK JP' if 'Noto Sans CJK JP' in fonts else 'DejaVu Sans'
plt.rcParams['svg.fonttype']='path'
BLUE='#35677d'; GREEN='#297f70'; GOLD='#c98737'; INK='#233543'; GRAY='#e9eef1'

def canvas(w,h,title):
    fig,ax=plt.subplots(figsize=(w,h),facecolor='white'); ax.set(xlim=(0,w),ylim=(0,h)); ax.axis('off'); fig.subplots_adjust(0,0,1,1)
    ax.text(.30,h-.30,title,fontsize=17,weight='bold',color=INK,va='top')
    return fig,ax

def box(ax,x,y,w,h,title,sub='',c=BLUE):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.025,rounding_size=0.08',fc=c+'13',ec=c,lw=1.5))
    ax.text(x+w/2,y+h*(.64 if sub else .5),title,ha='center',va='center',fontsize=12,weight='bold',color=INK)
    if sub: ax.text(x+w/2,y+h*.28,sub,ha='center',va='center',fontsize=9.5,color=INK)

def arrow(ax,a,b,c=INK,label='',offset=(0,0)):
    ax.add_patch(FancyArrowPatch(a,b,arrowstyle='-|>',mutation_scale=13,lw=1.5,color=c,shrinkA=3,shrinkB=3))
    if label: ax.text((a[0]+b[0])/2+offset[0],(a[1]+b[1])/2+offset[1],label,fontsize=9,color=c,ha='center',va='center',bbox=dict(fc='white',ec='none',pad=1))

def save(fig,name):
    fig.savefig(IMAGES/f'{name}.png',dpi=170,facecolor='white'); plt.close(fig)

fig,ax=canvas(10,5,'01  |  Read Replicaを増やすとき、何を複製するのか')
for x,t in [(0.5,'従来の物理レプリケーション'),(5.3,'共有ストレージ型')]: ax.text(x,4.05,t,color=INK,weight='bold',fontsize=12)
for i in range(3):
    x=.5+i*1.47
    box(ax,x,2.80,1.3,.74,'Primary' if i==0 else f'Replica {i}',c=GREEN)
    arrow(ax,(x+.65,2.80),(x+.65,2.18))
    box(ax,x,1.43,1.3,.74,'1 TB', 'Data files',BLUE)
    x=5.3+i*1.47
    box(ax,x,2.80,1.3,.74,'Primary' if i==0 else f'Replica {i}',c=GREEN)
    arrow(ax,(x+.65,2.80),(x+.65,2.18))
box(ax,5.3,1.43,4.24,.74,'1 TB','Shared durable storage',BLUE)
ax.text(2.62,.91,'合計 3 TB の論理データコピー',ha='center',fontsize=12,weight='bold',color=INK)
ax.text(7.42,.91,'1 TB の論理データを共有',ha='center',fontsize=12,weight='bold',color=INK)
ax.text(.5,.28,'内部レプリケーション・履歴・キャッシュは除外した概念図。',fontsize=9,color=INK)
save(fig,'replicas')

fig,ax=canvas(10,6.3,'02  |  Lakebaseの読み込み経路と書き込み経路')
box(ax,2.35,4.76,5.3,.83,'PostgreSQL Compute','SQL実行・Shared Buffers・Local File Cache',GREEN)
box(ax,.48,2.75,3.45,1.1,'Safekeepers','WALを複数ノードで永続化',GOLD)
box(ax,6.05,2.75,3.45,1.1,'Pageserver','Layerの検索・キャッシュ・Redo',BLUE)
arrow(ax,(3.25,4.76),(2.22,3.85),GOLD,'WAL送信',(-.35,.05))
arrow(ax,(1.05,3.85),(2.55,4.76),GOLD,'Commit ACK',(-.22,.05))
arrow(ax,(6.8,4.76),(7.40,3.85),BLUE,'GetPage@LSN',(-.58,.05))
arrow(ax,(8.1,3.85),(7.4,4.76),GREEN,'8 KB Page',(.82,.05))
arrow(ax,(3.93,3.30),(6.05,3.30),GOLD,'WAL転送')
box(ax,2.35,.65,5.3,.95,'Object Storage','Immutable Layer Files / 長期保存',BLUE)
arrow(ax,(7.72,2.75),(6.75,1.60),BLUE,'非同期 upload',(-.23,.04))
arrow(ax,(7.45,1.6),(8.72,2.75),BLUE,'Cache miss',(.48,-.04))
ax.text(.48,.23,'コミットは通常、SafekeepersのquorumへのWAL永続化を待つ。S3へのuploadは待たない。',fontsize=9,color=INK)
save(fig,'architecture')

fig,ax=canvas(10,5.6,'03  |  Image Layerを基点に、必要なDeltaだけを適用する')
ax.text(.5,4.56,'Page A の履歴',fontsize=12,weight='bold',color=INK)
events=[(0.5,'Image','1000','100',GREEN),(2.3,'Delta','+500','110',GOLD),(4.1,'Delta','+300','130',GOLD),(5.9,'Image','1800','140',GREEN),(7.7,'Delta','+200','160',GOLD)]
for x,t,v,l,c in events:
    box(ax,x,3.22,1.5,.90,t,v,c); ax.text(x+.75,4.27,'LSN '+l,ha='center',fontsize=9,color=INK)
for i in range(4): arrow(ax,(events[i][0]+1.5,3.67),(events[i+1][0],3.67),INK)
ax.text(.5,2.61,'GetPage(A, 170)',fontsize=13,weight='bold',color=INK)
for i,(t,v,c) in enumerate([('Image @ 140','1800',GREEN),('Delta @ 160','+200',GOLD),('Page @ 170','2000',BLUE)]): box(ax,1.1+i*3.0,1.2,2.55,.91,t,v,c)
arrow(ax,(3.65,1.65),(4.1,1.65),INK); arrow(ax,(6.65,1.65),(7.1,1.65),INK)
ax.text(.5,.42,'古いDeltaを再適用する必要はない。数値の加算は説明用で、実際のWALは物理的なページ変更を表す。',fontsize=9,color=INK)
save(fig,'reconstruction')

fig,ax=canvas(10,5.8,'04  |  Compaction：LSN順のファイルをキー範囲ごとに整理する')
cols=[GREEN,BLUE,GOLD]
for off,t in [(.65,'Before: L0 Delta Layers'),(5.65,'After: partitioned Delta Layers')]: ax.text(off,4.90,t,fontsize=12,weight='bold',color=INK)
for side,x in enumerate([1.35,6.35]):
    for j,l in enumerate(['A','B','C']): ax.text(x+j*1.0+.46,4.45,'Page '+l,ha='center',fontsize=10,color=INK)
    for i,lsn in enumerate(['301–400','201–300','101–200']):
        y=3.65-i*.86; ax.text(x-.12,y+.32,lsn,ha='right',fontsize=8.5,color=INK)
        for j in range(3): ax.add_patch(Rectangle((x+j,y),.92,.62,fc=cols[j]+'2b',ec='white'))
        if side==0: ax.add_patch(Rectangle((x-.04,y-.04),3.0,.70,fc='none',ec=INK,lw=1.25))
    if side==1:
        for j in range(3): ax.add_patch(Rectangle((x+j-.04,1.89),1.0,2.42,fc='none',ec=cols[j],lw=1.7))
arrow(ax,(4.46,3.15),(5.48,3.15),INK,'merge',(0,.25))
ax.text(2.8,1.40,'Page A：3ファイルが候補',ha='center',fontsize=11,color=INK)
ax.text(7.8,1.40,'Page A：1ファイルが候補',ha='center',fontsize=11,color=INK)
ax.text(.65,.55,'各色はキー範囲。Deltaの履歴は消さず、ファイルを再編成する模式図。実際はファイルサイズや範囲に応じて分割する。',fontsize=9,color=INK)
save(fig,'compaction')

fig,ax=canvas(10,5.2,'05  |  ページが見つかるまでの階層')
for i,(title,sub,c) in enumerate([('Shared Buffers','RAM：再構築済みページ',GREEN),('Local File Cache','Compute local：再構築済みページ',GREEN),('Pageserver','NVMe：Layer File・ページ再構築',BLUE),('Object Storage','長期保存：Immutable Layer Files',GOLD)]):
    y=3.76-i*1.0; x=2.0-i*.30; w=6+i*.60
    box(ax,x,y,w,.65,title,sub,c)
    if i<3: arrow(ax,(5,y),(5,y-.35),INK,'miss',(.40,0))
ax.text(.35,.20,'Computeのキャッシュ構成はインスタンスによって異なる。LFCを無効化した構成もある。',fontsize=9,color=INK)
save(fig,'cache-hierarchy')
