from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
p=Path(__file__).parent
fig,axes=plt.subplots(3,1,figsize=(11,8),layout='constrained')
fig.suptitle('Unitree G1 в MuJoCo   /   Ошибка 23 суставов по времени',fontsize=17)
for ax,n,title in zip(axes,['walk_stand','squat','airkick_stand'],['Ходьба и остановка','Приседание','Удар ногой']):
    for mode,c,label in [('current','#cb5122','Текущий кадр'),('nearest','#778392','Ближайший (+20 мс)'),('full','#00776c','Полное окно')]:
        t,e=np.loadtxt(p/'results'/f'{n}_{mode}.csv',skiprows=1,delimiter=',',usecols=(0,1)).T
        ax.plot(t,e,color=c,label=label,lw=1.6)
    ax.set(title=title,ylabel='RMS, рад',xlim=(0,t[-1]),ylim=(0,None))
    ax.axvspan(0,.5,color='grey',alpha=.1)
    ax.axvspan(t[-1]+.02-1.9,t[-1],color='grey',alpha=.1)
    ax.grid(alpha=.15)
    ax.spines[['right','top']].set_visible(False)
axes[0].legend(ncol=3,fontsize=9)
axes[-1].set_xlabel('Время, с   •   Серые зоны исключены в дополнительной проверке')
fig.savefig(p/'tracking.png',dpi=150)
