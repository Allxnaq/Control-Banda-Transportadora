"""Comprobación independiente de parámetros en Python; no reemplaza MATLAB.
Ajusta K, L y zona muerta usando solamente corridas de ajuste; valida las pares.
"""
from pathlib import Path
import csv,json,numpy as np
from scipy.optimize import least_squares
root=Path(__file__).resolve().parent/'datos'/'sim'
def runs(folder):
    for p in sorted(folder.glob('*.json')):
        m=json.loads(p.read_text()); b=p.with_suffix('.csv')
        if m['estado']!='completo': continue
        rows=list(csv.DictReader(b.open())); o=list(csv.DictReader(b.with_name(b.stem+'_ordenes.csv').open()))
        t=np.array([float(r['t_s']) for r in rows if r['valido']=='1']); x=np.array([float(r['x_cm']) for r in rows if r['valido']=='1'])
        ot=np.array([float(r['t_s']) for r in o]); u=np.array([float(r['u_V_est']) for r in o])
        yield b.name,t,x,ot,u

def pred(p,run):
    k,l,dz=p; _,t,x,ot,u=run; e=np.sign(u)*np.maximum(abs(u)-dz,0)
    # Integración exacta de un escalón retrasado como suma de rampas.
    changes=np.diff(np.r_[0,e]); y=k*(np.maximum(t[:,None]-ot[None,:]-l,0)@changes)
    return y+np.mean(x[t<.3]-y[t<.3])
A=list(runs(root/'ajuste')); V=list(runs(root/'validacion'))
assert A and V
fit=least_squares(lambda p: np.concatenate([pred(p,r)-r[2] for r in A]),[2,.03,2],bounds=([.01,0,0],[10,.5,4]))
print('K=%.6f cm/s/V, L=%.6f s, zona muerta=%.6f V'%tuple(fit.x))
for r in V:
    x=r[2]; y=pred(fit.x,r); score=100*(1-np.linalg.norm(x-y)/np.linalg.norm(x-x.mean())); print(r[0],f'{score:.2f}%')
