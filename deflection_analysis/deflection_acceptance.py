"""Two-stage 1D thin-deflector angular acceptance. mm, mrad, V.
Requires numpy, scipy, matplotlib. Edit CONFIG at bottom, then run this file.
"""
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional
import argparse
import csv
import json
import numpy as np
from scipy.optimize import linprog, minimize
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

# Numerical acceptance tolerance: used on normalized constraints, not a design margin.
TOL = 1e-7

@dataclass(frozen=True)
class Deflector:
    name: str
    z_mm: float
    diameter_mm: float
    vmax_V: float
    # constant K, or callable K(x_mm, theta_mrad) -> mrad/V
    k: float | Callable[[float, float], float]
    center_mm: float = 0.0

@dataclass(frozen=True)
class Upper:
    vmax_V: float
    z_mm: float
    k_mrad_V: float
    # Optional custom function (theta0_mrad, delta_U_V) -> (x_mm, theta_mrad).
    # Must return (0, theta0_mrad) for delta_U_V=0.
    state: Optional[Callable[[float, float], tuple[float, float]]] = None

@dataclass(frozen=True)
class Config:
    inlet_z_mm: float
    inlet_diameter_mm: float
    upper: Upper
    lower: tuple[Deflector, ...]
    outlet_z_mm: float
    hole_diameter_mm: float
    pitch_mm: float
    hole_count: int
    theta_limit_mrad: float
    theta_min_mrad: float
    theta_max_mrad: float
    theta_step_mrad: float
    array_center_mm: float = 0.0
    nonlinear_starts: int = 12
    seed: int = 42

class Model:
    def __init__(self, c: Config):
        self.c = c
        self.ds = tuple(sorted(c.lower, key=lambda d:d.z_mm))
        self.n = len(self.ds)
        if not c.upper.z_mm < c.inlet_z_mm < c.outlet_z_mm:
            raise ValueError('Require upper z < inlet z < outlet z (z increases downstream).')
        zs = [d.z_mm for d in self.ds]
        if any(not c.inlet_z_mm < z < c.outlet_z_mm for z in zs) or len(set(zs)) != len(zs):
            raise ValueError('Lower deflectors must have distinct z strictly between inlet and outlet.')
        if min(c.inlet_diameter_mm, c.hole_diameter_mm, c.pitch_mm, c.theta_limit_mrad, c.theta_step_mrad, c.upper.vmax_V) <= 0:
            raise ValueError('Diameters, pitch, angle limit, step and upper voltage limit must be positive.')
        if c.hole_count < 1 or c.hole_diameter_mm > c.pitch_mm or c.theta_min_mrad > c.theta_max_mrad:
            raise ValueError('Invalid hole count/diameter/pitch or angle range.')
        if any(min(d.diameter_mm,d.vmax_V)<=0 for d in self.ds) or len({d.name for d in self.ds}) != self.n:
            raise ValueError('Lower diameters and voltage limits must be positive; names must be unique.')
        if c.nonlinear_starts < 1:
            raise ValueError('nonlinear_starts must be >= 1.')
        self.holes = c.array_center_mm + (np.arange(c.hole_count)-(c.hole_count-1)/2)*c.pitch_mm
        self.linear = c.upper.state is None and all(not callable(d.k) for d in self.ds)
        self.vmax = np.array([c.upper.vmax_V, *[d.vmax_V for d in self.ds]])
        self.radii = np.array([c.inlet_diameter_mm/2, *[d.diameter_mm/2 for d in self.ds], c.hole_diameter_mm/2, c.theta_limit_mrad])
        # Variables: normalized signed voltages w0..wN, lower utilization t, upper utilization a.
        self.m = self.n+3
        self.ti, self.ai = self.n+1, self.n+2

    def trace(self, theta0, w):
        c = self.c
        v = np.asarray(w[:self.n+1])*self.vmax
        if c.upper.state is None:
            delta = c.upper.k_mrad_V*v[0]
            x, th = (c.inlet_z_mm-c.upper.z_mm)*delta/1000, theta0+delta
        else:
            x, th = map(float, c.upper.state(theta0, v[0]))
        xin, thin = x, th
        positions, kicks = [], []
        z = c.inlet_z_mm
        for d, voltage in zip(self.ds, v[1:]):
            x += (d.z_mm-z)*th/1000
            positions.append(x)
            k = d.k(x-d.center_mm, th) if callable(d.k) else d.k
            kick = float(k)*voltage
            kicks.append(kick)
            th += kick
            z = d.z_mm
        x += (c.outlet_z_mm-z)*th/1000
        return dict(xin=xin, thin=thin, positions=positions, kicks=kicks, xout=x, thetaout=th, voltages=v)

    def residual(self, theta0, w, hole):
        r = self.trace(theta0,w)
        return np.array([r['xin'], *[x-d.center_mm for x,d in zip(r['positions'],self.ds)], r['xout']-hole, r['thetaout']])/self.radii

    def inequalities(self, theta0, w, hole):
        r = self.residual(theta0,w,hole)
        lower = w[1:self.n+1]
        return np.r_[1-r, 1+r, w[self.ti]-lower, w[self.ti]+lower, w[self.ai]-w[0], w[self.ai]+w[0]]

    def bounds(self, stage, upper_cap=1.0):
        return [(0.,0.) if stage==1 else (-1.,1.)]+[(-1.,1.)]*self.n+[(0.,1.),(0.,0.) if stage==1 else (0.,upper_cap)]

    def solve_one(self, theta0, hole, stage, objective, upper_cap=1., warm=None):
        bounds = self.bounds(stage,upper_cap)
        cost = np.zeros(self.m); cost[objective]=1
        if self.linear:
            zero = np.zeros(self.m)
            b = self.inequalities(theta0,zero,hole)
            a = np.column_stack([self.inequalities(theta0,e,hole)-b for e in np.eye(self.m)])
            res = linprog(cost,A_ub=-a,b_ub=b,bounds=bounds,method='highs', options={'primal_feasibility_tolerance':1e-9,'dual_feasibility_tolerance':1e-9})
            if res.success and np.min(self.inequalities(theta0,res.x,hole)) >= -TOL:
                return res.x, 'optimal'
            return None, 'infeasible' if res.status==2 else 'unresolved'
        # Local nonlinear optimization: a found solution is verified; failure is not a proof.
        rng = np.random.default_rng(self.c.seed)
        starts = [np.zeros(self.m)]
        if warm is not None: starts.insert(0,np.array(warm))
        for _ in range(self.c.nonlinear_starts-1):
            w = rng.uniform(-1,1,self.m)
            w[self.ti:] = 1.
            starts.append(w)
        lo,hi = np.array(bounds).T
        best = None
        for start in starts:
            start = np.clip(start,lo,hi)
            try:
                res = minimize(lambda w:float(cost@w),start,method='SLSQP',jac=lambda w:cost,bounds=bounds,
                               constraints=[{'type':'ineq','fun':lambda w:self.inequalities(theta0,w,hole)}],
                               options={'maxiter':250,'ftol':1e-10})
                w = res.x
                if np.all(np.isfinite(w)) and np.min(self.inequalities(theta0,w,hole))>=-TOL and np.all(w>=lo-TOL) and np.all(w<=hi+TOL):
                    if best is None or cost@w < cost@best: best=w.copy()
            except (ValueError, FloatingPointError, OverflowError):
                continue
        return (best,'feasible_local') if best is not None else (None,'unresolved')

    def solve_stage(self, theta0, stage):
        candidates = []; statuses = []
        for i,hole in enumerate(self.holes):
            w,status = self.solve_one(theta0,hole,stage,self.ti if stage==1 else self.ai)
            statuses.append(status)
            if w is None: continue
            if stage==2:
                cap = min(1.,max(abs(w[0]),w[self.ai])+1e-8)
                w2,status2 = self.solve_one(theta0,hole,stage,self.ti,cap,warm=w)
                if w2 is not None: w=w2
                else: statuses.append('unresolved')
            lower_util = max(np.abs(w[1:self.n+1]),default=0.)
            candidates.append((abs(w[0]),lower_util,i,w))
        if not candidates:
            return None, 'infeasible' if all(s=='infeasible' for s in statuses) else 'unresolved'
        # Lexicographic: minimal upper voltage, then minimal worst lower utilization.
        min_a = min(k[0] for k in candidates)
        best = min((k for k in candidates if k[0]<=min_a+2e-8),key=lambda k:(k[1],k[0],k[2]))
        _,_,i,w=best
        quality = 'optimal' if all(s in ('optimal','infeasible') for s in statuses) else 'feasible_not_certified_optimal'
        return (i,w,[k[2] for k in candidates]),quality

    def solve_angle(self, theta0):
        if self.c.upper.state is not None:
            x,t = self.c.upper.state(theta0,0.)
            if abs(x)>1e-9 or abs(t-theta0)>1e-9:
                raise ValueError('Custom upper state must reproduce (0, theta0) at delta_U=0.')
        ans,s1 = self.solve_stage(theta0,1)
        s2='not_run'
        if ans is not None:
            label='center_success'
        else:
            ans,s2=self.solve_stage(theta0,2)
            if ans is not None:
                label='compensated_success' if s1=='infeasible' else 'compensated_center_unresolved'
            else:
                label='infeasible' if s1==s2=='infeasible' else 'unresolved'
        row={'theta0_mrad':theta0,'status':label,'center_solver':s1,'compensation_solver':s2}
        if ans is not None:
            i,w,holes=ans; r=self.trace(theta0,w)
            row.update(upper_delta_V=r['voltages'][0],upper_util_pct=100*abs(w[0]),inlet_x_mm=r['xin'],inlet_theta_mrad=r['thin'],
                       hole_id=i+1,hole_center_mm=self.holes[i],found_hole_ids=';'.join(str(j+1) for j in holes),
                       outlet_x_mm=r['xout'],outlet_theta_mrad=r['thetaout'],
                       worst_lower_util_pct=100*max(np.abs(w[1:self.n+1]),default=0.))
            for j,d in enumerate(self.ds):
                row.update({f'{d.name}_V':r['voltages'][j+1],f'{d.name}_kick_mrad':r['kicks'][j],
                            f'{d.name}_x_mm':r['positions'][j],f'{d.name}_util_pct':100*abs(w[j+1])})
        return row

    def scan(self):
        c=self.c
        angles=np.arange(c.theta_min_mrad,c.theta_max_mrad+c.theta_step_mrad*1e-9,c.theta_step_mrad)
        if angles[-1]<c.theta_max_mrad-1e-9: angles=np.r_[angles,c.theta_max_mrad]
        return [self.solve_angle(float(a)) for a in angles]


def intervals(rows):
    """Contiguous runs of sampled states, NOT continuous certified intervals."""
    out=[]
    for r in rows:
        a=r['theta0_mrad']; s=r['status']
        if out and out[-1]['status']==s:
            out[-1]['last_sample_mrad']=a; out[-1]['samples']+=1
        else: out.append(dict(status=s,first_sample_mrad=a,last_sample_mrad=a,samples=1))
    return out


def save(model,rows,outdir):
    outdir.mkdir(parents=True,exist_ok=True)
    fields=['theta0_mrad','status','center_solver','compensation_solver','upper_delta_V','upper_util_pct','inlet_x_mm','inlet_theta_mrad','hole_id','hole_center_mm','found_hole_ids','outlet_x_mm','outlet_theta_mrad','worst_lower_util_pct']
    for d in model.ds: fields += [f'{d.name}_{s}' for s in ('V','kick_mrad','x_mm','util_pct')]
    with (outdir/'results.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=fields); writer.writeheader(); writer.writerows(rows)
    runs=intervals(rows)
    with (outdir/'summary.json').open('w',encoding='utf-8') as f:
        json.dump({'solver':'linear_programming' if model.linear else 'multistart_SLSQP','sample_count':len(rows),'sample_runs':runs,
                   'counts':{s:sum(r['status']==s for r in rows) for s in dict.fromkeys(r['status'] for r in rows)}},f,indent=2)
    x=np.array([r['theta0_mrad'] for r in rows]); value=lambda k:np.array([r.get(k,np.nan) for r in rows])
    colors={'center_success':'#24855e','compensated_success':'#e3a52d','compensated_center_unresolved':'#9f78bf','infeasible':'#c65555','unresolved':'#888888'}
    fig,ax=plt.subplots(3,1,figsize=(10,8),sharex=True,layout='constrained')
    for s in colors:
        mask=np.array([r['status']==s for r in rows]);
        if mask.any(): ax[0].scatter(x[mask],np.zeros(mask.sum()),s=24,marker='s',color=colors[s],label=s)
    ax[0].set_yticks([]); ax[0].set_title('Two-stage acceptance (sampled angles)'); ax[0].legend(loc='upper center',fontsize=8,ncol=2)
    ax[0].set_ylim(-.4,.8)
    ax[1].plot(x,value('upper_delta_V'),label='Upper compensation'); ax[1].axhline(model.c.upper.vmax_V,ls='--',color='gray'); ax[1].axhline(-model.c.upper.vmax_V,ls='--',color='gray'); ax[1].set_ylabel('Voltage (V)'); ax[1].legend()
    for d in model.ds: ax[2].plot(x,value(f'{d.name}_util_pct'),label=d.name)
    ax[2].axhline(100,ls='--',color='gray'); ax[2].set_ylabel('Lower utilization (%)'); ax[2].set_xlabel('Original center-entry angle (mrad)');
    if model.ds: ax[2].legend()
    for a in ax[1:]: a.grid(alpha=.25)
    fig.savefig(outdir/'acceptance.png',dpi=160); plt.close(fig)
    for run in runs: print(f"{run['status']:30s} {run['first_sample_mrad']:8.3f} ... {run['last_sample_mrad']:8.3f} mrad ({run['samples']} samples)")

# ------------------ EDIT PARAMETERS HERE (illustrative, not measured) ------------------
# For position-dependent K, replace k=0.10 with, e.g.,
# k=lambda x,theta: 0.10*(1-0.15*(x/3.0)**2)
# x is relative to the lower deflector center; theta is the incoming angle in mrad.
CONFIG = Config(
    inlet_z_mm=0., inlet_diameter_mm=2.,
    upper=Upper(z_mm=-40.,vmax_V=150.,k_mrad_V=0.10),
    lower=(Deflector('D1',z_mm=20.,diameter_mm=6.,vmax_V=100.,k=0.10),
           Deflector('D2',z_mm=60.,diameter_mm=6.,vmax_V=100.,k=0.10)),
    outlet_z_mm=100.,hole_diameter_mm=0.20,pitch_mm=0.50,hole_count=9,
    theta_limit_mrad=1.,theta_min_mrad=-45.,theta_max_mrad=45.,theta_step_mrad=0.5,
)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=Path(__file__).resolve().parent/'output')
    args=parser.parse_args()
    model=Model(CONFIG); save(model,model.scan(),args.out)
