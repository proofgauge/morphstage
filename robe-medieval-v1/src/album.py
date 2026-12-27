"""Local preview builder. No network or external media."""
from pathlib import Path
import io,json,csv,random,subprocess,zipfile
from PIL import Image
import numpy as np
from wardrobe import styles
from materials import ROOT
from clips import CASES

roles=dict(monk='修道士',nun='修道女',clerk='平服の聖職者',bishop='司教',priest='礼拝の司祭',
           worker='働く男性',spinner='働く女性',merchant='商人',child='子ども',elder='老人',beggar='貧しい人',
           king='王',queen='女王',knight='騎士',pilgrim='旅人')
orders=dict(black='黒衣',white='白衣',grey='灰褐色の托鉢修道会',preacher='白と黒の説教修道会')
poses=dict(raise_='両腕を上げる',walk='歩行',write='着席して書く',bow='前屈',kneel='ひざをつく',stand='立位',companion='荷を積んだろばと歩く')
builds=dict(mid='標準',aged='80歳を想定した円背',slim='細身',stout='太め')
def describe(name):
    d=styles[name]
    order=orders.get(name.split('_')[0],'')
    state=dict(up='頭巾を上げる',down='頭巾を下ろす').get(name.split('_')[-1],'')
    return '　'.join(x for x in (str(d.year)+'年頃',roles[d.role],order,state) if x)
def motion(name,act,shape):
    return describe(name)+'　'+poses[act+'_' if act=='raise' else act]+'　'+builds[shape]
out=ROOT/'out'
def measure(src):
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',src]))['streams']
    assert len(info)==1 and info[0]['avg_frame_rate']=='24/1' and int(info[0]['nb_frames'])==72
    assert float(info[0]['duration'])==3
    raw=subprocess.check_output(['ffmpeg','-v','error','-i',src,'-pix_fmt','gray','-f','rawvideo','-'])
    y=np.frombuffer(raw,np.uint8).reshape(72,-1)
    avg=np.diff(y.mean(1))
    changes=np.abs(np.diff(y.astype('i2'),axis=0))
    flashes=int(np.sum((changes>=90).mean(1)>.16))
    assert not flashes and np.max(abs(avg))<5 and np.all(changes.sum(1)>0)
    return [src.name,72,round(max(abs(avg)),3),round(max((changes>=90).mean(1))*100,3),flashes]
def catalog():
    keys=list(styles)
    random.Random(619).shuffle(keys)
    return [dict(name=k,src=f'views/{i:02}.jpg',caption=describe(k),role=roles[styles[k].role],
                 year=styles[k].year) for i,k in enumerate(keys,1)]
def write(dest):
    data=catalog()
    grays=[]
    videos=[]
    checks=[]
    with zipfile.ZipFile(dest,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as archive:
        for obj in data:
            jpg=out/(obj['name']+'.jpg')
            assert Image.open(jpg).size==(1348,792)
            archive.write(jpg,obj['src'])
        for p in sorted(out.glob('gray_*.jpg')):
            key,act,shape=p.stem[5:].rsplit('_',2)
            obj=dict(name=key,src='shapes/'+p.name,caption=motion(key,act,shape))
            grays.append(obj)
            archive.write(p,obj['src'])
        assert len(grays)==13
        for i,case in enumerate(CASES,1):
            name,act,shape=case
            p=out/(f'{i:02}_{act}.mp4')
            checks.append(measure(p))
            movie=dict(name=name,src='motion/'+p.name,caption=motion(*case))
            videos.append(movie)
            archive.write(p,movie['src'])
            rows=list(csv.DictReader((ROOT/('audit%02d.csv'%i)).open()))
            assert len(rows)==72
            for row in rows:
                assert not int(row['intersections']) and float(row['gap_mm'])<36 and float(row['lowest_mm'])>=-.1
                assert float(row['max_step_mm'])<100 and float(row['midpoint_mm'])<16 and float(row['neck_pit_midpoint_mm'])<3
        html=(ROOT/'src/album.html').read_text()
        for token,items in zip(('DATA_HERE','GRAY_HERE','VIDEO_HERE'),[data,grays,videos]):
            html=html.replace(token,json.dumps(items,ensure_ascii=False))
        archive.writestr('index.html',html.encode())
        archive.write(ROOT/'LICENSE','LICENSE')
    with (ROOT/'movie_checks.csv').open('w') as file:
        table=csv.writer(file,lineterminator='\n')
        table.writerow(['file','count','peak_mean_delta_255','peak_area_pct_delta90','large_changes'])
        table.writerows(checks)
    print(dest,dest.stat().st_size)
    assert dest.stat().st_size<=25_000_000
    with zipfile.ZipFile(dest) as archive:assert archive.testzip() is None
if __name__=='__main__':
    (ROOT/'preview').mkdir(exist_ok=True)
    write(ROOT/'preview/robe-medieval-v1.zip')
