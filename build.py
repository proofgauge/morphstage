"""Build stills, clips and matching diagnostics for the four groups."""
from crowd import *
from check import SIZES,run
import shutil,zipfile

def build():
    output=HERE/'work'/'release'
    output.mkdir(exist_ok=True,parents=True)
    run(output)
    metrics={}
    files=[output/'tests.json',output/'nearest.csv']
    for name,n,view in zip(MOODS,SIZES,['front','close','back','front']):
        t=time.perf_counter()
        c=Cast(name,n,5,96)
        entry=metrics[name]=dict(people=n,setup_sec=round(time.perf_counter()-t,3))
        entry.update(still_width=960 if name=='far' else 1536,movie_width=960,samples=4,view=view)
        for v in ['front','back','top','close'][:3+(name!='far')]:
            t=time.perf_counter()
            im=c.frame(43,v,entry['still_width'],2)
            entry[v+'_sec']=round(time.perf_counter()-t,3)
            path=output/(name+'-'+v+'.jpg')
            Image.fromarray(im).save(path,quality=95,subsampling=0)
            files.append(path)
        path=output/(name+'.mp4')
        entry['movie_sec']=round(encode(c,path,view,960,2),3)
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-of','json','-show_streams',str(path)]))['streams']
        assert len(info)==1 and int(info[0]['nb_frames'])==96 and float(info[0]['duration'])==4
        entry['peak_return_pct']=flash(path)
        assert entry['peak_return_pct']<.5
        files.append(path)
        print(name,entry,flush=True)
    path=output/'seconds.json'
    path.write_text(json.dumps(metrics,indent=2)+'\n')
    files.append(path)
    for file in files[:2]+[path]:
        shutil.copyfile(file,HERE/file.name)
    folder=HERE/'preview'
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(folder/'crowd.zip','w',zipfile.ZIP_DEFLATED) as z:
        for file in files:z.write(file,file.name)
    assert (folder/'crowd.zip').stat().st_size<=25000000

def flash(path):
    # Percentage of luma outliers that immediately reverse, on the decoded movie.
    data=subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(path),'-pix_fmt','gray','-f','rawvideo','-'])
    frames=np.frombuffer(data,'B').reshape(96,540,960)
    peak=0.
    for i in range(1,len(frames)-1):
        a,b,c=frames[i-1:i+2].astype('i2')
        peak=max(peak,100*float(((abs(b-a)>100)&(abs(b-c)>100)&(abs(c-a)<25)).mean()))
    return round(peak,6)
if __name__=='__main__':build()
