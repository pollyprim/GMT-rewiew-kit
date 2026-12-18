"""Single joint tracking. Run with Python 3, no dependencies."""
from math import sin, pi, sqrt

def reference(t):
    return 0.5*sin(2*pi*t)

def simulate(preview, dt=0.001):
    q = v = 0.0
    rows = []
    for i in range(round(6/dt)):
        t = i*dt
        rows.append((t,reference(t),q))
        torque = 100*(reference(t+preview)-q) - 14*v
        v += dt*torque/1.0
        q += dt*v
    error = sqrt(sum((r-x)**2 for t,r,x in rows if t>=1)/sum(t>=1 for t,r,x in rows))
    return error, rows

if __name__ == '__main__':
    for h in (0,0.15,0.30):
        print(f'preview {h:.2f} s | RMSE {simulate(h)[0]:.5f} rad | half step {simulate(h,0.0005)[0]:.5f}')
