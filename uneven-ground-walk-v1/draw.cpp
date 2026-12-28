// Orthographic clay study, CPU z buffer. Linear interpolated vertex lighting.
#include <algorithm>
#include <cmath>
#include <vector>
using namespace std;
namespace {
struct V {
    float x,y,z;
    V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
    V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
    V operator*(float b)const{return {x*b,y*b,z*b};}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V norm() const{return *this*(1.f/sqrtf(max(1.e-16f,dot(*this))));}
};
struct F{int a,b,c;};
float sq(float a){return a*a;}
struct Canvas {
    int W,H;
    vector<float> depth;
    vector<V> rgb;
    void face(V a,V b,V c,V u,V v,V w, bool shadow){
        V d=b-a,e=c-a;
        float det=d.x*e.y-e.x*d.y;
        if(fabs(det)<.00001f)return;
        int x0=max(0,(int)ceilf(min(a.x,min(b.x,c.x))));
        int x1=min(W-1,(int)floorf(max(a.x,max(b.x,c.x))));
        int y0=max(0,(int)ceilf(min(a.y,min(b.y,c.y))));
        int y1=min(H-1,(int)floorf(max(a.y,max(b.y,c.y))));
        for(int y=y0;y<=y1;y++){
            float fy=y-a.y;
            for(int x=x0;x<=x1;x++){
                float fx=x-a.x;
                float r=(fx*e.y-fy*e.x)/det;
                float s=(fy*d.x-fx*d.y)/det;
                if(r<0||s<0||r+s>1)continue;
                int k=x+y*W;
                float z=a.z+d.z*r+e.z*s;
                if(depth[k]>=z)continue;
                depth[k]=z;
                if(shadow)continue;
                else rgb[k]=u*(1-r-s)+v*r+w*s;
            }
        }
    }
};
}
extern "C" void render(int W,int H,float scale,const V* axes,const V* pivot,int count,
                       const V* pos,const V* color,int nf,const F* f,unsigned char* image,int ground){
    Canvas canvas{W,H,vector<float>(W*H,-100.f),vector<V>(W*H)};
    auto project=[&](V v){
        V q=v-*pivot;
        return V{W*.5f+q.dot(axes[0])*scale,H*.5f-q.dot(axes[1])*scale,q.dot(axes[2])};
    };
    for(int y=0;y<H;y++){
        float h=(float)y/H;
        for(int x=0;x<W;x++){
            float dx=(float)x/W-.5f;
            float bright=1.f-.24f*(sq(dx)+sq(h-.44f));
            V bg=V{30,37,42}+V{32,35,35}*h;
            if(ground){
                V q=*pivot+axes[0]*((x-W*.5f)/scale)+axes[1]*((H*.5f-y)/scale);
                float d=q.y/axes[2].y;
                V pt=q-axes[2]*d;
                float fade=clamp((5.2f-d)*.25f,0.f,1.f);
                fade=fade*fade*(3-2*fade);
                float grid=1.f-min(1.f,min(fabsf(remainderf(pt.x,.5f)),fabsf(remainderf(pt.z,.5f)))*scale*.54f);
                bg=bg+(V{36,36,35}+V{10,11,11}*grid)*fade;
            }
            canvas.rgb[y*W+x]=bg*bright;
        }
    }
    vector<V> xyz(count),lit(count),normal(count);
    if(ground){
        V lamp=axes[0]*.72f+axes[2]*.38f;lamp.y=-1.f;
        for(int i=0;i<count;i++){
            xyz[i]=project(pos[i]+lamp*pos[i].y);
            xyz[i].z=pos[i].y;
        }
        for(int i=0;i<nf;i++){
            auto [a,b,c]=f[i];canvas.face(xyz[a],xyz[b],xyz[c],{},{},{},true);
        }
        fill(canvas.depth.begin(),canvas.depth.end(),-100.f);
    }
    for(int i=0;i<nf;i++){
        auto [a,b,c]=f[i];
        V n=(pos[b]-pos[a]).cross(pos[c]-pos[a]).norm();
        normal[a]=normal[a]+n;normal[b]=normal[b]+n;normal[c]=normal[c]+n;
    }
    V key=(axes[0]*(-.62f)+axes[1]*1.16f+axes[2]*.59f).norm();
    V east=V{0,1,0}.cross(key).norm(), north=key.cross(east);
    const int S=1440;
    Canvas shadow{S,S,vector<float>(S*S,-100.f),{}};
    auto cast=[&](V q){
        return V{S*.5f+q.dot(east)*300,S*.5f-q.dot(north)*300,q.dot(key)};
    };
    for(int i=0;i<count;i++)xyz[i]=cast(pos[i]-*pivot);
    for(int i=0;i<nf;i++){
        auto [a,b,c]=f[i];shadow.face(xyz[a],xyz[b],xyz[c],{},{},{},true);
    }
    V rim=(axes[0]*.78f+axes[1]*.44f-axes[2]*.45f).norm();
    for(int i=0;i<count;i++){
        xyz[i]=project(pos[i]);
        V n=normal[i].norm();
        if(n.dot(axes[2])<0.f)n=n*(-1.f);
        float light=.388f+.545f*max(0.f,key.dot(n))+.115f*n.y+.068f*n.dot(axes[2]);
        float edge=.4f*sq(max(0.f,rim.dot(n)));
        float catchlight=.09f*powf(max(0.f,(key+axes[2]).norm().dot(n)),27);
        lit[i]=(color[i]*light+V{225,237,255}*edge+V{255,244,222}*catchlight+
                V{1,5,10}*(1-light));
    }
    for(int i=0;i<nf;i++){
        auto [a,b,c]=f[i];canvas.face(xyz[a],xyz[b],xyz[c],lit[a],lit[b],lit[c],false);
    }
    for(int y=0;y<H;y++)for(int x=0;x<W;x++){
        int id=x+y*W;
        float d=canvas.depth[id];
        if(d < -90.f)continue;
        V q=cast(axes[0]*((x-W*.5f)/scale)+axes[1]*((H*.5f-y)/scale)+axes[2]*d);
        int i=(int)roundf(q.x),j=(int)roundf(q.y);
        if(i<0||i>=S||j<0||j>=S)continue;
        float dz=shadow.depth[i+j*S]-q.z;
        if(dz>.025f)canvas.rgb[id]=canvas.rgb[id]*(.615f)+V{4,7,11};
    }
    for(auto col:canvas.rgb){
        for(float k:{col.x,col.y,col.z})*image++=(unsigned char)clamp(k+.5f,0.f,255.f);
    }
}
