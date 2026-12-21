"""Paired G1 rollouts with a fixed GMT checkpoint. Run from this directory."""
from pathlib import Path
from types import SimpleNamespace
import csv, hashlib, os, sys, subprocess, argparse
import numpy as np
import torch
import mujoco

PIN='2a590de25a1eb08e47491977a738549c22f16e1f'
ROOT=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('source',type=Path,help='clean official GMT Git checkout')
parser.add_argument('--out',type=Path,default=ROOT/'results')
args=parser.parse_args()
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
os.chdir(args.source.resolve())
def git(*a):
    return subprocess.check_output(['git',*a],text=True).strip()
if git('rev-parse','HEAD')!=PIN or git('status','--porcelain','--untracked-files=no'):
    raise RuntimeError('Use unmodified official revision '+PIN)
torch.set_num_threads(1)
sys.path.insert(0,os.getcwd())
# Replace only the interactive display. Keep the official physics and observation code.
class NullViewer:
    def __init__(self,*args):
        self.cam=SimpleNamespace()
    def render(self): pass
    def close(self): pass
sys.modules['mujoco_viewer']=SimpleNamespace(MujocoViewer=NullViewer)
import sim2sim
sim2sim.tqdm=lambda seq,**kw:seq
weights='assets/pretrained_checkpoints/pretrained.pt'
modes=('full','current','nearest')
def rollout(clip,mode):
    torch.manual_seed(0)
    env=sim2sim.HumanoidEnv(weights,'assets/motions/'+clip+'.pkl',device='cpu')
    assert env.num_dofs==23 and env.control_dt==.02
    steps=env.tar_obs_steps
    if mode=='current':
        steps.zero_()     # all 20 reference slots at t
    elif mode=='nearest':
        steps.fill_(1)    # all 20 slots at t + 20 ms
    else:
        assert steps.tolist()==[1]+list(range(5,100,5))
    duration=env._motion_lib.get_total_length()
    count=int(np.ceil(duration/.02-1e-5))
    env.sim_duration=(count*env.sim_decimation+.1)*env.sim_dt
    poses=[];refs=[]
    original=env._get_mimic_obs
    def observe(k):
        t=torch.tensor([k*env.control_dt])
        frame=env._motion_lib.calc_motion_frame(torch.zeros(1,dtype=torch.int),t)
        refs.append(np.r_[frame[0][0].numpy(),np.roll(frame[1][0].numpy(),1),frame[4][0].numpy()])
        poses.append(env.data.qpos.copy())
        obs=original(k)
        assert obs.size==600
        if mode!='full': assert np.allclose(obs.reshape(20,30),obs[:30],atol=1e-5)
        return obs
    env._get_mimic_obs=observe
    with torch.no_grad(): env.run()
    q,r=np.array(poses),np.array(refs)
    assert len(q)==count and np.isfinite(q).all()
    return q,r,env.dof_names,duration

summary=[];byjoint=[]
for clip in ('walk_stand','squat','airkick_stand'):
    traces={}
    for mode in modes:
        q,r,joints,duration=rollout(clip,mode)
        if traces:
            assert np.array_equal(r,traces['target']) and np.array_equal(q[0],traces['full'][0])
        traces['target']=r
        traces[mode]=q
        t=np.arange(len(r))*.02
        err=q[:,7:]-r[:,7:]
        instant=np.sqrt((err**2).mean(axis=1))
        byjoint.extend([clip,mode,j,float(v)] for j,v in zip(joints,np.sqrt((err**2).mean(axis=0))))
        np.savetxt(out/f'{clip}_{mode}.csv',np.c_[t,instant,q[:,2],err],delimiter=',',
            header=','.join(['time_s','rms_joints_rad','pelvis_z_m']+['error_'+j for j in joints]),comments='',fmt='%.8f')
        for interval,mask in [('cycle',t<duration),('interior',(t>=.5)&(t+1.90<duration))]:
            if mask.any():
                summary.append([clip,mode,interval,mask.sum(),instant[mask].mean(),
                 np.sqrt(np.mean(err[mask]**2)),np.abs(err[mask]).mean(),q[mask,2].min(),(q[mask,2]<.45).sum()])
        print(clip,mode,len(q),instant.mean(),q[:,2].min(),flush=True)
    np.savez_compressed(out/(clip+'.npz'),**traces)
for name,head,rows in [('summary','motion,mode,interval,samples,mean_frame_rms_rad,global_rmse_rad,mae_rad,min_pelvis_z_m,frames_below_045',summary),
                       ('joints','motion,mode,joint,rmse_rad',byjoint)]:
    with (out/(name+'.csv')).open('w',newline='') as fp:
        w=csv.writer(fp);w.writerow(head.split(','));w.writerows(rows)
with (out/'run.txt').open('w') as fp:
    print(PIN,sys.version,torch.__version__,mujoco.__version__,np.__version__,file=fp)
    for path in [weights,'assets/robots/g1/g1.xml',*['assets/motions/'+n+'.pkl' for n in ('walk_stand','squat','airkick_stand')]]:
        print(hashlib.sha256(Path(path).read_bytes()).hexdigest(),path,file=fp)
