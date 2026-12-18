"""Run: python experiment.py. Only dependency: numpy."""
import numpy as np
from pathlib import Path
import csv

DT = 0.02                  # 50 Hz
N = 20                     # prediction horizon, 400 ms
L1, L2 = .42, .40          # metres
M1, M2 = 4., 3.            # uniform rods, kg
LIMIT = np.array([45., 25.])  # illustrative torque limits, N m
I = np.eye(2)
A = np.block([[I, DT*I], [0*I, I]])
B = np.vstack((.5*DT**2*I, DT*I))
C = np.hstack((I, 0*I))
R = 0.00012

def reference(t, period):
    # Hip measured forward from downward vertical, knee flexion positive.
    s = np.sin(np.pi*t/period)**4
    return np.deg2rad(np.column_stack((8 + 48*s, 20 + 55*s)))

def points(q):
    angles = np.array([q[0], q[0]-q[1]])
    links = np.array([L1,L2])[:,None] * np.column_stack((np.sin(angles),-np.cos(angles)))
    return np.vstack(([0.,0.], np.cumsum(links,axis=0)))

def dynamics(x):
    # M(q) qdd + b(q,qd) = torque. Angle 2 is flexion, opposite to hip.
    a,k,v,w = x
    c1,c2 = L1/2,L2/2
    d = M2*L1*c2
    j = M2*L2**2/3
    h = d*np.cos(k)
    M = np.array([[M1*L1**2/3+M2*L1**2+j+2*h,-j-h],[-j-h,j]])
    gravity2 = 9.81*M2*c2*np.sin(a-k)
    b = np.array([d*np.sin(k)*(w*w-2*v*w)+9.81*(M1*c1+M2*L1)*np.sin(a)+gravity2,
                  d*np.sin(k)*v*v-gravity2])
    return M,b

def planner():
    # Stack q predictions Y = F x + G U. Minimise ||Y-target||² + R||U||².
    F = np.vstack([C@np.linalg.matrix_power(A,i+1) for i in range(N)])
    G = np.zeros((2*N,2*N))
    for i in range(N):
        for j in range(i+1):
            G[2*i:2*i+2,2*j:2*j+2] = C@np.linalg.matrix_power(A,i-j)@B
    # Fixed matrices: precompute just the first two rows of the solution map.
    first = np.linalg.solve(G.T@G + R*np.eye(2*N),G.T)[:2]
    return F,first

F,K = planner()
def simulate(preview,period=1.6):
    steps = round(4*period/DT)
    ref = reference(np.arange(steps+N+1)*DT, period)
    x = np.r_[ref[0],0.,0.]
    trace = []
    for i in range(steps):
        # Hold the last available target for the rest of the prediction horizon.
        target = ref[i+np.minimum(np.arange(1,N+1),preview)].ravel()
        u = K@(target-F@x)
        M,b = dynamics(x)
        desired = M@u+b
        torque = np.clip(desired,-LIMIT,LIMIT)
        acc = np.linalg.solve(M,torque-b)
        error = 1000*np.linalg.norm(points(x[:2])[-1]-points(ref[i])[-1])
        trace.append([i*DT,*ref[i],*x[:2],error,*torque,float(np.any(desired!=torque))])
        x = A@x+B@acc        # zero-order hold on acceleration for this step
    return np.array(trace)

if __name__ == '__main__':
    out = Path(__file__).parent
    with (out/'results.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['period_s','preview_ms','ankle_RMSE_mm','peak_error_mm','saturated_steps_pct'])
        for period in (1.6,1.2):
            for h in (1,5,10,20):
                log = simulate(h,period)
                e = log[:,5]
                row = [period,round(1000*h*DT),round(np.sqrt(np.mean(e**2)),2),
                       round(e.max(),2),round(100*log[:,8].mean(),2)]
                writer.writerow(row)
                print('period %.1f s | preview %3d ms | RMSE %6.2f mm | peak %6.2f mm | saturation %.2f%%'%tuple(row))
