"""Small regression checks: python test_deflection_acceptance.py"""
from dataclasses import replace
import numpy as np
from deflection_acceptance import CONFIG, Model

m=Model(CONFIG)
for theta in [-45,-34,-21,-20,-17,0,17,20,21,34,45]:
    r=m.solve_angle(theta)
    assert r['status'] in ('center_success','compensated_success','infeasible'),r
    if r['status']=='infeasible': continue
    w=np.array([r['upper_delta_V'],*[r[d.name+'_V'] for d in m.ds]])/m.vmax
    assert np.max(np.abs(w))<=1+1e-7
    assert np.max(np.abs(m.residual(theta,w,m.holes[r['hole_id']-1])))<=1+1e-7
    if r['status']=='center_success':
        assert r['upper_delta_V']==0 and r['inlet_x_mm']==0
        assert r['compensation_solver']=='not_run'
    else: assert r['center_solver']=='infeasible'
assert m.solve_angle(0)['status']=='center_success'
assert m.solve_angle(25)['status']=='compensated_success'
assert m.solve_angle(45)['status']=='infeasible'
# A callable K forces nonlinear mode; use same constant to compare positive results.
c=replace(CONFIG,lower=tuple(replace(d,k=lambda x,t:0.1) for d in CONFIG.lower),nonlinear_starts=3)
n=Model(c)
for theta in (0,25):
    r=n.solve_angle(theta); assert 'success' in r['status'] or r['status']=='compensated_center_unresolved',r
    assert abs(r['outlet_theta_mrad'])<=c.theta_limit_mrad+1e-6
print('All regression checks passed.')
