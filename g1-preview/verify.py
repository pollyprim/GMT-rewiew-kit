"""Independently verify metrics from MuJoCo qpos logs. No model download needed."""
from pathlib import Path
import numpy as np
import csv
root=Path(__file__).parent/'results'
with (root/'summary.csv').open() as fp:
    rows=list(csv.DictReader(fp))
assert len(rows)==18
for clip in ['walk_stand','squat','airkick_stand']:
    z=dict(np.load(root/(clip+'.npz')))
    ref=z['target'][:,7:]
    assert ref.shape[1]==23
    errors={}
    for mode in ('full','current','nearest'):
        assert np.array_equal(z[mode][0],z['full'][0])
        e=z[mode][:,7:]-ref
        log=np.loadtxt(root/f'{clip}_{mode}.csv',delimiter=',',skiprows=1)
        np.testing.assert_allclose(log[:,3:],e,atol=1e-8)
        np.testing.assert_allclose(log[:,0],np.arange(len(e))*.02,atol=1e-8)
        np.testing.assert_allclose(log[:,1],np.linalg.norm(e,axis=1)/np.sqrt(23),atol=1e-8)
        for interval in ['cycle','interior']:
            idx=slice(None) if interval=='cycle' else slice(25,len(e)-95)
            row,=[r for r in rows if (r['motion'],r['mode'],r['interval'])==(clip,mode,interval)]
            a=e[idx]
            assert len(a)==int(row['samples'])
            rms=np.linalg.norm(a)/np.sqrt(a.size)
            np.testing.assert_allclose([rms,abs(a).mean(),log[idx,1].mean(),log[idx,2].min()],
                [float(row[k]) for k in ['global_rmse_rad','mae_rad','mean_frame_rms_rad','min_pelvis_z_m']],atol=1e-8)
            errors[mode,interval]=rms
    for interval in ('cycle','interior'):
        print(clip,interval,'RMSE reduction vs current %.2f%%, vs nearest %.2f%%'%tuple(
          100*(1-errors['full',interval]/errors[m,interval]) for m in ['current','nearest']))
