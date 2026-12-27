// CPU orthographic rasterizer. No geometry changes after collision checks.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
using namespace std;
struct V {
    float x,y,z;
    V operator*(float b) const{return {x*b,y*b,z*b};}
    V operator*(V b) const{return {x*b.x,y*b.y,z*b.z};}
    V operator+(V b) const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    V unit()const{return *this*(1.f/sqrtf(max(1e-20f,dot(*this))));}
};
float sat(float x){return clamp(x,0.f,1.f);}
float ease(float x){x=sat(x);return x*x*(3-2*x);}
float lerp(float a,float b,float t){return a+(b-a)*t;}
float grain(int x,int y){
    uint32_t s=uint32_t(x)*1588635695u+uint32_t(y)*1117695901u;
    s^=s>>15;s*=0x68e31da4u;s^=s>>13;
    return float(s>>8)/16777216.f;
}
float noise(float x,float y){
    int i=floorf(x),j=floorf(y);
    return lerp(lerp(grain(i,j),grain(i+1,j),ease(x-i)),
                lerp(grain(i,j+1),grain(i+1,j+1),ease(x-i)),ease(y-j))-.5f;
}
struct Fiber {
    V dye;
    float sheen;
};
// UV is in material metres. Use alternating weft and warp with slubs,
// filtering the individual picks according to projected yarn width.
Fiber yarn(float u,float v,float pitch,V dye,int material,float wear){
    if(material==9){
        float n=.21f*noise(u*7,v*8)+.31f*noise(u*29,v*30)+.32f*noise(u*90,v*94);
        float detail=ease((.015f-pitch)/.011f);
        return {dye*(1+n+detail*.33f*noise(u*224,v*242)),.022f};
    }
    if(material==10){
        float p=noise(u*2.4f,v*1.6f);
        float g=noise(u*113.f,v*111.f);
        float n=.33f*p+.36f*noise(u*25,v*27)+g*.41f-.51f*ease((g-.262f)*7);
        return {dye*max(.12f,1+n),.015f};
    }
    if(material==0)return {dye,.02f};
    if(material==5){
        // Flatten tilted wire rings. Two rows per repeat, side by side
        // with a half pitch offset; the front row covers the rear arc.
        float prominence=ease((.00225f-pitch)/.00155f);
        float ox=noise(u*13,v*19)+.44f*noise(u*67,v*78);
        float value=.728f;
        if(prominence>0){
            float U=u/.00645f+.056f*noise(u*89,v*63),VV=v/.00384f+.047f*noise(u*125,v*110);
            float relief=.066f,depth=-1.5f;
            // Evaluate all neighbouring tilted tori. Resolve their front
            // surface in depth, including the inclined wires at crossings.
            for(int j=-1;j<=1;j++){
                int row=int(floor(VV+.5f))+j;
                float sign=(row&1)?1.f:-1.f;
                float cx=U-.5f*(row&1);
                float cy=(VV-row)*1.41f;
                for(int l=0;l<2;l++){
                    int col=int(floorf(cx))+l;
                    float seed=grain(row,col);
                    float x=(cx-col)*2.12f+cy*(.24f*sign+.17f*(seed-.5f));
                    float y=cy+(.039f*seed-.019f);
                    float leng=sqrtf(x*x+y*y);
                    float d=(leng-(.89f+.051f*seed))/.185f;
                    if(abs(d)>=1)continue;
                    float nz=sqrtf(1-d*d);
                    float z=.31f*sign*y+.19f*nz;
                    if(z<depth)continue;
                    float k=sat(.39f+.4f*nz-.75f*d*(.67f*x+.64f*y));
                    float shine=powf(k,9.f);
                    float lit=.18f+1.1f*k+1.13f*shine+.15f*seed;
                    relief=lerp(relief,lit,ease(nz*3.1f));depth=z;
                }
            }
            value=lerp(value,relief,prominence);
        }
        V rust=V{.115f,.064f,.022f}*ease((ox-.268f)*6);
        // Fine structure recedes into the broad, cool steel reflection.
        float mottled=.106f*noise(u*107,v*96)*ease((.009f-pitch)/.005f);
        return {dye*V{.83f,.886f,.974f}*(value*(1+.274f*ox+mottled))+rust*.37f,.31f};
    }
    if(material==4||material==6){
        float tarnish=noise(u*17,v*26)+.48f*noise(u*89,v*120);
        float dent=noise(u*427,v*376);
        float patina=ease((tarnish-.198f)*6.3f);
        return {dye*(.93f+.41f*tarnish+.16f*dent-.62f*patina)
               +V{.062f,.019f,.004f}*patina,material==4?.48f:.44f};
    }
    if(material==7)return {dye*(.96f+.23f*noise(u*126,v*8)+.19f*noise(u*457,v*24)),.12f};
    if(material==8)return {dye,2.f};
    if(material==3){
        float vein=1-ease(17*fabsf(noise(u*142,v*73)));
        float crack=vein*ease((.19f+noise(u*24,v*53))*3);
        return {dye*(1+.25f*noise(u*108,v*108)-.52f*crack)+V{.088f,.059f,.026f}*wear,.16f};
    }
    float wool=material==1?1.f:.65f;
    float n=.09f*noise(u*24,v*27)+.10f*noise(u*70,v*83);
    float detail=ease((.0022f-pitch)/.0017f);
    float strand=ease((.0010f-pitch)/.00078f);
    if(detail>0)n+=detail*(.18f*noise(u*380,v*338)+.18f*noise(u*930,v*952));
    if(strand>0){
        float a=u*725/wool+.23f*noise(v*56,u*264)+.09f*noise(v*158,u*250);
        float b=v*803/wool+.27f*noise(u*71,v*318)+.07f*noise(u*195,v*210);
        int i=floorf(a),j=floorf(b);
        float x=(a-i-.5f)*2,y=(b-j-.5f)*2;
        float warp=1-x*x*(1.09f+.69f*noise(i*9,v*68));
        float weft=1-y*y*(1.1f+.77f*noise(u*50,j*11));
        bool top=(i+j)&1;
        float over=top?warp:weft,under=top?weft:warp;
        float h=max(over,.57f*under);
        n+=strand*(.89f*(h-.69f)+.15f*(top?x:y)+.26f*(top?grain(i,87):grain(89,j))-.13f
                  +.29f*noise(u*3800,v*4200));
    }
    if(wear>0){
        float fray=noise(u*310,v*77)+.65f*noise(u*540,v*442);
        n+=wear*(.21f+.63f*fray+strand*.34f*noise(u*1400,v*152));
        dye=dye+V{.084f,.067f,.049f}*(wear*sat(.49f+fray));
    }
    return {dye*max(.12f,1+n*wool),.22f*wool};
}
struct Pixel {V normal,albedo;float sheen;};
struct View {
    int w,h;
    float scale;
    float pixel=1.f;
    vector<float> depth;
    vector<Pixel> pixels;
    View(int w,int h,float size,bool shadow):w(w),h(h),scale(h/size),depth(w*h,-1e5f),pixels(shadow?0:w*h){}
    V project(V v)const{return {w*.5f+scale*v.x,h*.5f-scale*v.y,v.z};}
    void tri(V* p,V* norm,V* color,V* attr,int* f,int id){
        V a=project(p[f[0]]),b=project(p[f[1]]),c=project(p[f[2]]);
        int x0=max(0,int(ceilf(min({a.x,b.x,c.x})))),x1=min(w-1,int(max({a.x,b.x,c.x})));
        int y0=max(0,int(ceilf(min({a.y,b.y,c.y})))),y1=min(h-1,int(max({a.y,b.y,c.y})));
        if(x1<x0||y1<y0)return;
        V e=b-a,g=c-a;
        float den=e.x*g.y-e.y*g.x;
        if(fabsf(den)<1e-8f)return;
        float pitch=0;
        if(attr){
            V d=attr[1]-attr[0],l=attr[2]-attr[0];
            pitch=pixel*sqrtf(fabsf((d.x*l.y-d.y*l.x)/den));
        }
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
            float i=((x-a.x)*g.y-(y-a.y)*g.x)/den,j=(e.x*(y-a.y)-e.y*(x-a.x))/den;
            if(i<-.000001f||j<-.000001f||i+j>1.000001f)continue;
            int idx=y*w+x;
            float z=a.z+e.z*i+g.z*j;
            if(z<=depth[idx])continue;
            depth[idx]=z;
            if(!attr)continue;
            auto read=[&](V* v){return v[f[0]]*(1-i-j)+v[f[1]]*i+v[f[2]]*j;};
            V n=read(norm).unit();
            if(n.z<0)n=n*(-1);
            V uv=attr[0]*(1-i-j)+attr[1]*i+attr[2]*j;
            auto wool=yarn(uv.x,uv.y,pitch,read(color),id,uv.z);
            pixels[idx]={n,wool.dye,wool.sheen};
        }
    }
};
struct Light {
    V l,h,v;
    View d;
    Light(V axis,int size,float span=3.35f):l(axis.unit()),h(V{0,1,0}.cross(l).unit()),v(l.cross(h)),d(size,size,span,true){}
    V map(V p)const{return {h.dot(p),v.dot(p),l.dot(p)};}
    float shade(V p,V n,V* disk,int count,float softness)const{
        V q=d.project(map(p));
        float bias=.0017f+.0018f*(1-sat(n.dot(l)));
        float pen=0,hit=0;
        for(int i=0;i<10;i++){
            int x=roundf(q.x+disk[i].x*13),y=roundf(q.y+disk[i].y*13);
            if(x<0||x>=d.w||y<0||y>=d.h)continue;
            float off=d.depth[y*d.w+x]-q.z;
            if(off>bias){pen+=off;hit++;}
        }
        float blur=1.15f+min(.078f,softness*pen/max(1.f,hit))*d.scale;
        float shadow=0;
        for(int i=0;i<count;i++){
            float dx=disk[i].x*blur,dy=disk[i].y*blur;
            int x=roundf(q.x+dx),y=roundf(q.y+dy);
            if(x<0||x>=d.w||y<0||y>=d.h)continue;
            float dep=d.depth[y*d.w+x]-q.z;
            shadow+=sat((dep-bias-.38f*disk[i].z*blur/d.scale)*480);
        }
        return 1.f-shadow/count;
    }
};
extern "C" void render(int w,int h,float size,float mid,float tilt,int quality,int nv,V* pts,V* color,
                        int nf,int* faces,V* attr,int* mat,unsigned char *out,int mode,int count,V* fires){
    // Four subpixel samples for stills keep the fine selvages legible.
    // Retain the final pixel footprint for the yarn filter.
    if(quality){w*=2;h*=2;}
    View base(w,h,size,false);
    if(quality)base.pixel=2.f;
    float reach=mode==0?3.35f:max(5.8f,size*float(w)/h+.52f);
    Light key({-.83f,mode==1?.94f:.76f,.47f},quality==1?2048:1152,reach),rim({.80f,.63f,-.62f},1024,reach);
    vector<V> normals(nv),a(nv),b(nv);
    for(int i=0;i<nv;i++){a[i]=key.map(pts[i]);b[i]=rim.map(pts[i]);}
    for(int j=0;j<nf;j++){
        int *f=faces+3*j;
        V x=pts[f[0]],y=pts[f[1]],z=pts[f[2]],n=(y-x).cross(z-x).unit();
        for(int k=0;k<3;k++)normals[f[k]]=normals[f[k]]+n;
        key.d.tri(a.data(),nullptr,nullptr,nullptr,f,0);
        rim.d.tri(b.data(),nullptr,nullptr,nullptr,f,0);
    }
    for(auto& n:normals)n=n.unit();
    for(int j=0;j<nf;j++)base.tri(pts,normals.data(),color,attr+j*3,faces+j*3,mat[j]);
    V disk[128],ao[128];
    int ns=quality==2?8:(quality?28:16);
    for(int i=0;i<ns;i++){
        float k=(i+.5f)/ns,t=i*2.39996323f;
        disk[i]=V{cosf(t),sinf(t),1}*sqrtf(k);
        ao[i]=V{cosf(t),sinf(t),1}*(.004f+k*k*.118f);
    }
    float ct=cosf(tilt),st=sinf(tilt);
    V half=(key.l+V{0,0,1}).unit(),fill=V{.78f,.23f,.8f}.unit();
    vector<V> row(quality?w/2:0);
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        int idx=y*w+x;
        float px=(x-w*.5f)/base.scale,py=(h*.5f-y)/base.scale,z=base.depth[idx];
        V light;
        if(z<-99){
            float k=sat(.22f+.73f*y/h-.33f*px*px);
            float floor=(-mid-py*ct)/max(st,.001f);
            float sh=1;
            if(fabsf(floor)<1.85f){
                V fp={px,py,floor};
                sh=1-.33f*(1-key.shade(fp,{0,ct,st},disk,ns,.21f))*ease(1.84f-fabsf(floor));
                sh*=1-.36f*expf(-px*px*5-floor*floor*12);
            }
            light=(V{.055f,.067f,.078f}+V{.305f,.27f,.214f}*k)*sh;
            if(mode==1){
                float h1=py+mid-.67f, n1=.49f*noise(px*.97f,2)+.137f*noise(px*5,7)+.034f*noise(px*26,16);
                float n2=.66f*noise(px*1.06f,77)+.12f*noise(px*6,19)+.025f*noise(px*40,97);
                if(h1<n1)light=V{.44f,.355f,.241f}*(.78f+.28f*noise(px*12,py*24)) +V{.095f,.114f,.125f};
                else if(h1<n2+.31f)light=V{.52f,.48f,.384f}*(1+.08f*noise(px*11,py*17));
                else{
                    float h=ease(.76f*(h1-.25f));
                    float thin=.044f*noise(px*1.7f,py*18)+.09f*noise(px*1.1f,py*6);
                    light=V{.326f,.51f,.675f}*h+V{.98f,.85f,.677f}*(1-h)+V{1,1,1}*thin;
                }
            }
            if(mode==2)light=V{.016f,.038f,.08f}*(1-.58f*sat(py));
        }else{
            V p{px,py,z};
            Pixel pix=base.pixels[idx];
            V n=pix.normal;
            float occ=0;
            for(int j=0;j<ns;j++){
                V q=ao[j];
                int u=roundf(x+q.x*base.scale),v=roundf(y+q.y*base.scale);
                if(u<0||u>=w||v<0||v>=h)continue;
                V r={(u-x)/base.scale,(y-v)/base.scale,base.depth[v*w+u]-z};
                float len=sqrtf(r.dot(r));
                occ+=sat((r.dot(n)-.00065f)/max(.0001f,len)-.075f)*sat(1-len*5.5f);
            }
            float ambient=expf(-4.6f*occ/ns);
            float main=key.shade(p,n,disk,ns,.125f);
            float back=rim.shade(p,n,disk,ns/2,.09f);
            float front=sat(.04f+.96f*n.dot(key.l))*main;
            float edge=sat(n.dot(rim.l))*back;
            V diffuse=V{.20f,.205f,.224f}*(.93f+.45f*n.y)+V{.19f,.208f,.248f}*sat(n.dot(fill));
            diffuse=diffuse+V{1.58f,1.31f,1.05f}*front+V{1.14f,.91f,.66f}*edge;
            float spec=powf(sat(n.dot(half)),pix.sheen>.4f?40:13)*main;
            float fuzz=powf(1-n.z,3)*pix.sheen;
            V reflection=V{1.f,.865f,.716f}*(fuzz*(.12f+.57f*edge+.19f*front)+spec*(pix.sheen>.4f?.38f:.013f));
            light=(diffuse*pix.albedo+reflection)*ambient;
            if(mode==1){
                float aerial=ease((-z-1.1f)*.23f);
                light=light*V{1.044f,1.012f,1.f}*V{1.f,.997f,.949f}*(1-.48f*aerial)+V{.71f,.677f,.578f}*(.48f*aerial);
            }
            if(mode==2){
                V pool{0,0,0};
                for(int f=0;f<count;f++){
                    V delta=fires[f]-p;
                    float dist=delta.dot(delta),k=sat(.04f+n.dot(delta.unit()));
                    float bright=.47f*(.052f+k)/(dist+.076f);
                    V halfDir=(delta.unit()+V{0,0,1}).unit();
                    float spot=powf(sat(n.dot(halfDir)),36)*pix.sheen*.52f;
                    pool=pool+V{1.f,.42f,.119f}*((pix.albedo+V{1,1,1}*spot)*bright);
                }
                light=((V{.041f,.073f,.151f}*(1.13f+.53f*n.y)+V{.33f,.53f,.8f}*edge)*pix.albedo+pool)*ambient;
            }
            if(pix.sheen>1.2f)light=pix.albedo*V{3.4f,2.1f,.88f};
        }
        if(mode==2)for(int f=0;f<count;f++){
            V loc=fires[f];
            if(z>loc.z+.24f)continue;
            float d=(loc.x-px)*(loc.x-px)+(loc.y-py)*(loc.y-py);
            light=light+V{.67f,.22f,.035f}*(.0027f/(d+.005f));
        }
        if(quality){
            auto& value=row[x/2];
            if(!(x%2)&&!(y%2))value={0,0,0};
            value=value+light;
            if(!(x%2)||!(y%2))continue;
            idx=(y/2)*(w/2)+(x/2);
            light=value*.25f;
        }
        auto byte=[](float c){float l=c<.73f?c:1-.27f*expf((.73f-c)/.27f);return uint8_t(255*powf(sat(l),.455f)+.5f);};
        out[idx*3]=byte(light.x);out[idx*3+1]=byte(light.y);out[idx*3+2]=byte(light.z);
    }
}
