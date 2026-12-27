"""Build a silent, shuffled local test and verify the encoded files."""
from timeline import *
from pathlib import Path
import csv,subprocess,zipfile
def table(dest,cols,rows):
    with dest.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split())
        w.writerows(rows)
def pack(src):
    rows=[];labels=[];clips=[]
    tables=ROOT/'tables'
    for i,(k,name,prop) in enumerate(ACTIONS):
        m=Action(k)
        clip=chr(65+DEMO.index(k)) if k in DEMO else ''
        family=1+sum(i>=x for x in CUTS)
        rows.append([family,k,name,prop,clip,'models/'+k+'.glb'])
        if not clip:continue
        path=src/(clip+'.mp4')
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(path)]))
        v,=info['streams']
        if (v['codec_type'],v['r_frame_rate'],int(v['nb_frames']))!=('video','60/1',m.n):raise ValueError(v)
        if float(v['duration'])>5:raise ValueError(k)
        data=subprocess.check_output(['ffmpeg','-v','error','-threads','2','-i',str(path),
                                      '-pix_fmt','gray','-f','rawvideo','-'])
        units=np.frombuffer(data,np.uint8).reshape(m.n,v['height'],v['width'])
        delta=abs(np.diff(units.mean((1,2)))).max()/255
        if delta>.06:raise ValueError((k,delta))
        clips.append([clip,family,m.n,v['duration'],v['width'],v['height'],round(100*delta,5)])
        labels.append([clip,name])
    if len(clips)!=14 or any(sum(row[1]==i for row in clips)!=2 for i in range(1,8)):raise ValueError('families')
    table(tables/'actions.csv','group key label prop clip glb',rows)
    table(tables/'video.csv','clip group frames seconds width height max_luma_step_percent',clips)
    html=(ROOT/'quiz.html').read_text().replace('/*KEY*/[]',json.dumps(labels,ensure_ascii=False))
    out=ROOT/'preview'/'actions.zip'
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=8) as z:
        for code,_ in labels:z.write(src/(code+'.mp4'),code+'.mp4')
        z.writestr('index.html',html)
        for path in sorted(tables.glob('*.csv')):z.write(path,'tables/'+path.name)
        z.write(ROOT/'測り方.md','測り方.md')
    if out.stat().st_size>25000000:raise ValueError('zip size')
    with zipfile.ZipFile(out) as z:
        if z.testzip():raise ValueError('zip contents')
    print(out,out.stat().st_size)
if __name__=='__main__':pack(Path(sys.argv[1]))
