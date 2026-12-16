"""Map of the new pattern features on one test event (diagnostic figure, no scoring).

Usage:  python muster_karte.py brienz
Writes: results/muster_merkmal/merkmale_<fall>.png
"""
import os, sys, numpy as np, matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
import muster_merkmal as M, neue_ereignisse as N, compare_methods as cm, transfer_fontana as T
cm.RES=2.0
f=sys.argv[1]
X,y,em,m_ort,o1,tf=M.test_case(f)
rows,cols=np.where(em); sl=(slice(rows.min(),rows.max()+1),slice(cols.min(),cols.max()+1))
b=M.cache_bounds(f)
o0,_=T.read_resampled(f'.cache/{f}/ortho_vorher.tif',b,[1,2,3])
fig,ax=plt.subplots(1,4,figsize=(22,6),constrained_layout=True)
ax[0].imshow(np.moveaxis(o0[(slice(None),)+sl],0,-1)); ax[0].set_title('vorher')
ax[1].imshow(np.moveaxis(o1[(slice(None),)+sl],0,-1)); ax[1].set_title('nachher')
i=M.FEATURES.index
im=ax[2].imshow(X[...,i('muster_aehnlich')][sl],cmap='viridis',vmin=0,vmax=1); ax[2].set_title('muster_aehnlich'); plt.colorbar(im,ax=ax[2],shrink=.7)
im=ax[3].imshow(X[...,i('textur_vorher_fein')][sl],cmap='magma',vmin=0,vmax=2); ax[3].set_title('textur_vorher_fein'); plt.colorbar(im,ax=ax[3],shrink=.7)
for a in ax: a.contour(y[sl],levels=[.5],colors='w',linewidths=.8); a.set_axis_off()
fig.suptitle(f'{M.TITEL[f]}: neue Merkmale (weiss: Referenz). Daten © swisstopo'); fig.savefig(os.path.join(M.OUT, f'merkmale_{f}.png'), dpi=100)
