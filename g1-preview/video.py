"""Run python video.py PATH_TO_GMT. Uses recorded MuJoCo states only."""
from pathlib import Path
import sys, subprocess
import mujoco as mj
import numpy as np
from PIL import Image,ImageDraw,ImageFont
root=Path(__file__).resolve().parent
m=mj.MjModel.from_xml_path(str(Path(sys.argv[1])/'assets/robots/g1/g1.xml'))
data=mj.MjData(m)
cam=mj.MjvCamera()
mj.mjv_defaultCamera(cam)
cam.azimuth=115;cam.elevation=-12;cam.distance=2.28
font=ImageFont.truetype('arial.ttf' if sys.platform=='win32' else 'DejaVuSans.ttf',22)
process=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1200x560','-r','25','-i','-','-c:v','libx264','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(root/'G1.mp4')],stdin=subprocess.PIPE)
with mj.Renderer(m,400,400) as renderer:
    for clip,label in [('walk_stand','Ходьба и остановка'),('squat','Приседание'),('airkick_stand','Удар ногой')]:
        z=dict(np.load(root/'results'/(clip+'.npz')))
        w,x,y,a=z['target'][0,3:7]
        yaw=np.arctan2(2*(w*a+x*y),1-2*(y*y+a*a))
        align=np.array([np.cos(yaw/2),0.,0.,-np.sin(yaw/2)])
        for k in range(0,len(z['full']),2):
            im=Image.new('RGB',(1200,560),'#0d1926');d=ImageDraw.Draw(im)
            d.text((24,12),'GMT   /   Unitree G1     •     '+label+'     /     %.2f с'%(k*.02),font=font)
            for i,(mode,title,col) in enumerate([('target','Эталон','#DBE2EC'),('current','Только текущий кадр','#FFAC7D'),('full','Окно до 1,90 с','#7AEACA')]):
                q=z[mode][k].copy()
                data.qpos[:]=q
                if i==0:
                    mj.mju_mulQuat(data.qpos[3:7],align,q[3:7].astype(float))
                    mj.mju_rotVecQuat(data.qpos[:3],q[:3].astype(float),align)
                mj.mj_forward(m,data)
                cam.lookat[:]=[*data.qpos[:2],.80]
                renderer.update_scene(data,camera=cam)
                im.paste(Image.fromarray(renderer.render()),(400*i,100))
                d.text((400*i+24,60),title,font=font,fill=col)
                msg='Кинематическое воспроизведение' if not i else 'Ошибка суставов  %.3f рад'%np.sqrt(np.mean((q[7:]-z['target'][k,7:])**2))
                d.text((400*i+12,513),msg,font=font,fill=col)
            if k==90 and clip=='walk_stand':im.save(root/'frame.jpg')
            process.stdin.write(im.tobytes())
process.stdin.close()
assert process.wait()==0
