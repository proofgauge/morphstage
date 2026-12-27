"""Pack only the reviewed files. Refuse incomplete or oversized previews."""
from . import ROOT
from .motions import CLIPS,HEIGHTS
from pathlib import Path
import csv
import json
import sys
from zipfile import ZipFile,ZIP_DEFLATED
import subprocess
from PIL import Image

def pack(folder,output):
    files={p:ROOT/p for p in ('README.md','参照資料.md','直し方.md','results.csv','frames.csv',
                              'lap.csv','support.csv','movies.csv')}
    for role in HEIGHTS:
        for suffix in ('.jpg','-grey.jpg'):
            files[role+suffix]=folder/(role+suffix)
    for key in ('scale','pair-stand','pair-sit','pair-walk'):
        files[key+'.jpg']=folder/(key+'.jpg')
    for n,p in files.items():
        if n.endswith('.jpg'):
            with Image.open(p) as im:im.verify()
    with files['movies.csv'].open() as f:
        sizes={r['file']:int(r['bytes']) for r in csv.DictReader(f)}
    with files['results.csv'].open() as f:
        results={r['action']:r for r in csv.DictReader(f)}
    if set(results)!=set(CLIPS)|set(HEIGHTS):raise ValueError('incomplete results')
    for k,r in results.items():
        if int(r['frames'])!=(72 if k in CLIPS else 1) or any(
            int(r[x]) for x in ('pairs','jumps','repeated_returns')):
            raise ValueError('review failed: '+k)
    for label in CLIPS:
        p=folder/(label+'.mp4')
        streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames',
                          '-show_streams','-of','json',str(p)]))['streams']
        if (len(streams)!=1 or streams[0]['codec_type']!='video' or
            int(streams[0]['nb_read_frames'])!=72 or float(streams[0]['duration'])!=3.
            or streams[0]['avg_frame_rate']!='24/1' or p.stat().st_size!=sizes[p.name]):
            raise ValueError('video mismatch '+label)
        files[p.name]=p
    with ZipFile(output,'x',compression=ZIP_DEFLATED) as z:
        for name,p in files.items():
            z.write(p,name)
    with ZipFile(output) as z:
        if z.testzip() or output.stat().st_size>25000000:
            raise ValueError('damaged or oversized preview')
    print(output,len(files),output.stat().st_size)

if __name__=='__main__':
    pack(Path(sys.argv[1]),Path(sys.argv[2]))
