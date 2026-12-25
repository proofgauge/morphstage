"""Numerical analysis of private native cap diagnostic masks and paired renders.
No image/asset exports. Python standard library and NumPy only.
python tests/analyze_native_cap_optics.py PRIVATE_OUTPUT
"""
from pathlib import Path
import sys,struct,zlib,json
import numpy as np

def png(path):
    raw=Path(path).read_bytes();assert raw[:8]==b"\x89PNG\r\n\x1a\n"
    at=8;data=[];head=None
    while at<len(raw):
        n,=struct.unpack(">I",raw[at:at+4]);tag=raw[at+4:at+8];payload=raw[at+8:at+8+n]
        crc,=struct.unpack(">I",raw[at+8+n:at+12+n]);assert zlib.crc32(tag+payload)&0xffffffff==crc
        at+=12+n
        if tag==b"IHDR":head=struct.unpack(">IIBBBBB",payload)
        elif tag==b"IDAT":data.append(payload)
        elif tag==b"IEND":break
    w,h,depth,typ,c,f,interlace=head
    assert depth in (8,16) and typ in (2,6) and c==f==interlace==0
    nc=3 if typ==2 else 4;bpp=nc*(depth//8);stride=w*bpp
    raw=zlib.decompress(b"".join(data));assert len(raw)==h*(stride+1)
    pixels=bytearray(h*stride);prev=bytearray(stride);off=0
    for i in range(h):
        filt=raw[off];line=bytearray(raw[off+1:off+stride+1]);off+=stride+1
        if filt==1:
            for j in range(bpp,stride):line[j]=(line[j]+line[j-bpp])&255
        elif filt==2:
            line=bytearray((x+y)&255 for x,y in zip(line,prev))
        elif filt==3:
            for j in range(stride):line[j]=(line[j]+((line[j-bpp] if j>=bpp else 0)+prev[j])//2)&255
        elif filt==4:
            for j in range(stride):
                a=line[j-bpp] if j>=bpp else 0;b=prev[j];c=prev[j-bpp] if j>=bpp else 0
                t=a+b-c;pa,pb,pc=abs(t-a),abs(t-b),abs(t-c)
                p=a if pa<=pb and pa<=pc else b if pb<=pc else c
                line[j]=(line[j]+p)&255
        elif filt!=0:raise ValueError("Unexpected PNG filter; HOLD")
        pixels[i*stride:(i+1)*stride]=line;prev=line
    arr=np.frombuffer(pixels,dtype=np.uint8 if depth==8 else ">u2").reshape(h,w,nc)
    return arr[:,:,:3].astype(float)/((1<<depth)-1),depth

def quant(x):return np.quantile(x,[0.,.1,.5,.9,.95,.99,1.]).tolist()
def luminance(rgb):
    # Display-referred sRGB luminance after the unchanged scene view grade;
    # not a radiometric measurement of the original light.
    lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    return lin@np.array([.2126,.7152,.0722])

def projection(off,on):
    assert off.shape==on.shape and off.ndim==3 and off.shape[2]==3
    hair=on[:,:,0];cap0=off[:,:,1];cap=on[:,:,1];ear0=off[:,:,2];ear=on[:,:,2]
    assert np.max(off[:,:,0])<2/65535 and cap0.sum()>0 and ear0.sum()>0
    # Raw ray-mask channels: R and G/B cannot both be occupied along the
    # same sample ray. Cross-channel AA mixtures are valid.
    overlap_cap=float(np.maximum(hair+cap-1.,0.).max())
    overlap_ear=float(np.maximum(hair+ear-1.,0.).max())
    assert overlap_cap<2./65535 and overlap_ear<2./65535
    crop_edge=float(max(hair[0].max(),hair[-1].max(),hair[:,0].max(),hair[:,-1].max()))
    if crop_edge>1./65535:raise ValueError("Hair mask clipped by frame; HOLD")
    return dict(shape=list(hair.shape),hair_pixel_equivalents=float(hair.sum()),hair_core_pixels=int((hair>=.95).sum()),
      cap_off_px=float(cap0.sum()),cap_on_px=float(cap.sum()),cap_visible_fraction=float(cap.sum()/cap0.sum()),cap_occluded_fraction=float(1.-cap.sum()/cap0.sum()),
      ear_off_px=float(ear0.sum()),ear_on_px=float(ear.sum()),ear_visible_fraction=float(ear.sum()/ear0.sum()),ear_occluded_fraction=float(1.-ear.sum()/ear0.sum()),
      hair_outside_visible_cap_product_fraction=float((hair*(1.-cap0)).sum()/hair.sum()),
      cap_newly_visible_positive_px=float(np.maximum(cap-cap0,0).sum()),ear_newly_visible_positive_px=float(np.maximum(ear-ear0,0).sum()),
      exclusive_channel_excess=[overlap_cap,overlap_ear],crop_edge_hair_max=crop_edge)

def tile_metrics(mask,L,side):
    H,W=mask.shape;n=H//side;m=W//side
    t=mask[:n*side,:m*side].reshape(n,side,m,side)
    valid=t.sum(axis=(1,3))==side*side
    if valid.sum()<8:return dict(side=side,n=int(valid.sum()),HOLD="Insufficient solid hair tiles at unchanged all-pixel >=.95 coverage gate")
    means=[];stats=[];relative=[]
    for x in L:
        y=x[:n*side,:m*side].reshape(n,side,m,side).mean(axis=(1,3))
        z=y[valid];mu=float(z.mean());assert mu>0.
        means.append(z)
        norm=y/mu;relative.append(norm)
        dv=np.concatenate((np.abs(norm[:,1:]-norm[:,:-1])[(valid[:,1:]&valid[:,:-1])],
                           np.abs(norm[1:]-norm[:-1])[(valid[1:]&valid[:-1])]))
        if len(dv)<4:return dict(side=side,n=int(valid.sum()),neighbors=int(len(dv)),HOLD="Insufficient neighbor tiles at unchanged gate")
        stats.append(dict(tile_mean=quant(z),mean=float(mu),cv=float(z.std()/mu),relative_neighbor_abs=quant(dv),
                          highlights_p95_over_median=float(np.quantile(z,.95)/np.median(z))))
    before,repeat,new=means
    abs_noise=np.abs(before-repeat);abs_effect=np.abs(before-new)
    return dict(side=side,n=int(valid.sum()),baseline47=stats[0],baseline48=stats[1],coat47=stats[2],
                baseline_repeat_tile_difference=quant(abs_noise),candidate_pair_tile_difference=quant(abs_effect),
                baseline_repeat_tile_rms=float(np.sqrt(np.mean(abs_noise**2))),
                candidate_pair_tile_rms=float(np.sqrt(np.mean(abs_effect**2))),
                candidate_repeat_seed_missing=True)

def analyze(d):
    d=Path(d);result={}
    for view in ("profile","rear"):
        off,do=png(d/("mask_off_"+view+".png"));on,dn=png(d/("mask_on_"+view+".png"))
        assert do==dn==16
        proj=projection(off,on);mask=on[:,:,0]>=.95
        art=[png(d/(name+"_"+view+".png")) for name in ("baseline_47","baseline_48","coat_47")]
        assert all(x[0].shape==on.shape for x in art)
        L=[luminance(x[0]) for x in art]
        stats=[dict(luma_display_linear=quant(x[mask]),mean=float(x[mask].mean())) for x in L]
        delta=np.abs(L[0]-L[1])[mask];test=np.abs(L[0]-L[2])[mask]
        result[view]=dict(projection=proj,luminance=dict(baseline47=stats[0],baseline48=stats[1],candidate47=stats[2],
            baseline_pixel_repeat_difference=quant(delta),candidate_pair_pixel_difference=quant(test)),
            tiles=[tile_metrics(mask,L,side) for side in (8,16,32)])
    print("CAP_OPTICS_PIXEL_EVIDENCE",json.dumps(result),flush=True)
if __name__=="__main__":
    if len(sys.argv)!=2:raise ValueError("Pass private render output")
    analyze(sys.argv[1])
