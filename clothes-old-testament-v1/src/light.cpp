// Linear RGB still renderer for portable glTF geometry. Embree 4, CPU, no filters.
#include <embree4/rtcore.h>
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <vector>

using std::min;
using std::max;
using std::sqrt;
struct V {
    float x,y,z;
    V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
    V operator*(float b) const {return {x*b,y*b,z*b};}
    V operator*(V b) const {return {x*b.x,y*b.y,z*b.z};}
    float dot(V b) const {return x*b.x+y*b.y+z*b.z;}
    V cross(V b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    float len2() const {return dot(*this);}
    V unit() const {return *this*(1/sqrt(max(1.e-22f,len2())));}
};
struct Vertex {V p,n,t; float w,u,v; V color;};
struct Triangle {unsigned a,b,c,m;};
struct Light {V p; float power;};
struct Tex {
    int n;
    unsigned char* data;
    V operator()(float x,float y) const {
        x=(x-floorf(x))*n-.5f;
        y=(y-floorf(y))*n-.5f;
        int a=floorf(x),b=floorf(y);
        x-=a; y-=b;
        int i=a<0?n-1:a,j=b<0?n-1:b;
        int I=a+1==n?0:a+1,J=b+1==n?0:b+1;
        auto read=[&](int u,int v) {
            auto p=data+(u+v*n)*3;
            return V{float(p[0]),float(p[1]),float(p[2])};
        };
        return ((read(i,j)*(1-x)+read(I,j)*x)*(1-y)+(read(i,J)*(1-x)+read(I,J)*x)*y)*(1.f/255);
    }
};
struct Mat {int base,normal,emission;float rough,metal;};
static std::vector<Tex> tex;
extern "C" void reset(){ tex.clear(); }
static RTCDevice device=nullptr;
static RTCScene scene=nullptr;
static Vertex* verts;
static Triangle* tris;
static Mat* mats;
static Light* lights;
static int nlight;
extern "C" void texture(int n,unsigned char* data){
    tex.push_back({n,data});
}
extern "C" void setup(int nv,Vertex* v,int nt,Triangle* t,Mat* m,int nl,Light* ls){
    if(!device) device=rtcNewDevice("threads=4");
    if(scene) rtcReleaseScene(scene);
    scene=rtcNewScene(device);
    verts=v; tris=t; mats=m; lights=ls; nlight=nl;
    auto geom=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(geom,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(Vertex),nv);
    rtcSetSharedGeometryBuffer(geom,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,t,0,sizeof(Triangle),nt);
    rtcCommitGeometry(geom);
    rtcAttachGeometry(scene,geom);
    rtcReleaseGeometry(geom);
    rtcCommitScene(scene);
}
static RTCRay ray(V p,V d,float limit){
    return {p.x,p.y,p.z,.00015f,d.x,d.y,d.z,0,limit,~0u,0,0};
}
static bool clear(V p,V d,float limit){
    RTCRay r=ray(p,d,limit);
    rtcOccluded1(scene,&r);
    return r.tfar>=0;
}
extern "C" int visible(V* p,V* d,float limit){return clear(*p,*d,limit);}
static float rng(unsigned& seed){
    seed^=seed<<13; seed^=seed>>17; seed^=seed<<5;
    return (seed>>8)*(1.f/16777216.f);
}
static V randomBall(unsigned& s){
    return {rng(s)-.5f,rng(s)-.5f,rng(s)-.5f};
}
static V linear(V c){
    return c*c*(V{.77f,.77f,.77f}+c*.23f);
}
struct Params {
    V eye,forward,right,up,sun,key,ambient,sky;
    float lamp,fire,emission,exposure;
};
static V shade(Params& l,V d,unsigned& seed,int ao,int k,int spp){
    RTCRayHit rh{};
    rh.ray=ray(l.eye,d,125.f);
    rh.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene,&rh);
    if(rh.hit.geomID==RTC_INVALID_GEOMETRY_ID){
        float z=max(0.f,min(1.f,d.z));
        float near=0;
        if(d.z<-.0001f){
            V q=l.eye+d*(-l.eye.z/d.z);
            if(q.len2()<7.f){
                near=expf(-q.len2()*2.1f);
                if(!clear(q+V{0,0,.0003f},(l.sun+randomBall(seed)*.235f).unit(),3))near+=.4f;
            }
        }
        return l.sky*((.8f-.5f*d.z)*(1.f-.29f*near));
    }
    auto& f=tris[rh.hit.primID];
    auto& a=verts[f.a]; auto& b=verts[f.b]; auto& c=verts[f.c]; auto& m=mats[f.m];
    float B=rh.hit.u,C=rh.hit.v,A=1-B-C;
    V p=l.eye+d*rh.ray.tfar;
    V face=(b.p-a.p).cross(c.p-a.p).unit();
    if(face.dot(d)>0)face=face*(-1.f);
    V n=(a.n*A+b.n*B+c.n*C).unit();
    V albedo=a.color*A+b.color*B+c.color*C;
    V emissive{};
    if(m.base>=0){
        float u=a.u*A+b.u*B+c.u*C,v=a.v*A+b.v*B+c.v*C;
        albedo=albedo*linear(tex[m.base](u,v));
        V t=a.t*A+b.t*B+c.t*C;
        t=(t-n*n.dot(t)).unit();
        V h=n.cross(t)*a.w;
        V bump=tex[m.normal](u,v)*2.f-V{1,1,1};
        n=(n*bump.z+(t*bump.x+h*bump.y)*.89f).unit();
        if(m.emission>=0){
            V g=tex[m.emission](u,v);
            emissive=linear(g)*V{1.32f,.39f,.077f}*l.emission;
        }
    } else if(m.emission==-2){
        return V{36.f,10.7f,1.92f}*l.lamp+V{.061f,.035f,.019f};
    }
    if(n.dot(face)<0)n=n*(-1.f);
    if(n.dot(face)<.49f)n=(n+face*.73f).unit();
    V origin=p+face*.00051f;
    // Stratified cosine hemisphere. Short-range contact and open-sky visibility
    // are measured separately so that indirect light can reach covered areas.
    V x=face.cross(fabs(face.z)>.8?V{0,1,0}:V{0,0,1}).unit();
    V y=face.cross(x);
    float contact=0,openness=0;
    float jitter=rng(seed),offset=6.2831853f*rng(seed);
    for(int i=0;i<ao;i++){
        float r=(i+jitter)/ao;
        float phi=i*2.3999632f+offset;
        V v=face*sqrt(1-r)+(x*cosf(phi)+y*sinf(phi))*sqrt(r);
        RTCRayHit probe{};
        probe.ray=ray(origin,v,4.8f);
        probe.hit.geomID=RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(scene,&probe);
        float z=probe.ray.tfar;
        contact+=z/(.048f+z);
        openness+=max(0.f,v.z)*min(1.f,z*.20833f);
    }
    contact/=ao;openness/=ao;
    float bounce=(.275f+.488f*openness+.106f*max(0.f,n.z)+.14f*n.dot(l.sun));
    V diffuse=l.ambient*(max(.064f,bounce)*(.17f+.83f*contact*contact));
    V spec{};
    float shine=.007f+.062f*m.metal;
    float specpow=2.4f/(m.rough*m.rough);
    auto incoming=[&](V v,V radiance,float reach){
        float nl=n.dot(v);
        if(nl<=0 || face.dot(v)<-.045f || !clear(origin,v,reach))return;
        diffuse=diffuse+radiance*nl;
        float ndh=max(0.f,n.dot((v-d).unit()));
        float gloss=powf(ndh,specpow)*shine*(.125f*specpow+.25f);
        spec=spec+radiance*(gloss*nl);
    };
    if(l.key.x>0)incoming((l.sun+randomBall(seed)*.052f).unit(),l.key,65.f);
    for(int j=0;j<nlight;j++){
        auto& ls=lights[j];
        bool coal=ls.power<0;
        float energy=ls.power*(coal?-l.fire:l.lamp);
        V v=ls.p-p;
        if(energy<.0001f || v.len2()>(coal?20.f:144.f))continue;
        float e=energy/(v.len2()+(coal?.115f:.055f));
        V gold=coal?V{1,.216f,.049f}:V{1,.467f,.171f};
        diffuse=diffuse+gold*(e*.152f*contact);
        v=v+randomBall(seed)*(coal?.074f:.012f);
        float dist=sqrt(v.len2());
        incoming(v.unit(),gold*e,max(.001f,dist-(coal?.052f:.018f)));
    }
    float rim=powf(max(0.f,1.f-fabsf(d.dot(n))),3.2f)*.42f;
    V reflected=albedo*(diffuse+l.ambient*rim)+spec+emissive;
    return reflected;
}
extern "C" void render(int w,int h,Params* params,int samples,int ao,V* out){
    auto& l=*params;
    #pragma omp parallel for schedule(dynamic,2) num_threads(4)
    for(int j=0;j<h;j++){
        for(int i=0;i<w;i++){
            unsigned seed=(j*w+i+1357u)*2654435761u;
            V sum{};
            for(int k=0;k<samples;k++){
                float u=(k+rng(seed))/samples,v=fmodf(k*.618033989f+.25f+rng(seed)*.32f,1.f);
                V d=(l.forward+l.right*((i+u-w*.5f)/w)+l.up*((h*.5f-j-v)/w)).unit();
                sum=sum+shade(l,d,seed,ao,k,samples);
            }
            out[i+w*j]=sum*(l.exposure/samples);
        }
    }
}
