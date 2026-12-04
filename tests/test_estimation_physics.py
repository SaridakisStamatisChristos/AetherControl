import numpy as np
import pytest
from scipy.integrate import solve_ivp
from aethercontrol.models import StateSpace,mass_spring,motor,pendulum
from aethercontrol.analysis import time_grid,forced_response,equilibrium
from aethercontrol.controllers import kalman_predict,kalman_correct

def test_kalman_ensemble():
    # Predeclared: 200 trajectories x 40 samples; scalar random walk Q=.04, R=1.
    # Independent RNG streams for truth, sensor, and paired bootstrap; fixed 2000 replicates.
    rng=np.random.default_rng(101);sensor=np.random.default_rng(202)
    truth=np.cumsum(rng.normal(0,.2,(200,40)),axis=1)
    z=truth+sensor.normal(0,1,(200,40))
    s=StateSpace([[1]],[[0]],[[1]],[[0]],"discrete",1.)
    estimates=np.empty_like(truth)
    for trial in range(200):
        x=np.zeros(1);P=np.array([[1.]])
        for k in range(40):
            if k: x,P=kalman_predict(s,x,P,[0],[[.04]])
            x,P,_,_=kalman_correct(s,x,P,[z[trial,k]],[0],[[1.]])
            estimates[trial,k]=x[0]
            assert P[0,0]>=0
    diff=np.sqrt(np.mean((truth-estimates)**2,axis=1))-np.sqrt(np.mean((truth-z)**2,axis=1))
    bootstrap=np.random.default_rng(303).choice(diff,(2000,200),replace=True).mean(axis=1)
    assert np.quantile(bootstrap,.975)<0
    print("paired mean RMSE difference",float(diff.mean()),"95% bootstrap",np.quantile(bootstrap,[.025,.975]))

def test_covariance_long_run():
    s=StateSpace([[1,1],[0,1]],[[0],[1]],[[1,0]],[[0]],"discrete",1.)
    x=np.zeros(2);P=np.eye(2)
    for k in range(1000):
        x,P=kalman_predict(s,x,P,[0],[[.01,0],[0,.01]])
        x,P,_,_=kalman_correct(s,x,P,None if k%10==0 else [0],[0],[[1]])
        assert np.allclose(P,P.T,atol=1e-12)
        assert np.linalg.eigvalsh(P).min()>=-1e-12

def test_spring_energy():
    m,b,k=2.,0.,8.;s=mass_spring(m,b,k)
    t=time_grid(np.pi/100,10*np.pi)
    x,_=forced_response(s,t,np.zeros((len(t),1)),[1,0])
    E=.5*m*x[:,1]**2+.5*k*x[:,0]**2
    assert np.max(abs(E-E[0]))/E[0]<1e-6

def test_motor_equilibrium():
    s=motor(L=.5,R=1,J=.1,b=.1,Ke=.1,Kt=.1)
    u=np.array([1.,0.]);x=np.linalg.solve(s.A,-s.B@u)
    assert x[1]==pytest.approx(.1/(.1*1+.1*.1))
    assert equilibrium(s,[x[1]])["residual"]<1e-9

def test_pendulum_period():
    def cross(t,x): return x[0]
    cross.direction=-1
    sol=solve_ivp(lambda t,x:pendulum(x,[0],m=1,l=1,g=9.81,b=0),(0,5),[.05,0],events=cross,rtol=1e-10,atol=1e-12)
    period=sol.t_events[0][1]-sol.t_events[0][0]
    assert period==pytest.approx(2*np.pi/np.sqrt(9.81),rel=.005)
