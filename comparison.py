"""Join the two mesh measurements with their declared external reference."""
from pathlib import Path
import csv,sys,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from landmarks import HOME,REFS,stats

LABEL=dict(zy_zy='頬骨の幅',go_go='下あごの角の幅',en_en='目頭の間',
           en_ex_R='右目の長さ',en_ex_L='左目の長さ',ex_ex='目尻の間',
           ch_ch='口の幅',al_al='鼻の幅',tr_g='生え際から眉間',g_sn='眉間から鼻の下',
           sn_gn='鼻の下からあご下端',ar_go_me_R='右下顎角',ar_go_me_L='左下顎角',
           pg_sn='あご先の前後',ls_sn='上唇の前後',li_sn='下唇の前後')
def table(path):
    with Path(path).open(encoding='utf-8-sig') as f:rows=list(csv.DictReader(f))
    assert len(rows)==36 and len({r['id'] for r in rows})==36
    return {r['id']:r for r in rows}
def pair(old,new,out):
    a=table(old);b=table(new);assert set(a)==set(b)
    bad=[0,0];n=0
    with out.open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f)
        w.writerow(['id','sex','age','項目','metric','unit','v5','v6','人の平均','標準偏差','下限_2SD','上限_2SD','v5_z','v6_z','v5_外れ','v6_外れ','出典','生え際'])
        for k,r in a.items():
            s=b[k];sex=r['sex']
            assert all(r[t]==s[t] for t in ('age','sex','tr_basis'))
            for name,ref in REFS.items():
                m,h=stats(sex,name);x,y=[float(u[name]) for u in (r,s)]
                z=[(t-m)/h for t in (x,y)]
                for j,row in enumerate([r,s]):
                    assert abs(z[j]-float(row[name+'_z']))<.00002
                    bad[j]+=int(abs(z[j])>2.)
                w.writerow([k,sex,r['age'],LABEL[name],name,ref['unit'],x,y,m,h,round(m-2*h,4),round(m+2*h,4),
                           r[name+'_z'],s[name+'_z'],*[int(abs(t)>2) for t in z],ref[sex+'_source'],r['tr_basis'] if name=='tr_g' else ''])
                n+=1
    print(n,bad)
    assert not bad[1] and n==576
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('before','after','out'):p.add_argument(k,type=Path)
    a=p.parse_args();pair(a.before,a.after,a.out)
