// Linear RGB renderer for triangular skins. Embree 4, CPU, no filters.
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
struct Vertex{V p,n,c;float shine;};
struct Face{unsigned a,b,c;};
struct Camera{V eye,dir,dx,dy;float width,scale,ground;};
static RTCDevice device=nullptr;
static RTCScene scene=nullptr;
static Vertex* verts;
static Face* tris;
static RTCRay ray(V p,V d,float t){
    return {p.x,p.y,p.z,.000087f,d.x,d.y,d.z,0,t,~0u,0,0};
}
static bool clear(V o,V d,float t){
    auto r=ray(o,d,t);
    rtcOccluded1(scene,&r);
    return r.tfar>=0;
}
static float frac(float t){return t-floorf(t);}
static float hash(int a,int b){
    uint32_t x=uint32_t(a)*234506219u+uint32_t(b)*1276621271u;
    x^=x>>16;x*=0x735a2d97;x^=x>>15;x*=0x438b2199;
    return (x>>8)*(1.f/16777216.f);
}
static float field(float x,float y){
    int a=floorf(x),b=floorf(y);
    x-=a;y-=b;
    x=x*x*(3-2*x);y=y*y*(3-2*y);
    return (hash(a,b)*(1-x)+hash(a+1,b)*x)*(1-y)+(hash(a,b+1)*(1-x)+hash(a+1,b+1)*x)*y;
}
static const V sun=V{.65f,-.46f,1.f}.unit();
static const V rim=V{-.47f,1.f,.31f}.unit();
static V trace(Camera& c,V d,int quality,int mask,int k){
    RTCRayHit rh{};
    float distance=d.z<-.000001f?-c.eye.z/d.z:120.f;
    float h=fabsf(c.scale);
    rh.ray=ray(c.eye,d,min(120.f,distance+.00002f));
    rh.hit.geomID=RTC_INVALID_GEOMETRY_ID;
    rtcIntersect1(scene,&rh);
    V p=c.eye+d*rh.ray.tfar;
    float z=std::min(1.f,std::max(0.f,d.z));
    if(rh.hit.geomID==RTC_INVALID_GEOMETRY_ID){
        if(mask==2)return {1,1,1};
        if(mask)return {.911f,.911f,.911f};
        V haze={.602f,.637f,.661f};
        if(d.z>=0||distance>119.f)return haze*(1-.74f*z);
        float x=p.x*3,y=p.y*3;
        float near=min(1.f,max(0.f,(distance/h-(c.scale<0?24.f:4.7f))*(c.scale<0?.018f:.082f)));
        float edge=field(x*.061f,y*.061f),sand=field(x*.43f,y*.43f);
        float patch=field(x*3.716f,y*3.716f),small=field(x*21,y*21);
        float gain=(.57f+.36f*sand+.179f*edge+.08f*patch);
        if(near<.86f)gain+=(.39f*small-.15f+.141f*field(x*59,y*59))*(1-near);
        V soil=V{.379f,.254f,.139f}*gain;
        float grass=max(0.f,min(.9f,4*(edge+.69f*sand+.21f*patch-1.066f)));
        soil=soil*(1-grass)+V{.146f,.143f,.071f}*grass;
        if(!clear(p,sun,h*4))soil=soil*V{.438f,.473f,.538f};
        if(!clear(p,{0,0,1},h*.33f))soil=soil*.64f;
        if(!clear(p,{-.12f,.13f,1},h*.113f))soil=soil*.531f;
        return soil*(1-near)+haze*near;
    }
    if(mask)return {.00045f,.00045f,.00045f};
    auto& f=tris[rh.hit.primID];
    auto& a=verts[f.a];auto& b=verts[f.b];auto& e=verts[f.c];
    float u=rh.hit.u,v=rh.hit.v,w=1-u-v;
    V n=(a.n*w+b.n*u+e.n*v).unit();
    if(n.dot(d)>0)n=n*(-1);
    V col=a.c*w+b.c*u+e.c*v;
    V o=p+n*(h*.00089f);
    float nl=max(.0f,n.dot(sun));
    V jitter={.013f*cosf(k*2.39996f),.013f*sinf(k*2.39996f),0};
    float key=nl>0&&clear(o,sun+jitter,h*4)?nl:0;
    float contour=max(0.f,n.dot(rim));
    float edge=contour>0&&clear(o,rim,h*3)?contour:0;
    V fill=V{.389f,.426f,.486f}*(.69f+.298f*n.z);
    float ao=1;
    if(quality){
        V tangent=n.cross(fabsf(n.z)>.75f?V{1,0,0}:V{0,0,1}).unit();
        V vertical=n.cross(tangent);
        int probes=quality>1?4:2;
        for(int j=0;j<probes;j++){
            float phi=(k*probes+j)*2.39996323f;
            V dir=n*.722f+(tangent*cosf(phi)+vertical*sinf(phi))*.671f;
            if(!clear(o,dir,h*(.063f+.038f*j)))ao-=.665f/probes;
        }
    }
    float floor=max(.24f,min(1.f,2.6f*p.z/h+.349f));
    V light=fill*(ao*floor)+V{1.036f,.851f,.664f}*key+V{.82f,.64f,.395f}*edge;
    float fresnel=powf(max(0.f,1+n.dot(d)),3.f);
    float glint=powf(max(0.f,n.dot((sun-d).unit())),a.shine>.06f?83.f:18.f);
    V spec=V{1,.96f,.89f}*(a.shine*(key*glint*3.68f+fresnel*(.18f+edge*.42f)));
    return col*light+spec;
}
static unsigned char pack(float c){
    c=max(0.f,c);
    float v=c*(1.96f*c+.169f)/(c*(1.91f*c+.658f)+.166f);
    return min(255.f,255.0f*powf(max(v,0.f),.455f)+.5f);
}
extern "C" void draw(int nv,Vertex* v,int nt,Face* f,Camera* cam,int w,int h,int samples,int q,int mask,unsigned char* out){
    if(!device)device=rtcNewDevice("threads=4");
    scene=rtcNewScene(device);
    verts=v;tris=f;
    rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_LOW);
    auto g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(Vertex),nv);
    rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(Face),nt);
    rtcCommitGeometry(g);
    rtcAttachGeometry(scene,g);
    rtcReleaseGeometry(g);
    rtcCommitScene(scene);
    auto c=*cam;
    #pragma omp parallel for schedule(dynamic,4) num_threads(4)
    for(int j=0;j<h;j++)for(int i=0;i<w;i++){
        V sum{};
        for(int k=0;k<samples;k++){
            float x=(k+.5f)/samples,y=frac(.5f+k*.6180339f);
            V d=(c.dir+c.dx*((i+x-w*.5f)*c.width/w)+c.dy*((h*.5f-j-y)*c.width/w)).unit();
            sum=sum+trace(c,d,q,mask,k);
        }
        sum=sum*(1.f/samples);
        unsigned char* pixel=out+(i+j*w)*3;
        pixel[0]=pack(sum.x);pixel[1]=pack(sum.y);pixel[2]=pack(sum.z);
    }
    rtcReleaseScene(scene);
    scene=nullptr;
}
