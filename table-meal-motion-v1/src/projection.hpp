#include "actor.hpp"
#include <omp.h>
#include <fstream>
#include <vector>

struct Projection{
    V eye,at,look,right,up;
    bool ortho;int w,h;float scale;
    Projection(V o,V a,float span,int w,int h,bool ortho):eye(o),at(a),ortho(ortho),w(w),h(h),scale(w/span){
        look=unit(a-o);right=unit(cross(look,Z));up=cross(right,look);
    }
    V project(V p)const{
        V d=p-eye;float t=dot(d,look);
        float s=ortho?scale:scale/max(t,.01f);
        return {dot(d,right)*s+.5f*w,.5f*h-dot(d,up)*s,t};
    }
    V reconstruct(int i,int j,float z)const{
        return eye+look*z+(right*(i+.5f-w*.5f)+up*(h*.5f-j-.5f))*((ortho?1:z)/scale);
    }
};
struct Buffer{
    Projection c;
    vector<float> depth;
    vector<int> face;
    vector<float> wa,wb;
    bool shadows;
    Buffer(Projection c,bool shadow):c(c),shadows(shadow){
        depth.resize(c.w*c.h,1e5f);
        if(!shadow){face.resize(depth.size(),-1);wa.resize(depth.size());wb.resize(depth.size());}
    }
    void draw(const Mesh &m){
        vector<V> pts(m.v.size());
        for(size_t i=0;i<pts.size();i++)pts[i]=c.project(m.v[i].p);
        for(size_t j=0;j<m.f.size();j++){
            Face f=m.f[j];V a=pts[f.a],b=pts[f.b],d=pts[f.c];
            if(min({a.z,b.z,d.z})<.012f)continue;
            int L=max(0,int(ceilf(min({a.x,b.x,d.x})-.5f))),R=min(c.w-1,int(floorf(max({a.x,b.x,d.x})-.5f)));
            int T=max(0,int(ceilf(min({a.y,b.y,d.y})-.5f))),B=min(c.h-1,int(floorf(max({a.y,b.y,d.y})-.5f)));
            if(R<L||B<T)continue;
            V u=b-a,v=d-a;
            float det=u.x*v.y-u.y*v.x;
            if(abs(det)<1e-8f)continue;
            float ux=v.y/det,uy=-v.x/det,vx=-u.y/det,vy=u.x/det;
            for(int y=T;y<=B;y++){
                float p=ux*(L+.5f-a.x)+uy*(y+.5f-a.y),q=vx*(L+.5f-a.x)+vy*(y+.5f-a.y);
                for(int x=L;x<=R;x++,p+=ux,q+=vx){
                    if(p<0||q<0||p+q>1)continue;
                    int k=x+y*c.w;
                    float h=c.ortho?a.z+p*u.z+q*v.z:1/((1-p-q)/a.z+p/b.z+q/d.z);
                    if(h>=depth[k])continue;
                    depth[k]=h;
                    if(shadows)continue;
                    face[k]=j;wa[k]=c.ortho?p:p*h/b.z;wb[k]=c.ortho?q:q*h/d.z;
                }
            }
        }
    }
    float light(V p)const{
        V v=c.project(p);float u=v.x-.5f,t=v.y-.5f;
        if(u<0||u>=c.w-1||t<0||t>=c.h-1)return 1;
        int x=int(u),y=int(t),i=x+y*c.w;
        float a=v.z-1.38f/c.scale;
        return mix(mix(float(depth[i]>a),float(depth[i+1]>a),fract(u)),
                   mix(float(depth[i+c.w]>a),float(depth[i+c.w+1]>a),fract(u)),fract(t));
    }
};
void place(Mesh &m,int start,V o,float a){
    for(int i=start;i<int(m.v.size());i++){
        auto &v=m.v[i];v.p=o+rotate(v.p,a);v.n=rotate(v.n,a);
    }
}
float film(float x){
    return sat((x*(2.43f*x+.03f))/(x*(2.43f*x+.59f)+.14f));
}
V evaluate(const Mesh &m,Buffer &v,Buffer &shadow,int i,int j,V sun,int mood){
    int k=i+j*v.c.w;
    int id=v.face[k];V p,n,col;int mat;
    bool hall=mood==3;
    if(id<0){
        V start=v.c.ortho?v.c.reconstruct(i,j,0):v.c.eye;
        V ray=v.c.reconstruct(i,j,1)-start;
        if(!hall&&ray.z>-.066f){
            float t=ray.x/max(.02f,abs(ray.y));
            float line=ray.z+.046f-.106f*noise(t*3.1f,6.31f)-.038f*noise(t*9.72f,7.841f);
            if(line>=0)return mix(V{.946f,1.072f,1.19f},V{.265f,.473f,.61f},smooth(line*4.39f));
            if(ray.z>-.036f)return mix(V{.556f,.498f,.412f},V{.373f,.317f,.185f},smooth(-line*11));
        }
        if(ray.z>=-.001f)return {1.24f,1.08f,.886f};
        p=start-ray*(start.z/ray.z);n=Z;mat=hall?StoneTile:Soil;
        float grain=noise(p.x*74,p.y*74),cloud=noise(p.x*.8f,p.y*1.1f);
        if(hall){
            float a=p.x/.891f,b=p.y/.891f;
            float gap=min(abs(fract(a)-.5f),abs(fract(b)-.5f));
            col=rgb(0xa59779)*(.79f+.15f*grain+.13f*cloud+.117f*noise(floorf(a+.5f),floorf(b+.5f)));
            col=col*(.44f+.56f*smooth(gap*162));
            float r=len(p),phi=atan2f(p.x,p.y);
            for(float radius:{1.95f,2.18f,6.71f,6.931f}){
                if(abs(r-radius)<.037f)col=rgb(0x5e4433);
            }
            if((r>1.95f&&r<2.18f)||(r>6.71f&&r<6.931f))col=rgb(sinf(phi*75)>0?0xd2b990:0x705643);
            if(r<1.95f){
                float wave=sin(phi*16)*.14f;
                if(abs(r-1.6f-wave)<.034f||abs(r-.783f+wave)<.028f)col=rgb(0x734938);
            }
        }else{
            float grit=noise(p.x*4,p.y*4);
            col=rgb(0xbd976c)*(.46f+.331f*grain+.31f*cloud+.225f*grit);
            if(mood==1){
                float verge=abs(p.x)-3.2f+.49f*(grit-.5f)+.29f*(cloud-.5f);
                col=mix(col,rgb(0x927841)*(.42f+.76f*grain+.25f*grit),smooth(verge*3.96f));
                col=col*(1-.14f*expf(-sq((abs(p.x)-1.17f)*8)));
            }
            float pebble=smooth((grain-.87f)*8);
            col=col*(1-.33f*pebble);
        }
    }else{
        auto f=m.f[id];
        auto a=m.v[f.a],b=m.v[f.b],c=m.v[f.c];mat=f.mat;
        float u=v.wa[k],w=v.wb[k],z=1-u-w;
        p=a.p*z+b.p*u+c.p*w;
        n=unit(a.n*z+b.n*u+c.n*w);if(dot(n,v.c.eye-p)<0)n=-n;
        col=a.c*z+b.c*u+c.c*w;
        if(a.u>=0&&mat==Garment){
            float phi=(a.u*z+b.u*u+c.u*w)*tau, h=a.v*z+b.v*u+c.v*w;
            float line=abs(sinf(phi)+.074f*cosf(phi));
            if(line<.093f&&h>.596f)col=col*.845f;
            if((h<.092f&&h>.056f)||(h>.521f&&h<.555f))col=col*.611f;
            float grain=.921f+.079f*cosf(phi*29+5*h);
            col=col*grain;
        }
        if(mat==StoneTile)col=col*(.91f+.18f*noise(36*p.x+16*p.z,42*p.y+17*p.z));
        if(mat==Frame)col=col*(.726f+.52f*noise(61*p.x+4*p.z,72*p.y+8*p.z));
        if(mat==Garment||mat==Hair||mat==Flesh)col=col*(.942f+.116f*noise(178*(p.x+p.y),156*p.z));
    }
    float l=shadow.light(p),nl=sat(dot(n,sun));
    V ambient=hall?V{.427f,.476f,.556f}:V{.49f,.536f,.64f};
    V direct=hall?V{1.033f,.956f,.789f}:V{1.57f,1.32f,1.07f};
    if(hall){
        float beams=.5f+.5f*cosf(.998f*p.x-1.68f*p.y-.61f*p.z);
        direct=direct*(.57f+.44f*beams);
    }
    if(mat==FRUIT)col=col*(.789f+.43f*noise(417*p.x+25*p.y,391*(p.z+p.y)));
    if(mat==Trim)col=col*(.963f+.071f*noise(281*p.x+17*p.y,309*p.z+51*p.y));
    float h=.603f+.237f*n.z+.112f*nl;
    V color=col*(ambient*h+direct*(l*nl));
    if(mat==Trim){
        V view=unit(v.c.eye-p);
        color+=V{.48f,.46f,.39f}*powf(sat(dot(n,unit(view+sun))),57.f)*l;
        color+=V{.046f,.064f,.093f}*sq(1-sat(dot(n,view)));
    }
    if(mat==Flesh)color+=col*V{.181f,.091f,.048f}*(1-l*.7f);
    if(mat==Hair)color+=V{.037f,.028f,.021f}*(.31f+.69f*nl)*l;
    if(hall)color=color*(1-.29f*smooth((len(p-v.c.at)-3.4f)*.109f));
    else color=mix(color,V{.934f,.741f,.51f},sat((len(p-v.c.at)-5.31f)*(mood==3?.0038f:.0062f)));
    if(mat==Garment||mat==Hair||mat==Flesh){
        float edge=1-abs(dot(n,unit(v.c.eye-p)));
        color+=V{.196f,.114f,.069f}*sq(edge)*sat(dot(n,unit(V{.53f,1,.8f})));
    }
    return color;
}
struct Lens{V eye,at;float span;float ortho;};
