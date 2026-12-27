"""Assemble videos from deterministic frame indices and publish only after checks."""
from clips import *
import subprocess as sp
import zipfile,shutil,json
TABLES=ROOT/'tables'
def stitch(name,inputs,n):
    paths=[str(tag(k,c)/(pre+'%03d.png')) for c,k,pre in inputs]
    cmd=['ffmpeg','-loglevel','error','-y','-filter_complex_threads','1']
    for path in paths:cmd+=['-framerate','24','-i',path]
    if len(paths)>1:cmd+=['-filter_complex','hstack=inputs='+str(len(paths))+':shortest=1']
    outfile=SHOW/(name+'.mp4')
    sp.run([*cmd,'-frames:v',str(n),'-an','-c:v','libx264','-threads','2','-preset','fast','-crf','16',
            '-pix_fmt','yuv420p','-movflags','+faststart',str(outfile)],check=True)
    probe=sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(outfile)])
    stream,=json.loads(probe)['streams']
    if int(stream['nb_frames'])!=n or stream['r_frame_rate']!='24/1':raise ValueError(name)
    # Decode rather than trusting the frame count in the MP4 header.
    result=sp.check_output(['ffmpeg','-v','error','-threads','2','-i',str(outfile),'-vf','scale=180:120,format=gray',
                            '-f','rawvideo','-'])
    y=np.frombuffer(result,'u1').reshape(n,120,180).mean((1,2))/255
    peak=abs(np.diff(y)).max()
    if peak>.04:raise ValueError(('screen change',name,peak))
    return [name,stream['width'],stream['height'],n,n/FPS,round(100*peak,6),outfile.stat().st_size]

def write(path,cols,rows):
    with path.open('w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(cols.split() if isinstance(cols,str) else cols)
        w.writerows(rows)
def assemble():
    SHOW.mkdir(exist_ok=True);TABLES.mkdir(exist_ok=True)
    jobs=[(str(i+1),[(c,k,'f') for c in CHARS],count(k)) for i,k in enumerate(SKETCHES)]
    jobs.extend([('A',[('G','base','f')],192),('B',[('G','wait','f')],192),
                 ('sizes',[('G','wait',s) for s in ('far','mid','f')],192),
                 ('english',[('B','speak','front'),('B','speak','side')],96),
                 ('lines',[('B','read','f')],192),
                 ('breath',[('K',k,'f') for k in ('tired','cold','after')],96)])
    write(TABLES/'movies.csv','file width height frames seconds peak_pct bytes',[stitch(*j) for j in jobs])
    for i,k in enumerate(SKETCHES):
        parts=[Image.open(tag(k,c)/'still051.png') for c in CHARS]
        out=Image.new('RGB',(444*3,520))
        for j,p in enumerate(parts):out.paste(p,(444*j,0))
        out.save(SHOW/(str(i+1)+'.jpg'),quality=94,subsampling=0)

def metrics():
    TABLES.mkdir(exist_ok=True)
    many=[];tracks=[];motions=[];checks=[];parts=[];peaks=[];coverage=[];frames=0
    for c in CHARS:
        data=np.load(WORK/f'index{c}.npz');idx=data['idx']
        x,y,z=data['bind'].T
        spots={}
        for sign in (-1,1):
            for what,a,b in [('inner_brow',17,18),('outer_brow',45,18),('cheek',36,-29),('upper_lid',31,4),('lower_lid',31,-5)]:
                v=(x-a*sign)**2+(y-b)**2+np.maximum(13-z,0)**2
                spots[what+('_R' if sign<0 else '_L')]=int(idx[v.argmin()])
        spots.update(nose_R=26478,nose_L=19822,corner_R=27565,corner_L=20914,upper_lip=24018,lower_lip=24005,chin=23226)
        landmark=np.searchsorted(idx,list(spots.values()))
        if not np.array_equal(idx[landmark],list(spots.values())):raise ValueError('missing point')
        coverage.append([c,*np.round([float(data['H'])],5),len(idx),len(landmark)])
        # Controls and landmarks in the actor's coordinate system, before any camera move.
        for m in plan(c):
            path=tag(m,c)
            with (path/'channels.csv').open() as f:
                r=csv.reader(f);headings=next(r);rows=list(r)
            with (path/'metrics.csv').open() as f:
                r=csv.reader(f);testcols=next(r);stats=np.array(list(r),float)
            arr=np.load(path/'deltas.npy',mmap_mode='r')
            if arr.shape!=(count(m),len(idx),3) or len(stats)!=len(rows) or len(rows)!=len(arr):raise ValueError('partial cache')
            z=stats[:,9]>.99999
            leaks=stats[:,[4,8]].sum()
            shut=stats[z][:,[1,5]].sum()
            jumps=stats[:,-1].sum()
            if (not np.isfinite(stats).all() or not np.isfinite(arr).all() or
                    jumps or leaks or shut or stats[:,10].max()>.075):
                raise ValueError(('frame or eye test',c,m,jumps,leaks,shut,stats[:,10].max()))
            frames+=len(arr)
            many.append([c,m,len(arr),int(z.sum()),round(shut,6),int(leaks),int(jumps),stats[:,10].max(),stats[:,11].max()])
            tracks.extend([[c,m,*r] for r in rows])
            checks.extend([[c,m,*r] for r in stats])
            for j,(name,num) in enumerate(spots.items()):
                v=arr[:,landmark[j]];norm=np.linalg.norm(v,axis=1);i=int(norm.argmax())
                peaks.append([c,m,name,num,i,*np.round(v[i],7),round(float(norm[i]),7)])
            for i in range(len(arr)):
                motions.append([c,m,i,*np.round(arr[i,landmark].ravel(),7)])
    write(TABLES/'audit.csv','id motion frames closed closed_mm2 outside_samples spikes max_step_H max_return_H',many)
    write(TABLES/'actors.csv','id H_mm vertices tracked',coverage)
    write(TABLES/'channels.csv',['id','motion',*headings],tracks)
    write(TABLES/'frames.csv',['id','motion',*testcols],checks)
    write(TABLES/'peaks.csv','id motion point index frame dx_H dy_H dz_H distance_H',peaks)
    write(TABLES/'points.csv',['id','motion','frame',*[name+'_'+axis for name in spots for axis in ('x','y','z')]],motions)
    print('frames',frames,'closed',sum(row[3] for row in many),'step',max(row[7] for row in many))
def pack():
    out=ROOT/'preview/faces.zip'
    out.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(out,'w',compression=zipfile.ZIP_DEFLATED) as z:
        for f in sorted(SHOW.glob('*')):
            if f.suffix in ('.mp4','.jpg'):z.write(f,f.name)
        for f in sorted(TABLES.glob('*.csv')):z.write(f,'tables/'+f.name)
        for name in ['README.md','直し方.md','出どころ.md','example.csv','blind.html','LICENSE','Apache-2.0.txt']:
            z.write(ROOT/name,name)
    print('bytes',out.stat().st_size)
    if out.stat().st_size>25000000:raise ValueError('ZIP size')
    with zipfile.ZipFile(out) as z:
        if z.testzip():raise ValueError('ZIP damaged')

if __name__=='__main__':
    metrics();assemble();pack()
