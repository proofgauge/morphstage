"""Source-only conservation arithmetic / fail-closed cases."""
import numpy as np
from diagnose_skin_normal_lod import transfer,effective_m,endpoint_variance,FINE,COARSE

r=np.linspace(.51,.63,31)
w=np.linspace(0,1,31)
for v in (0.,COARSE,FINE):
 d,rep=transfer(r,w,v)
 assert np.max(np.abs((effective_m(r+d)**2+w*w*v)-effective_m(r)**2))<2e-8
 assert d[0]==0
 print('variance',v,'fp32 actual maxerr',np.max(np.abs((effective_m(r+d)**2+w*w*v)-effective_m(r)**2)))
assert endpoint_variance(20e-6)==FINE and endpoint_variance(400e-6)==COARSE
bad=0
for x in (0.,-1.,float('nan'),1e-4,True,None,500e-6):
 try:endpoint_variance(x);raise RuntimeError('accepted')
 except ValueError:bad+=1
for v in (-1.,float('nan'),100.,FINE+1e-8,True,None):
 try:transfer(r,w,v);raise RuntimeError('accepted')
 except ValueError:bad+=1
for r1,w1 in ((r,np.ones(30)),(r,np.zeros(31)),(r,np.full(31,float('nan'))),(r,np.full(31,1.01)),(np.full(31,.12),w),(np.full(31,.95),w)):
 try:transfer(r1,w1,FINE);raise RuntimeError('accepted')
 except ValueError:bad+=1
print('invalid rejected',bad)
