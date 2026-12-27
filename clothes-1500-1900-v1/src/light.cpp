// Deterministic daylight and point-source study of the exported glTF geometry.
#include <embree4/rtcore.h>
#include <cmath>
#include <algorithm>
#include <vector>
#include <cstdint>
using namespace std;
struct V{
 float x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(V b)const{return {x*b.x,y*b.y,z*b.z};}
 V operator*(float b)const{return {x*b,y*b,z*b};}
 V operator/(float b)const{return (*this)*(1/b);}
};
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
float dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
float length(V a){return sqrtf(dot(a,a));}
V unit(V a){return a/max(1.e-12f,length(a));}
V mix(V a,V b,float t){return a+(b-a)*t;}
float sat(float x){return clamp(x,0.f,1.f);}
float sq(float x){return x*x;}
float fract(float x){return x-floorf(x);}
constexpr V WHITE={1,1,1};
struct Texture{
 int n; unsigned char *p;
 V pixel(int x,int y){
   int i=3*((x%n)+(y%n)*n);return V{float(p[i]),float(p[i+1]),float(p[i+2])}/255.f;
 }
 V get(float u,float v){
   float x=fract(u)*n+n-.5f,y=fract(v)*n+n-.5f;
   return mix(mix(pixel(x,y),pixel(x+1,y),fract(x)),mix(pixel(x,y+1),pixel(x+1,y+1),fract(x)),fract(y));
 }
} maps[8];
struct Vert{V p,n;float u,v; V c;V t;float s;};
struct Tri{int i,j,k;};
struct Shape{Vert* v;Tri* f;int kind;};
RTCDevice device;
RTCScene scene;
vector<Shape> objects;
extern "C" void start(){
 if(!device)device=rtcNewDevice("threads=4");
 if(scene)rtcReleaseScene(scene);
 scene=rtcNewScene(device);objects.clear();
}
extern "C" void texture(int index,int n,unsigned char* p){maps[index]={n,p};}
extern "C" void geometry(int nv,int nf,int kind,Vert *v,Tri *f){
 auto g=rtcNewGeometry(device,RTC_GEOMETRY_TYPE_TRIANGLE);
 rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_VERTEX,0,RTC_FORMAT_FLOAT3,v,0,sizeof(Vert),nv);
 rtcSetSharedGeometryBuffer(g,RTC_BUFFER_TYPE_INDEX,0,RTC_FORMAT_UINT3,f,0,sizeof(Tri),nf);
 rtcCommitGeometry(g);rtcAttachGeometry(scene,g);rtcReleaseGeometry(g);
 objects.push_back({v,f,kind});
}
extern "C" void commit(){rtcCommitScene(scene);}
bool clearpath(V p,V d,float t=350){
 RTCRay ray={p.x,p.y,p.z,.00086f,d.x,d.y,d.z,0,t,~0U,0,0};
 rtcOccluded1(scene,&ray);return ray.tfar>=0;
}
struct Sample{V p,n,c,d;float dist,ao,sky;int k,id;};
void material(Sample &s,int k,float u,float v,V n,V T,V c,float sign){
 float facing=dot(n,s.d);

 if(k<4){
    V a=maps[k*2].get(u,v);
    c=c*a*a;
    V b=maps[k*2+1].get(u,v)*2.f-WHITE;
    V B=unit(cross(n,T));T=cross(B,n);
    n=unit(n*b.z+T*b.x+B*(sign*b.y));
 }
 if(k==8||k==11){
   V p=s.p;
   float i=p.z*4.67f+.23f*p.y;
   n=unit(n+V{.006f*cosf(7*i),.013f*sinf(p.x*5-p.y*4+p.z),.014f*sinf(i*.41f+5*p.x)});
 }
 if(facing>0)n=n*(-1);
 s.n=n;s.c=c;s.k=k;
}
unsigned hash32(unsigned x){
 x^=x>>16;x*=0x7feb352dU;x^=x>>15;x*=0x846ca68bU;x^=x>>16;return x;
}
float rnd(int i){return (hash32(i)&0xffffff)/16777216.f;}
const float PI=3.14159265f;
Sample trace(V o,V d,int seed,int quality,bool indoor){
 Sample s={};s.d=d;
 RTCRayHit ray={};ray.ray={o.x,o.y,o.z,.001f,d.x,d.y,d.z,0,4900,~0U,0,0};
 ray.hit.geomID=RTC_INVALID_GEOMETRY_ID;
 rtcIntersect1(scene,&ray);
 if(ray.hit.geomID==RTC_INVALID_GEOMETRY_ID){s.k=-1;s.dist=4900;return s;}
 s.id=ray.hit.geomID+1;Shape h=objects[ray.hit.geomID];Tri f=h.f[ray.hit.primID];
 Vert a=h.v[f.i],b=h.v[f.j],c=h.v[f.k];
 float u=ray.hit.u,v=ray.hit.v,w=1-u-v;
 s.dist=ray.ray.tfar;
 s.p=o+d*s.dist;
 V n=unit(a.n*w+b.n*u+c.n*v);
 material(s,h.kind,a.u*w+b.u*u+c.u*v,a.v*w+b.v*u+c.v*v,n,
            a.t*w+b.t*u+c.t*v,a.c*w+b.c*u+c.c*v,a.s);
 if(dot(n,d)>0)n=n*(-1);
 V A=unit(cross(n,abs(n.z)<.8f?V{0,0,1}:V{1,0,0})),B=cross(n,A);
 int count=quality;
 if(s.dist>95&&count>0)count=max(2,count/3);
 float ao=0,sky=0;
 float phase=rnd(seed);
 for(int i=0;i<count;i++){
   float k=(i+.5f)/count,t=(phase+i*.61803398875f)*2*PI;
   V l=n*sqrtf(1-k)+(A*cosf(t)+B*sinf(t))*sqrtf(k);
   if(clearpath(s.p,l,indoor?.43f:1.48f)){
     ao+=1;
     if(l.z>0 && !indoor && clearpath(s.p,l,16))sky+=l.z;
   }
 }
 s.ao=count?ao/count:1;s.sky=count?sky/count:.41f;
 return s;
}
struct View{V origin,at;float fov;};
vector<Sample> buf;
V eye;
int W,H,AA;
extern "C" void prepare(int width,int height,int quality,int samples,int interior,View* view){
 W=width;H=height;AA=samples;buf.resize(W*H*AA);
 eye=view->origin;
 V L=unit(view->at-eye),R=unit(cross(L,V{0,0,1})),U=cross(R,L);
 float scale=2*tanf(view->fov*PI/360.f)/W;
 #pragma omp parallel for schedule(dynamic,4)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++)for(int k=0;k<AA;k++){
   int id=(i+j*W)*AA+k;
   float a=(k+.5f)/AA,b=fract(k*.61803399f+.5f*(1-(AA-1)*.61803399f));
   V d=unit(L+R*((i+a-W*.5f)*scale)+U*((H*.5f-j-b)*scale));
   buf[id]=trace(eye,d,id,quality,interior);
 }
}
struct Light{V sun,solar,ambient,zenith,horizon;float exposure,haze,mode,cy,opening,soft;};
V air(V d,Light& l){
 float mu=sat(dot(d,l.sun)),up=sqrtf(sat(d.z*1.63f));
 V a=mix(l.horizon,l.zenith,up);
 float g=1/(1+70*(1-mu));
 a=a+l.solar*(.38f*g+1.5f*sq(sq(g)));
 float x=d.x/(.01f+max(.01f,d.z)),y=d.y/(.01f+max(.01f,d.z));
 float filaments=.43f*sinf(1.7f*x+.7f*sinf(y*2.1f))+.29f*sinf(x*3+y*5.f)+.22f*sinf(x*6.71f-y*16)+.14f*cosf(x*15+y*25)+.06f*sinf(y*42+x*41);
 return mix(a,l.horizon,sat(filaments*1.21f-.26f)*.26f*up);
}

V shade(Sample s,Light &l,int ns){
 V n=s.n,c=s.c,p=s.p;
 if(s.k<0 && l.mode==4)return V{.028f,.024f,.022f}*(.8f+.11f*cosf(19*s.d.x));
 if(s.k<0)return V{.37f,.332f,.289f}*(.92f+.26f*s.d.z);
 bool inside=(l.mode==4);
 V d=unit(l.sun);
 float nd=sat(dot(n,d)),sh=0;
 if(nd>0)for(int i=0;i<ns;i++){
   float t=i*2.39996f,k=l.soft*sqrtf((i+.4f)/ns);
   V ray=unit(d+V{cosf(t)*k,sinf(t)*k,.52f*k*sinf(2*t)});
   if(clearpath(p+n*.00029f,ray,2650))sh+=1.f/ns;
 }
 float noise=rnd(int(227*p.x+31*p.z)+int(311*p.y+151*p.z)*591);
 float ao=s.ao,a=.195f+.52f*ao+.45f*s.sky;
 if(s.k==4||s.k==0||s.k==1)a*=.918f+.115f*noise;
 if(s.k==9||s.k==10)a*=.932f+.117f*noise;
 V col=c*(l.ambient*((.65f+.41f*sat(n.z))*a)+V{.18f,.12f,.076f}*(ao*(1-n.z)*l.ambient.x));
 col=col+c*l.solar*(sh*nd*.805f);
 if(s.k==3){
   float edge=1.f-abs(dot(n,s.d));
   col=col+V{.066f,.059f,.051f}*(powf(edge,3.42f)*(.32f+.68f*ao));
 }
 if(s.k==5 && inside)return V{.052f,.031f,.022f}*(.5f+.5f*ao);
 if(s.k==5) return V{.37f,.332f,.289f}*(.92f+.26f*s.d.z)*(.331f+.669f*ao)*(.83f+.17f*sh);
 if(s.k==6)return V{12,5.42f,1.52f};
 if(s.k==8||s.k==11){
   V out=unit(s.d-n*(2*dot(s.d,n)));
   Sample q=trace(p+n*.0018f,out,1,0,inside);
   V mirror;
   if(q.k<0)mirror=air(out,l)*1.25f;
   else{
     float occ=clearpath(q.p+q.n*.002f,d,1040)?1:.16f;
     mirror=q.c*(l.ambient*.75f+l.solar*(sat(dot(q.n,d))*occ*.71f));
     if(inside)mirror=mirror+q.c*V{.361f,.391f,.394f};
     if(q.k==6)mirror=V{4,1.2f,.31f};
     if(inside&&s.k==11)mirror=mirror*.57f;
   }
   float spec=powf(sat(dot(out,d)),87)*12+powf(sat(dot(out,d)),14)*1.54f;
   if(s.k==8)col=col*.214f+c*(mirror*1.17f+l.solar*(spec*sh));
   else col=col*.41f+c*(mirror*.197f+l.solar*((spec*.137f+.17f)*sh)+V{.36f,.384f,.415f}*(.52f+.48f*n.z));
   if(inside)col=col+c*V{.633f,.525f,.349f}*powf(sat(dot(out,unit(V{.89f,-.398f,.07f}))),9);
 }
 float haze=1-expf(-l.haze*max(0.f,s.dist-l.opening));
 return mix(col,l.horizon*(l.mode<4?.47f:1.f),haze);
}
float tone(float x){
 x=max(0.f,x);
 return sat((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));
}
extern "C" void render(Light *l,int shadows,unsigned char *res){
 #pragma omp parallel for schedule(dynamic,8)
 for(int j=0;j<H;j++)for(int i=0;i<W;i++){
  V col={};int id=j*W+i;
  for(int k=0;k<AA;k++)col=col+shade(buf[id*AA+k],*l,shadows);
  col=col*(l->exposure/AA);
  for(int m=0;m<3;m++)
    res[3*id+m]=(uint8_t)(.5f+255*powf(tone((&col.x)[m]),1/2.2f));
 }
}
extern "C" void identify(int *out){
 for(int i=0;i<W*H;i++)out[i]=buf[i*AA].id;
}
