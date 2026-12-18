from PIL import Image,ImageDraw,ImageFont
import numpy as np,sys,subprocess
from functools import lru_cache

from experiment import simulate,points
ink='#10263B';bg='#F5F5EF';teal='#007963';coral='#C54C27';gray='#536878';mint='#87F0BE';white='#FFFFFF'
@lru_cache(None)
def font(s,b):return ImageFont.truetype('C:/Windows/Fonts/'+('seguisb' if b else 'segoeui')+'.ttf',s)
def canvas(c=bg):
 global im,d
 im=Image.new('RGB',(1600,900),c);d=ImageDraw.Draw(im)
def txt(x,y,t,s=36,c=ink,b=False):
 for line in t.split('\n'):
  if x+d.textlength(line,font=font(s,b))>1595:print('OVER',line)
  d.text((x,y),line,font=font(s,b),fill=c,anchor='lt');y+=int(s*1.22)
def box(x,y,w,h,c,r=24):d.rounded_rectangle((x,y,x+w,y+h),r,fill=c)
def line(a,b,c=ink,w=3):d.line([a,b],fill=c,width=w)
def dot(a,r,c):x,y=a;d.ellipse((x-r,y-r,x+r,y+r),fill=c)
def leg(x,y,scale,q,c,th=24):
 p=[(round(x+scale*a),round(y-scale*b)) for a,b in points(q)]
 for a,b in zip(p,p[1:]):line(a,b,c,th)
 for a in p:dot(a,th*0.78,c);dot(a,th*.37,white)
 return p[-1]
def frame(j):
 canvas()
 txt(75,48,'Одна траектория, разная видимость цели',53,ink,True)
 txt(75,128,'Серая линия — эталон. Цветная — движение ноги. Воспроизведение замедлено вдвое.',30,gray)
 for k,(log,c,t) in enumerate(zip(logs,[coral,teal],['20 мс   /   1 кадр','400 мс   /   20 кадров'])):
  x=65+750*k; box(x,205,720,635,white)
  txt(x+40,240,t,36,c,True)
  z=log[j];a=leg(x+285,340,435,z[1:3],'#B6C2C9',32);b=leg(x+285,340,435,z[3:5],c,17)
  line(a,b,ink,4)
  txt(x+40,737,'Ошибка сейчас',24,gray);txt(x+40,775,f'{z[5]:.1f} мм'.replace('.',','),32,c,True)
  for n in range(1,j+1):
   line((x+295+(n-1)*1.17,803-log[n-1,5]*.72),(x+295+n*1.17,803-log[n,5]*.72),c,3)
  line((x+295,804),(x+670,804),'#CBD5DA',2)
 return im
logs=[simulate(i) for i in [1,20]]
if __name__=='__main__':
 proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1600x900','-r','25','-i','-','-c:v','libx264','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart','MPC.mp4'],stdin=subprocess.PIPE)
 for j in range(320):
  pic=frame(j)
  if j==33:pic.save('poster.png')
  proc.stdin.write(pic.tobytes())
 proc.stdin.close();assert proc.wait()==0

