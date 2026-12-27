// Orthographic stage. Depth and normals are evaluated on moving triangles.
#include <algorithm>
#include <cmath>
#include <vector>
#include <cstdint>
#include <cstring>
using namespace std;
struct V {
    float x,y,z;
    V operator*(float b) const{return {x*b,y*b,z*b};}
    V operator*(V b) const{return {x*b.x,y*b.y,z*b.z};}
    V operator+(V b) const{return {x+b.x,y+b.y,z+b.z};}
    V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
    float dot(V b)const{return x*b.x+y*b.y+z*b.z;}
    V cross(V b)const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    V unit()const{return *this*(1.f/sqrtf(max(1e-22f,dot(*this))));}
};
struct F{int a,b,c;};
float sat(float x){return clamp(x,0.f,1.f);}
template<class Fn>void raster(int w,int h,int nf,const F* f,const V* v,float* z,Fn hit){
    for(int j=0;j<nf;++j){
        F t=f[j];
        V a=v[t.a],b=v[t.b],c=v[t.c];
        int l=max(0,int(ceilf(min({a.x,b.x,c.x})))),r=min(w-1,int(floorf(max({a.x,b.x,c.x}))));
        if(l>r)continue;
        int d=max(0,int(ceilf(min({a.y,b.y,c.y})))),e=min(h-1,int(floorf(max({a.y,b.y,c.y}))));
        if(d>e)continue;
        b=b-a;c=c-a;
        float det=b.x*c.y-b.y*c.x;
        if(fabsf(det)<1e-11f)continue;
        float inv=1.f/det;
        for(int y=d;y<=e;++y)for(int x=l;x<=r;++x){
            float u=((x-a.x)*c.y-(y-a.y)*c.x)*inv;
            float g=((y-a.y)*b.x-(x-a.x)*b.y)*inv;
            if(min(u,g)<-1e-5f||u+g>1.00001f)continue;
            float depth=a.z+b.z*u+c.z*g;
            int i=y*w+x;
            if(depth<=z[i])continue;
            z[i]=depth;
            hit(i,t,1-u-g,u,g);
        }
    }
}
// Independent inspection of the unshaded orbital opening at 0.10 mm.
extern "C" void check(int nv,int nf,V*v,F*f,V*eye,F*eft,int ne,int nt,V*centres,float*out){
    const int w=384,h=268;
    vector<V> pts(max(nv,ne));
    vector<float> z(w*h),orb(w*h);
    for(int k=0;k<2;++k){
        auto test=[&](V*p,F*q,int n,int m,vector<float>&buf){
            for(int i=0;i<n;i++){
                V a=p[i]-centres[k];pts[i]={w*.5f+a.x*10,h*.5f+a.y*10,a.z};
            }
            fill(buf.begin(),buf.end(),-1e7);
            raster(w,h,m,q,pts.data(),buf.data(),[](int,F,float,float,float){});
        };
        test(v,f,nv,nf,z);test(eye,eft,ne,nt,orb);
        float excess=0,area=0,height=0,width=0;
        int left=w,right=0;
        for(int x=0;x<w;++x){
            int low=h,high=0;
            for(int y=0;y<h;++y){
                int i=y*w+x;
                if(orb[i]<=z[i]||orb[i]<0)continue;
                ++area;low=min(low,y);high=max(high,y);left=min(left,x);right=max(right,x);
                float u=(x-w/2)*.1f,v=(y-h/2)*.1f;
                if(fabsf(u)>16.4f||v>8.65f||v<-9.02f)++excess;
            }
            height=max(height,float(high-low+1));
        }
        width=max(0,right-left+1)*.1f;
        out[k*4]=area*.01f;out[k*4+1]=height*.1f;out[k*4+2]=width;out[k*4+3]=excess;
    }
}
extern "C" void paint(int w,int h,int nv,int nf,V* v,F* f,V* col,int* types,float* chart,V* neck,float px,V*origin,
                    float yaw,unsigned char*out){
    const int dim=800;
    V key=V{-.71,.68,.73}.unit(),sx=V{0,1,0}.cross(key).unit(),sy=key.cross(sx);
    float a=cos(yaw),b=sin(yaw);
    vector<V> p(nv),q(nv),norm(nv),s(nv);
    vector<float> z(w*h,-1e7),shadow(dim*dim,-1e7);
    const float sp=1250.f;
    for(int i=0;i<nv;++i){
        V d=v[i]-origin[0];
        p[i]={d.x*a+d.z*b,d.y,d.z*a-d.x*b};
        q[i]={w*.5f+px*p[i].x,h*.5f-px*p[i].y,p[i].z};
        s[i]={dim*.5f+sp*p[i].dot(sx),dim*.5f+sp*p[i].dot(sy),p[i].dot(key)};
    }
    for(int i=0;i<nf;++i){
        F t=f[i];
        V g=(p[t.b]-p[t.a]).cross(p[t.c]-p[t.a]);
        norm[t.a]=norm[t.a]+g;norm[t.b]=norm[t.b]+g;norm[t.c]=norm[t.c]+g;
    }
    for(V& n:norm)n=n.unit();
    raster(dim,dim,nf,f,s.data(),shadow.data(),[](int,F,float,float,float){});
    struct Pixel{int tri;float u,v;};
    vector<Pixel> hits(w*h);
    vector<int> bi(w*h),ci(w*h);
    fill(z.begin(),z.end(),-1e7);
    raster(w,h,nf,f,q.data(),z.data(),[&](int i,F t,float,float u,float g){
        hits[i]={t.a,u,g};bi[i]=t.b;ci[i]=t.c;
    });
    auto encode=[](float v){return uint8_t(min(255.f,255.f*powf(max(0.f,v)/(1.f+.39f*max(0.f,v)),.465f)));};
    for(int i=0;i<w*h;++i){
        int x=i%w,y=i/w;
        if(z[i]<-1000.f)continue;
        int a=hits[i].tri,b=bi[i],c=ci[i];
        float u=hits[i].u,g=hits[i].v,m=1-u-g;
        auto mix=[&](const vector<V>&v){return v[a]*m+v[b]*u+v[c]*g;};
        V n=mix(norm).unit();if(n.z<0)n=n*(-1.f);
        V loc=mix(s);
        int X=int(loc.x+.5f),Y=int(loc.y+.5f);
        int id=types[a];
        float vis=1;
        if(X>=2&&Y>=2&&X<dim-2&&Y<dim-2){
            for(int j=-1;j<=1;j++)for(int k=-1;k<=1;k++)
                vis-=(1.f/9)*sat((shadow[(Y+j)*dim+X+k]-loc.z-.0018f)*380.f);
        }
        float ao=0;
        for(int j=0;j<8;j++){
            static const int dx[]={0,1,1,1,0,-1,-1,-1},dy[]={1,1,0,-1,-1,-1,0,1};
            int r=max(1,int((j%2?.004f:.008f)*px)),xx=x+r*dx[j],yy=y+r*dy[j];
            if(xx>=0&&xx<w&&yy>=0&&yy<h){
                float d=z[yy*w+xx]-z[i];
                ao+=sat((d-.002f)*115.f)*sat((.046f-d)*38.f);
            }
        }
        float nd=n.dot(key);
        float lambert=sat((nd+.23f)*.84f);
        V rim=V{.81f,.33f,-.40f}.unit();
        float edge=sat(n.dot(rim));
        V dye=col[a]*m+col[b]*u+col[c]*g;
        if(id==5||types[b]==5||types[c]==5){
            float edge=-(chart[a]*m+chart[b]*u+chart[c]*g);
            float seam=fabsf(edge-157.f);
            if(seam<3.4f)dye=V{.261f,.113f,.037f};
            if(seam<.9f||fabsf(seam-6.f)<.8f)dye=V{.437f,.251f,.095f};
            if(edge<143.f)dye=neck[0];
            else if(edge<146.f)dye=dye*.47f;
        }
        V lit=V{.205f,.269f,.362f}*(.74f+.41f*n.y+.35f*n.z)
              +V{1.68f,1.45f,1.2f}*(lambert*(.15f+.85f*vis))
              +V{1.62f,.99f,.57f}*(edge*edge);
        float halfDot=sat(n.dot((key+V{0,0,1}).unit()));
        float spec=.028f*powf(halfDot,28.f);
        if(id==1){ // cornea
            spec=3.5f*powf(halfDot,227.f)+.073f*powf(halfDot,17.f);
            float win=1.0f-sat((fabsf(n.x+.181f)+fabsf(n.y-.175f)-.028f)*19.f);
            spec+=2.08f*win;
            lit=lit*1.29f;
        }else if(id==2)spec*=.24f;
        else if(id==3){spec=.004f+.026f*edge*edge;lit=lit*.96f;}
        else if(id==4){spec=.085f*powf(halfDot,44.f);}
        else if(id==5)spec=.003f;
        float mask=max(.32f,1-.099f*ao);
        V rgb=(lit*dye+V{1,.91f,.77f}*(spec*(.23f+.77f*vis)))*mask;
        out[3*i]=encode(rgb.x);out[3*i+1]=encode(rgb.y);out[3*i+2]=encode(rgb.z);
    }
}
