"""Private aggregate-only audit of official ISSA v4 anonymous numeric measurements.
No photos, demographic labels, subject/row values in output, data redistribution,
material changes, or direct SCI->diffuse albedo conversion. Offline by default.
"""
from __future__ import annotations
import argparse,hashlib,io,json,math,zipfile,collections
from pathlib import Path
import numpy as np
import openpyxl
EXPECTED_BYTES=9320520
EXPECTED_SHA256="7396aa7608f1a6f91ec70bf8f8421252a9d81f71a2bca066eb7e98155b9d1161"
EXPECTED_MD5="67e15398f96dd9af08b5d209d2522e19"
N_RECORDS=15256
# Predeclared potential nose-tip relative-to-cheek direction, motivated
# by Kim 2023 ordinal vascularity measurements. No other region search.
LOC_REF=2
LOC_PROBE=9
MIN_STUDY_N=30
def checked(b):
    if len(b)!=EXPECTED_BYTES or hashlib.sha256(b).hexdigest()!=EXPECTED_SHA256 or hashlib.md5(b).hexdigest()!=EXPECTED_MD5:
        raise ValueError("Expected exact public numeric ISSA v4 source")
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        # No extraction or execution: only an existing read-only workbook parser.
        if len(z.infolist())>100 or sum(q.file_size for q in z.infolist())>200_000_000 or any(q.flag_bits&1 for q in z.infolist()):
            raise ValueError("Unexpected archive structure")
    return openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True,keep_links=False,keep_vba=False)
def quant(a):
    a=np.asarray(a,dtype=np.float64)
    return dict(n=len(a),mean=np.mean(a,axis=0).tolist(),median=np.median(a,axis=0).tolist(),p10=np.quantile(a,.1,axis=0).tolist(),
        p90=np.quantile(a,.9,axis=0).tolist(),positive_a_fraction=float((a[:,1]>0).mean()),zero_a_fraction=float((a[:,1]==0).mean()),
        mean_delta_e76=float(np.linalg.norm(a,axis=1).mean()),median_delta_e76=float(np.median(np.linalg.norm(a,axis=1))))
def bootstrap_mean_a(a):
    # Fixed 2000 participant-level draws, with-replacement; no individual output.
    a=np.asarray(a,np.float64)[:,1];n=len(a);rnd=np.random.default_rng(20261225);means=[]
    for k in range(0,2000,100):
        i=rnd.integers(0,n,(100,n));means.extend(a[i].mean(1).tolist())
    return np.quantile(means,[.025,.975]).tolist()
def aggregate_bytes(b):
    return aggregate_workbook(checked(b),N_RECORDS)
def aggregate_workbook(w,expected_records):
    # The public entry point above always verifies exact source bytes.
    # This helper can also be exercised by a synthetic nonhuman workbook.
    try:
        assert w.sheetnames==["Coding Scheme","ISSA"]
        coding={q[0]:q[1] for q in w["Coding Scheme"].iter_rows(values_only=True) if isinstance(q[0],str) and isinstance(q[1],str) and len(q[0])<=2 and q[0].isalpha()}
        assert coding["B"]=="Origin of data" and coding["C"]=="Subject number" and coding["G"]=="Body location" and coding["I"]=="SPIN"
        # Coding scheme plus workbook declared CIE colorimetric columns.
        # Print only schema metadata, never demographic/participant entries.
        headers=[]
        for q in w["ISSA"].iter_rows(min_row=1,max_row=12,values_only=True):
            headers.append([v if isinstance(v,str) and v.strip().lower().replace(" ","").replace("*","") in ("x","y","z","l","a","b","c","h","u\u2019","v\u2019","u\u0027","v\u0027") else None for v in q[57:69]])
        norm=lambda x: str(x).strip().lower().replace(" ","").replace("′","'").replace("*","")
        labcols=None
        for q in headers:
            if all(x in [norm(v) for v in q] for x in ("l","a","b")):
                labcols=[57+[norm(v) for v in q].index(k) for k in ("l","a","b")];break
        if labcols is None:
            # Official descriptor BF:BQ order includes X,Y,Z,x,y,L*,a*,b*...
            c=[coding.get(x) for x in ("BK","BL","BM")]
            if all(norm(v)==k for v,k in zip(c,("l","a","b"))):labcols=[62,63,64]
        if labcols is None:
            print("ISSA_SCHEMA_ONLY",json.dumps(dict(color_headers=headers,coding_color={k:v for k,v in coding.items() if k.startswith("B")}),sort_keys=True),flush=True)
            raise ValueError("Unable to verify actual Lab column names; do not guess")
        print("ISSA_SCHEMA",json.dumps(dict(lab_col_indices_zero_based=labcols,record_count_expected=expected_records),sort_keys=True),flush=True)
        obs={};n=0;loccounts=collections.Counter();modes=collections.Counter();pair_conditions=set()
        for q in w["ISSA"].iter_rows(values_only=True):
            origin,subject,loc,ins,mode=q[1],q[2],q[6],q[7],q[8]
            if not (isinstance(origin,(int,float)) and 1<=origin<=11 and isinstance(loc,(int,float)) and 1<=loc<=12 and subject is not None):
                continue
            if not all(math.isfinite(float(q[i])) for i in labcols):raise ValueError("Missing Lab measurement")
            n+=1;loccounts[int(loc)]+=1;modes[str(mode)]+=1
            if int(loc) not in (LOC_REF,LOC_PROBE):continue
            # Match same anonymized subject within source study and exact
            # instrument/mode/wavelength settings; never consult E,D,F labels.
            key=(int(origin),str(subject),str(ins),str(mode),q[9],q[10],q[11])
            pair_conditions.add((str(ins),str(mode),q[9],q[10],q[11]))
            obs.setdefault(key,{}).setdefault(int(loc),[]).append([float(q[i]) for i in labcols])
        if n!=expected_records:raise ValueError(f"Unexpected actual data record count {n}")
        by=collections.defaultdict(list);paired=[];repeat=0
        modepairs=collections.Counter()
        for key,r in obs.items():
            if LOC_REF not in r or LOC_PROBE not in r:continue
            # If the authors have bilateral repeated sites, average within
            # subject/site first so each subject receives one vote.
            if len(r[LOC_REF])>1 or len(r[LOC_PROBE])>1:repeat+=1
            delta=np.mean(r[LOC_PROBE],axis=0)-np.mean(r[LOC_REF],axis=0)
            paired.append(delta);by[key[0]].append(delta);modepairs[key[3]]+=1
        allstats=quant(paired);allstats["paired_mean_a_95ci"]=bootstrap_mean_a(paired)
        summary={};direction_ok=True
        for study,rows in sorted(by.items()):
            # Only source-study anonymous aggregates (n>=30); no names or
            # participant demographics, no report of individual points.
            if len(rows)<MIN_STUDY_N:continue
            s=quant(rows);s["mean_a_95ci"]=bootstrap_mean_a(rows)
            s["positive_mean_and_ci"]=bool(s["mean"][1]>0 and s["mean_a_95ci"][0]>0)
            direction_ok&=s["positive_mean_and_ci"]
            summary[str(study)]=s
        assert len(summary)>0
        # A total-light instrument measurement is not a diffuse albedo.
        # This independent gate must be satisfied by source measurements,
        # not by making the rendered contrast smaller. No SCI->diffuse conversion.
        diffuse_identified=bool(modepairs) and all(k in ("SCE","SPEX") for k in modepairs)
        out=dict(total_records=n,mode_counts=dict(modes),site_counts={"cheek":loccounts[LOC_REF],"nose_tip":loccounts[LOC_PROBE]},
            paired_conditions=sorted([list(x) for x in pair_conditions],key=str),paired_subject_measurement_keys=len(paired),
            repeated_site_averaged_subject_keys=repeat,pair_mode_counts=dict(modepairs),pooled=allstats,
            anonymous_study_aggregates_n_ge_30=summary,small_study_reports_omitted=sum(len(x)<MIN_STUDY_N for x in by.values()),
            necessary_direction_consistent=bool(direction_ok and allstats["paired_mean_a_95ci"][0]>0),
            necessary_diffuse_or_specular_excluded_measurement=diffuse_identified,
            necessary_matching_face_surface_area_identified=False,
            necessary_conditions_pass=False, # point-only dataset cannot identify the full optical mask
            output_anonymous_aggregate_only=True,raw_data_retained_or_published=False,material_candidate_instantiated=False)
        print("ISSA_PAIRED_AGGREGATE",json.dumps(out,sort_keys=True),flush=True)
        return out
    finally:
        w.close()
def synthetic_test():
    # Nonhuman fixtures only. Both studies have opposite signed differences,
    # repeated site observations are averaged within one participant key.
    book=openpyxl.Workbook();meta=book.active;meta.title="Coding Scheme";tab=book.create_sheet("ISSA")
    for k,v in (("B","Origin of data"),("C","Subject number"),("G","Body location"),("I","SPIN")):meta.append([k,v])
    for i in range(11):tab.append([None]*69)
    h=[None]*69;h[62:65]=["L*","a*","b*"];tab.append(h)
    n=0
    for s in (1,2):
        for j in range(32):
            for loc,rep in ((2,0),(9,0),(9,1)) if j==0 else ((2,0),(9,0)):
                q=[None]*69;q[0]=n+1;q[1]=s;q[2]=j+1;q[6]=loc;q[7]="SP";q[8]="SCI";q[9:12]=[400,700,10]
                q[62:65]=[50.+(2 if loc==9 and s==1 else -1 if loc==9 else 0),
                           12.+(1.5 if loc==9 and s==1 else -.5 if loc==9 else 0),
                           18.+(-.3 if loc==9 and s==1 else .2 if loc==9 else 0)]
                tab.append(q);n+=1
    r=aggregate_workbook(book,n)
    assert r["paired_subject_measurement_keys"]==64 and r["repeated_site_averaged_subject_keys"]==2
    assert abs(r["pooled"]["mean"][1]-.5)<1e-12 and not r["necessary_direction_consistent"]
    assert not r["necessary_diffuse_or_specular_excluded_measurement"] and not r["necessary_conditions_pass"]
    print("ISSA_SYNTHETIC_UNIT_ONLY_PASS: exact source participant parser not executed on real records",flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("xlsx",type=Path,nargs="?");p.add_argument("--synthetic-test",action="store_true");a=p.parse_args()
    if a.synthetic_test:
        if a.xlsx is not None:raise ValueError("Choose synthetic test or actual exact public workbook")
        synthetic_test()
    else:
        if a.xlsx is None:raise ValueError("Provide exact local public dataset")
        aggregate_bytes(a.xlsx.read_bytes())
if __name__=="__main__":main()
