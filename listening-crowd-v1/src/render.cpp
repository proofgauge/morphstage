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
struct Set{
    Mesh m;
    vector<int> from,to,initial,final;
    vector<Bound> bounds;
    int count,mood,cols,host=-1;
    Look* cast;Pose* pose;float* table;
    V center;
    Set(int n,int k,Look* data,Pose* keys,float* cloth):count(n),mood(k),cast(data),pose(keys),table(cloth){
        cols=n==8?4:n==30?6:n==80?10:20;
        for(int j=0;j<n;j++){
            center+=V{cast[j].x,cast[j].y,cast[j].pace}/n;
            if(cast[j].role==6)host=j;
        }
        center.z+=.83f;
    }
    int level(int j) const {
        int row=j/cols;
        if(count<=8)return 2;
        if(row<=((int)count/cols-1)*.22f)return 2;
        if(row<=((int)count/cols-1)*.59f)return 1;
        return 0;
    }
    V origin(int i)const{return V{cast[i].x,cast[i].y,cast[i].pace}+forward(cast[i].angle)*pose[i].travel;}
    void build(int i,Mesh &local,V *points,bool draw,const Mesh *head=nullptr){
        int parent=cast[i].role==10?host:i;
        Look a=cast[parent];Pose p=pose[parent];
        if(parent!=i){
            a.role=10;a.skin=cast[i].skin;
            p.yaw+=.383f*pose[i].yaw;
        }
        Actor x(a,p,table+1088*parent,mood,level(i),local);
        x.make(points,draw,head);
        V o=origin(parent);float turn=a.angle;
        for(int k=0;k<18;k++)points[k]=o+rotate(points[k],turn);
        if(draw)place(local,0,o,turn);
    }
    void make(int *counts=nullptr){
        vector<Mesh> locals(count);
        from.resize(count);to.resize(count);initial.resize(count);final.resize(count);
        // Shared back-row head shapes, instanced with the live neck rotation.
        Mesh heads[29];
        for(int i=0;i<count;i++){
            if(level(i)>0||cast[i].role==10)continue;
            auto &head=heads[int(cast[i].variation)];
            if(!head.v.empty())continue;
            Look a=cast[i];a.hue=0;a.phase=.37f*a.variation;
            Pose zero={};
            Actor sample(a,zero,table+1088*i,mood,0,head);
            sample.face({},sample.extent);
        }
        #pragma omp parallel for schedule(dynamic,3)
        for(int i=0;i<count;i++){
            int detail=level(i);
            int reserve=detail==2?6900:detail?3100:1850;
            auto &l=locals[i];l.v.reserve(reserve);l.f.reserve(reserve*2);
            V points[18];
            build(i,l,points,true,detail==0&&cast[i].role!=10?&heads[int(cast[i].variation)]:nullptr);
        }
        size_t nv=0,nf=0;
        for(auto &x:locals){nv+=x.v.size();nf+=x.f.size();}
        m.v.reserve(nv+52000);m.f.reserve(nf+90000);
        for(int i=0;i<count;i++){
            auto &l=locals[i];int offset=m.v.size();
            from[i]=offset;m.v.insert(m.v.end(),l.v.begin(),l.v.end());to[i]=m.v.size();
            initial[i]=m.f.size();
            for(Face f:l.f)m.tri(f.a+offset,f.b+offset,f.c+offset,f.mat);
            final[i]=m.f.size();
            if(counts)counts[i]=l.f.size();
        }
    }
    void props(){
        auto stone=rgb(0xb79c76),timber=rgb(0x6d482b);
        int rows=count/cols;
        if(mood==0){
            for(int i=0;i<count;i++){
                int a=m.v.size();
                plank(m,{0,.141f,-.014f},{.806f,.886f,.028f},rgb(0x91714a),Leather);
                for(float d:{-1.f,1.f})plank(m,{d*.353f,.141f,-.003f},{.023f,.86f,.01f},rgb(0x52372a),Leather);
                place(m,a,origin(i),cast[i].angle);
            }
        }
        if(mood==2){
            for(int r=0;r<rows;r++)for(int i=-cols;i<=cols;i++){
                float z=r*.44f,y=r*1.087f;
                V p={i*1.337f,y+.2975f,z+.22f};
                plank(m,p,{1.33699f,1.087f,.44f},stone*(.731f+.258f*wave(r*7.336f+i*3.61f)),StoneTile);
                plank(m,p-Y*.545f+Z*.166f,{1.335f,.013f,.029f},stone*1.029f,StoneTile);
            }
        }
        if(mood==3){
            for(int i=0;i<count;i++){
                int a=m.v.size();chair(m,cast[i].seat,cast[i].phase);place(m,a,origin(i),cast[i].angle);
            }
            float far=rows*1.264f+.6f;
            plank(m,{0,far,2.7f},{cols*2.36f,.35f,5.4f},stone*.646f,StoneTile);
            for(int i=-cols/2;i<=cols/2;i++){
                V p={i*2.21f,far-.4f,0};
                plank(m,p+Z*.72f,{2.165f,.42f,1.44f},rgb(0x855647),StoneTile);
                plank(m,p+Z*1.44f,{2.203f,.49f,.082f},stone*.814f,StoneTile);
                plank(m,p+Z*2.969f,{.921f,.243f,2.257f},rgb(0x453227),Frame);
                for(int j=-2;j<=2;j++)plank(m,p+X*(.17f*j)-Y*.137f+Z*2.965f,{.024f,.077f,2.225f},timber);
                for(int j=0;j<7;j++)plank(m,p-Y*.144f+Z*(1.872f+.353f*j),{.899f,.079f,.032f},timber);
            }
        }
        if(mood==4){
            for(int i=0;i<=cols;i+=cols<=6?cols:4){
                V p={(i-.5f*cols)*1.014f,-.16f,0};
                for(int j=0;j<9;j++)plank(m,p+Z*(.131f+j*.263f),{.235f,.507f,.26f},stone*(.73f+.24f*wave(j*23.4f)),StoneTile);
                if(i<cols)plank(m,p+X*(.507f*min(4,cols-i))+Z*2.362f,{1.014f*min(4,cols-i),.53f,.214f},timber);
            }
            for(float sign:{-1.f,1.f}){
                V p={sign*(.507f*cols+.179f),-.16f,0};
                plank(m,p+X*(sign*6.0f)+Z*2.3f,{12.f,.391f,4.6f},stone,StoneTile);
                for(int j=0;j<6;j++)plank(m,p+Y*(.19f*j)+Z*1.111f,{.076f,.186f,2.222f},timber);
            }
            plank(m,{0,-.16f,3.386f},{cols*1.014f+.42f,.49f,1.826f},stone,StoneTile);
            plank(m,{0,-.718f,-.071f},{cols*1.014f+.41f,.388f,.136f},stone,StoneTile);
        }
    }
};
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
            if(line>=0)return mix(V{1.23f,1.16f,.94f},V{.265f,.473f,.61f},smooth(line*2.71f));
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
        if(mat==Garment||mat==Hair||mat==Flesh)col=col*(.922f+.146f*noise(178*(p.x+p.y),156*p.z));
    }
    float l=shadow.light(p),nl=sat(dot(n,sun));
    V ambient=hall?V{.393f,.385f,.38f}:V{.53f,.585f,.69f};
    V direct=hall?V{1.14f,.965f,.727f}:V{1.735f,1.488f,1.08f};
    if(hall){
        float beams=.5f+.5f*cosf(.998f*p.x-1.68f*p.y-.61f*p.z);
        direct=direct*(.57f+.44f*beams);
    }
    float h=.63f+.27f*n.z+.12f*nl;
    V color=col*(ambient*h+direct*(l*nl));
    if(mat==Flesh)color+=col*V{.181f,.091f,.048f}*(1-l*.7f);
    if(mat==Hair)color+=V{.037f,.028f,.021f}*(.31f+.69f*nl)*l;
    if(hall)color=color*(1-.29f*smooth((len(p-v.c.at)-3.4f)*.109f));
    else color=mix(color,V{.934f,.741f,.51f},sat((len(p-v.c.at)-5.31f)*(mood==3?.0038f:.0062f)));
    return color;
}
struct Lens{V eye,at;float span;float ortho;};
extern "C" void render(int n,int mood,Look* cast,Pose* pose,float* fold,Lens *lens,int w,int h,int aa,int threads,uint8_t* out,int *counts,int *visible){
    omp_set_num_threads(threads);
    Set s(n,mood,cast,pose,fold);
    Projection c(lens->eye,lens->at,lens->span,w*aa,h*aa,lens->ortho>0);
    s.make(counts);s.props();
    V sun=unit(mood==3?V{.81f,-1.18f,1.81f}:V{-.74f,-.79f,1.41f});
    float span=max(s.cols*1.624f,12.f);
    int size=w>=1200?2096:1420;
    Buffer shade(Projection(s.center+sun*39,s.center,span,size,size,true),true);
    Buffer image(c,false);
    #pragma omp parallel sections
    {
        #pragma omp section
        shade.draw(s.m);
        #pragma omp section
        image.draw(s.m);
    }
    for(int id:image.face){
        if(id<0||id>=s.final.back())continue;
        int p=upper_bound(s.final.begin(),s.final.end(),id)-s.final.begin();
        visible[p*2]++;
        if(s.m.v[s.m.f[id].a].part==0)visible[p*2+1]++;
    }
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        V rgb;
        for(int j=0;j<aa;j++)for(int i=0;i<aa;i++)
            rgb+=evaluate(s.m,image,shade,x*aa+i,y*aa+j,sun,mood);
        float dim=1.f-.271f*sq(float(x)/w-.5f)-.316f*sq(float(y)/h-.5f);
        rgb=rgb*(dim*.716f/(aa*aa));
        int k=3*(y*w+x);
        for(float a:{rgb.x,rgb.y,rgb.z})out[k++]=uint8_t(255*powf(film(a),1/2.2f)+.5f);
    }
}
extern "C" void extract(int n,int k,Look* cast,Pose* keys,float* fold,int nf,V *out){
    #pragma omp parallel for num_threads(4)
    for(int j=0;j<nf;j++){
        Set s(n,k,cast,keys+n*j,fold);
        Mesh m;
        for(int i=0;i<n;i++)s.build(i,m,out+18*(i+n*j),false);
    }
}
// Vertical ray from the nominal support down to a surface. The unmodelled base floor is z=0.
float floorHeight(Mesh &m,V xy){
    float best=0;
    for(auto f:m.f){
        V a=m.v[f.a].p,u=m.v[f.b].p-a,v=m.v[f.c].p-a;
        float det=u.x*v.y-u.y*v.x;
        if(abs(det)<1.e-9f)continue;
        V h=xy-a;
        float p=(h.x*v.y-h.y*v.x)/det,q=(u.x*h.y-u.y*h.x)/det;
        if(p<-.00001f||q<-.00001f||p+q>1.00001f)continue;
        float hit=a.z+u.z*p+v.z*q;
        if(hit<xy.z+.083f)best=max(hit,best);
    }return best;
}
extern "C" void support(int n,int k,Look *cast,Pose *pose,float *fold,Lens *lens,float* stats,V* bounds,float* center){
    Set s(n,k,cast,pose,fold);
    s.props();
    Bound b;
    for(int i=0;i<n;i++){
        V pt[18];Mesh person;
        s.build(i,person,pt,true);
        for(auto &v:person.v)b.include(v.p);
        float *row=stats+6*i;
        if(cast[i].role==10)continue;
        for(int j=0;j<2;j++){
            float low=1e6f;
            for(auto &v:person.v)if(v.part==7&&len(v.p-pt[14+j])<.155f)low=min(low,v.p.z);
            row[j]=low-pt[14+j].z;
            row[j+2]=floorHeight(s.m,pt[14+j])-cast[i].pace;
        }
        if(k==0||k==2||k==3){
            float bottom=1e6f;
            for(auto v:person.v)if(v.part==9)bottom=min(bottom,v.p.z);
            row[4]=bottom-pt[16].z;
            row[5]=floorHeight(s.m,pt[16])-pt[16].z;
        }
    }
    bounds[0]=b.lo;bounds[1]=b.hi;
    Projection view(lens->eye,lens->at,lens->span,512,288,lens->ortho>0);
    Buffer buf(view,true);buf.draw(s.m);
    // The central nine rays should be clear all the way to the near row.
    for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++)
        *center++=buf.depth[(144+3*y)*512+256+3*x];
}
