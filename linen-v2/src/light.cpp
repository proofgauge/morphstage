// Linear radiance. Ray trace the same indexed surface as the contact audit.
#include <embree4/rtcore.h>
#include <algorithm>
#include <vector>
#include <cmath>
#include <cstdint>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 V operator*(float b)const{return {x*b,y*b,z*b};}
 V operator/(float b)const{return (*this)*(1.f/b);}
};
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V unit(V a){return a/sqrtf(max(1.e-16f,dot(a,a)));}
V mix(V a,V b,float t){return a+(b-a)*t;}
constexpr float PI=3.14159265358979f;
constexpr V Z={0,0,1},X={1,0,0};
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float ease(float x){x=sat(x);return x*x*(3-2*x);}
float smooth(float a,float b,float x){return ease((x-a)/(b-a));}
float frac(float x){return x-floorf(x);}
float mixseed(int i,int j){
  uint32_t m=uint32_t(i)*93911u+uint32_t(j)*7919u;
  m^=m>>17;m*=0xb5297a4du;m^=m>>13;m*=0x68e31da4u;m^=m>>16;
  return float(m>>8)*(1.f/16777216.f);
}
float noise(float x,float y){
 int i=floorf(x),j=floorf(y);
 float u=ease(x-i),v=ease(y-j);
 return (mixseed(i,j)*(1-u)+mixseed(i+1,j)*u)*(1-v)+(mixseed(i,j+1)*(1-u)+mixseed(i+1,j+1)*u)*v-.5f;
}
struct Tri{int i,j,k;};
RTCDevice device;
RTCScene scene;
V *vertices,*uv,*color;
int* materials;
Tri* faces;
vector<V> normals;
extern "C" void set(int nv,int nf,V* raw,Tri* f,V* tex,V* col,int* mat){
 if(!device)device=rtcNewDevice("threads=3");
 if(scene)rtcReleaseScene(scene);
 scene=rtcNewScene(device);
 rtcSetSceneBuildQuality(scene,RTC_BUILD_QUALITY_LOW);
 vertices=raw;faces=f;uv=tex;color=col;materials=mat;
 normals.assign(nv,V{});
 for(int j=0;j<nf;j++){
    auto [a,b,c]=f[j];V n=unit(cross(raw[b]-raw[a],raw[c]-raw[a]));
    normals[a]=normals[a]+n;normals[b]=normals[b]+n;normals[c]=normals[c]+n;
 }
 for(auto& n:normals)n=unit(n);
 auto g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
 rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,raw,0,12,nv);
 rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,12,nf);
 rtcCommitGeometry(g);rtcAttachGeometry(scene,g);rtcReleaseGeometry(g);rtcCommitScene(scene);
}
bool clear(V p,V d,float t){
 RTCRay r={p.x,p.y,p.z,.000067f,d.x,d.y,d.z,0,t,~0u,0,0};
 rtcOccluded1(scene,&r);
 return r.tfar>0;
}
int style=0,ns=0;
V sun,key,sky;float pitch=0,seconds=0;
V textile(float u,float v,float footprint,V dye,int kind,float& gloss){
 float hem=kind==1?min(v,1-v):min(v-.284f,.716f);
 float border=smooth(.014f,.010f,hem);
 float doublewarp=smooth(.00155f,.00055f,abs(hem-.003f))+smooth(.0017f,.00041f,abs(hem-.0084f));
 float t=.99f+.087f*noise(u*3,v*5)+.041f*noise(13*u,42*v)+.036f*noise(u*90,v*14);
 float threads=smooth(.00165f,.00024f,footprint);
 if(footprint<.004f){
   t+=smooth(.004f,.0014f,footprint)*(.112f*noise(u*30,v*258)+.075f*noise(u*314,v*49));
 }
 if(threads>0){
   // Top yarn changes at every crossing. Lumpy sections thicken only one strand.
   float a=1160*u+.14f*noise(89*u,50*v)+.06f*noise(u*24,v*160);
   float b=1430*v+.13f*noise(u*54,v*196)+.044f*noise(211*u,64*v)+350*min(hem,.012f);
   int i=floorf(a),j=floorf(b);
   float ax=2*frac(a)-1,by=2*frac(b)-1;
   float slub=ease((noise(43*u,17*j)-.178f)*4.91f);
   float warp=1-sq(by)*(.977f-.39f*slub+.18f*noise(u*71,j));
   float weft=1-sq(ax)*(1.147f+.252f*noise(i,v*50));
   bool above=((i+j)&1);
   float h=above?max(warp,weft*.548f):max(weft,warp*.564f);
   float gradient=above?by:-ax;
   float yarn=above?mixseed(123,j):mixseed(i,701);
   t+=threads*(.719f*(h-.768f)+.197f*gradient+.29f*(yarn-.5f)+.183f*slub
         +.163f*noise(3570*u,3590*v)+.083f*sin(48*gradient+3851*u));
   gloss+=threads*.18f*(1-h);
 }
 return dye*max(.142f,t)*(1-.114f*border-.227f*doublewarp)+V{.023f,.011f,.002f}*border;
}
V mat(V p,int k,float fp){
 float u=p.x,v=p.y;
 if(k==3){
    float c=v*4.2f+.12f;
    float f=frac(c);
    float n=.106f*noise(10*u,38*v)+.172f*noise(3*u,168*v)+.087f*noise(26*u,240*v);
    float grain=sin(397*v+8*noise(2*u,6*v)+sin(3.8f*u+11*v));
    float seam=.51f+.49f*smooth(.001f,.024f,min(f,1-f));
    return V{.26f,.107f,.04f}*seam*(.842f+n+.138f*grain+.34f*mixseed(13,int(floorf(c))));
 }
 float n=.29f*noise(u*2,v*2)+.109f*noise(u*9,v*9)+.179f*noise(u*63,v*51)
              +.141f*noise(219*u,217*v);
 if(k==4)n+=.271f*noise(u*41,v*33)+.234f*noise(u*114,v*131)+.257f*noise(u*246,v*234);
 else if(k==5)n+=.145f*noise(u*37,v*31)+.043f*sin(47*v+4*noise(u*3,v*9));
 return (k==4?V{.202f,.126f,.067f}:V{.328f,.278f,.21f})*(.861f+n);
}
V sample(V o,V d,float seed){
 RTCRayHit h={};h.ray={o.x,o.y,o.z,.000062f,d.x,d.y,d.z,0,40,~0u,0,0};
 h.hit.geomID=RTC_INVALID_GEOMETRY_ID;
 rtcIntersect1(scene,&h);
 float floor=0;
 if(style<3)floor=-.811f;
 V p,n,c;float sheen=.022f;
 int k;
 if(h.hit.geomID!=RTC_INVALID_GEOMETRY_ID){
    k=materials[h.hit.primID];auto [i,j,l]=faces[h.hit.primID];
    float a=h.hit.u,b=h.hit.v,q=1-a-b;
    n=unit(normals[i]*q+normals[j]*a+normals[l]*b);
    if(dot(n,d)>0)n=n*(-1);
    p=o+d*h.ray.tfar;
    c=color[i]*q+color[j]*a+color[l]*b;
    if(k==1||k==2){
        V st=uv[i]*q+uv[j]*a+uv[l]*b;
        sheen=.26f;
        c=textile(st.x,st.y,pitch*h.ray.tfar/sqrtf(.037f+abs(dot(d,n))),c,k,sheen);
    }else if(k==3)c=mat(p,k,pitch);
 }else{
    if(d.z>-.003f)return V{.0003f,.0002f,.0001f};
    p=o+d*((floor-o.z)/d.z);
    n=Z;k=style==7?5:4;c=mat(p,k,pitch);
    if(style==3||style==4)c=c*.382f;
 }
 V orig=p+n*.000176f;
 V T=unit(cross(n,abs(n.z)<.81f?Z:X)),B=cross(n,T);
 float ao=0,front=0;
 float ang=seed*2*PI;
 int samples=(k==4||k==5||k==3)?max(2,ns/2):ns;
 for(int j=0;j<samples;j++){
    float a=ang+2.399963f*j,r=(j+.5f)/samples;
    float x=cosf(a)*sqrtf(r),y=sinf(a)*sqrtf(r);
    V q=n*sqrtf(1-r)+T*x+B*y;
    if(clear(orig,q,.019f+.234f*r))ao+=1.f/samples;
    if(j*2<samples){
        V li=unit(sun+V{x,y,.5f*y}*(style==7?.031f:.109f));
        if(dot(n,li)>0 && clear(orig,li,7))front+=max(0.f,dot(n,li))/ceilf(samples*.5f);
    }
 }
 float f=sat(.73f+.41f*n.z);
 float gate=1.f;
 if(style==7){
    float h=p.x-.67f*p.y+.93f*p.z;
    gate=.014f+.986f*smooth(-.69f,-.57f,h)*(1-smooth(1.39f+.212f*seconds,1.47f+.212f*seconds,h));
    f*=.619f+.214f*gate;
 }
 V halfv=unit(sun-d);
 float spec=.026f*powf(sat(dot(halfv,n)),15);
 float fuzz=sheen*powf(1-sat(-dot(n,d)),3.5f);
 float transmission=(k==1||k==2)?.106f*sat(-dot(n,sun)):0;
 V ambient=(sky*f+V{.09f,.058f,.032f}*(1-n.z))*(.21f+.79f*ao);
 if(k==0)ambient=ambient+V{.264f,.189f,.147f};
 float glint=front*(1+.018f*seed);
 V a=c*ambient+(c+V{1,.84f,.61f}*spec)*key*(glint*gate)+key*(gate*(fuzz*.42f+transmission))*ao*c;
 if(k>=3)a=a/(1+.044f*dot(p-o,p-o));
 return a;
}
extern "C" void render(int w,int h,int aa,int count,int mode,float* data,unsigned char* out){
 style=mode;ns=count;V o={data[0],data[1],data[2]},look={data[3],data[4],data[5]};
 pitch=2*tanf(PI*data[6]/360)/w;seconds=data[7];
 sun=unit({data[8],data[9],data[10]});
 sky=V{.327f,.379f,.482f};key=V{1.987f,1.721f,1.373f};
 if(mode==7){key=V{3.21f,2.146f,1.124f};sky={.163f,.214f,.364f};}
 V F=unit(look-o),R=unit(cross(F,Z)),U=cross(R,F);
 #pragma omp parallel for schedule(dynamic,6)
 for(int j=0;j<h;j++)for(int i=0;i<w;i++){
    V value={};
    for(int r=0;r<aa;r++){
        float x=(r+.5f)/aa,y=frac((r-(aa-1)*.5f)*.61803399f+.5f);
        V d=unit(F+R*((i+x-w*.5f)*pitch)+U*((h*.5f-j-y)*pitch));
        value=value+sample(o,d,mixseed(i*17+r,j*23+1));
    }
    value=value*(.846f/aa);
    for(int k=0;k<3;k++){
        float q=(&value.x)[k];
        float b=q<.61f?q:.61f+.39f*(1-expf((.61f-q)*2.5641f));
        out[(j*w+i)*3+k]=uint8_t(255*powf(sat(b),1/2.2f)+.5f);
    }
 }
}
