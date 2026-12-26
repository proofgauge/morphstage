"""Check all exported 24 Hz frames against their own numbered source images."""
from pathlib import Path
import subprocess,json,csv,sys
import numpy as np

def inspect(path,count):
    data=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_entries',
        'stream=codec_name,width,height,avg_frame_rate,nb_read_frames,duration:frame=best_effort_timestamp_time','-of','json',str(path)]))
    s,=data['streams']
    if (s['width'],s['height'],s['avg_frame_rate'],int(s['nb_read_frames']))!=(1280,720,'24/1',count):
        raise ValueError(str(path)+' bad video format or length')
    ts=np.array([float(f['best_effort_timestamp_time']) for f in data['frames']])
    if len(ts)!=count or np.max(abs(ts-np.arange(count)/24))>.0001:raise ValueError(str(path)+' frame timestamp error')
    def decode(name):
        raw=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-threads','3','-hwaccel','none','-i',str(name),
            '-vf','scale=320:180','-pix_fmt','rgb24','-f','rawvideo','-'])
        return np.frombuffer(raw,np.uint8).reshape(-1,180,320,3)
    v=decode(path)
    src=decode(path.with_suffix('.frames')/'%04d.png')
    if len(src)!=count or v.shape!=src.shape: raise ValueError(str(path)+' frame count mismatch')
    err=abs(src.astype(np.int16)-v).mean((1,2,3))
    if err.max()>3.:raise ValueError(str(path)+' image mismatch frame '+str(err.argmax()))
    delta=np.abs(np.diff(v.astype(np.int16),axis=0)).mean((1,2,3))
    if delta.max()<=0:raise ValueError(str(path)+' static')
    return [count,round(err.max(),4),int(err.argmax()),round(delta.max(),4),int(delta.argmax()+1),path.stat().st_size]

if __name__=='__main__':
    for pair in sys.argv[1:]:
        name,num=pair.split('=')
        print(name,*inspect(Path(name),int(num)),flush=True)
