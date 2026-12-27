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
    int count,mood;
    Look* cast;Pose* pose;float* table;
    V center;
    Set(int n,int k,Look* data,Pose* keys,float* cloth):count(n),mood(k),cast(data),pose(keys),table(cloth){
        for(int j=0;j<n;j++)center+=origin(j)/n;
        center.z=.83f;
    }
    V origin(int i)const{return V{cast[i].x,cast[i].y,0}+forward(cast[i].angle)*pose[i].travel;}
    void make(V eye,int width,int check){
        vector<Mesh> locals(count);bounds.resize(count);initial.resize(count);final.resize(count);from.resize(count);to.resize(count);
        #pragma omp parallel for schedule(dynamic,4)
        for(int i=0;i<count;i++){
            // Select once at start of the shot, independent of head sway and depth changes.
            V reference{cast[i].x,cast[i].y,0};
            int quality=mood==3?0:len(eye-reference)<8.95f?2:1;
            if(mood==2)quality=abs(cast[i].y+(eye.y<center.y?5.3f:-5.3f))<5.4f?2:1;
            if(check&&mood!=3)quality=check;
            auto &local=locals[i];
            Actor(cast[i],pose[i],table+1088*i,mood,quality,local).make();
            place(local,0,origin(i),cast[i].angle);
            for(auto &v:local.v)bounds[i].include(v.p);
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
        }
    }
    void props(){
        if(mood==0){
            for(int j=0;j<count;j++){
                int k=m.v.size();chair(m,cast[j].seat,cast[j].phase);place(m,k,origin(j),cast[j].angle);
            }
            for(int i=0;i<16;i++){
                V q=forward(i*tau/16)*8.2f;
                m.tube({q,q+Z*.28f,q+Z*.41f,q+Z*3.8f,q+Z*4.11f},.318f,.26f,rgb(0xbda27d),18,.061f,0,Frame);
                plank(m,q+Z*.158f,{.74f,.74f,.316f},rgb(0x73583d));
                for(float height:{.33f,.388f,3.59f,3.725f}){
                    m.stick(q+Z*height,q+Z*(height+.052f),.369f,.342f,rgb(0x91704b),24,Frame);
                }
                V axis=forward((i+.5f)*tau/16),right=cross(axis,Z);
                for(float sign:{-1.f,1.f}){
                    V arm=right*sign;
                    box(m,axis*9.47f+arm*1.33f+Z*2.5f,arm*1.18f,axis*.185f,Z*5,rgb(0x8c775d),StoneTile);
                    box(m,axis*9.25f+arm*.826f+Z*1.99f,arm*.187f,axis*.34f,Z*2.36f,rgb(0x966d4c),StoneTile);
                }
                for(int j=-2;j<=2;j++)box(m,axis*9.49f+right*(.235f*j)+Z*2.23f,
                    right*.048f,axis*.06f,Z*2.81f,rgb(0x654434),Frame);
                for(float h:{1.42f,2.08f,2.74f})box(m,axis*9.49f+Z*h,right*1.48f,axis*.071f,Z*.061f,rgb(0x654434),Frame);
                box(m,axis*9.4f+Z*.485f,right*3.86f,axis*.331f,Z*.97f,rgb(0x764630),StoneTile);
                box(m,axis*9.38f+Z, right*3.91f,axis*.412f,Z*.086f,rgb(0xbfa57a),StoneTile);
                box(m,axis*9.41f+Z*4.76f,right*3.86f,axis*.31f,Z*3.26f,rgb(0x754932),StoneTile);
            }
        }
    }
};
Projection camera(Set &s,int v,int w,int h){
    V k=s.center;
    if(s.mood==0){
        if(v==0)return {{1.28f,-.738f,1.65f},{-4.57f,-.212f,1.021f},1.769f,w,h,false};
        if(v==3)return {{.31f,-.784f,1.51f},{-4.24f,-.054f,1.055f},1.065f,w,h,false};
        if(v==1)return {{-7.27f,-2.515f,2.91f},{-.467f,-.37f,.515f},1.841f,w,h,false};
        return {{0,-.02f,22},{0,0,.5f},24.86f,w,h,true};
    }
    if(s.mood==3){
        float l=max(50.f,w*.053f);
        return {k+V{0,v==2?-.01f:v==1?40.f:-40.f,v==2?52.f:10.f},k,l,w,h,true};
    }
    float f=s.mood==2?1:-1;
    if(v==2)return {k+V{0,-.02f,29},k,s.mood==2?29.3f:19.56f,w,h,true};
    if(v==3) return {k+V{-.38f,(s.mood==2?-10.82f:-7.72f),1.14f},k+Z*.36f,1.34f,w,h,false};
    V eye=k+V{.522f,(v==1?-f:f)*(s.mood==2?15.7f:13.41f),3.68f};
    return {eye,k-Z*.26f,s.mood==2?1.04f:1.142f,w,h,false};
}
float film(float x){
    return sat((x*(2.51f*x+.03f))/(x*(2.43f*x+.59f)+.14f));
}
V evaluate(const Mesh &m,Buffer &v,Buffer &shadow,int i,int j,V sun,int mood){
    int k=i+j*v.c.w;
    int id=v.face[k];V p,n,col;int mat;
    bool hall=mood==0;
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
            if(mood==2){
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
            if(hall&&h>.535f&&line<.293f){
                float dy=abs(h-.782f);
                bool mark=(dy<.021f&&line<.218f)||(dy<.077f&&line<.069f);
                col=mark?rgb(0x512b22):line>.243f||h<.548f?rgb(0x946336):rgb(0xead9ad);
                if(line>.262f&&line<.277f)col=rgb(0xedc787);
            }
            if(!hall&&((h<.088f&&h>.063f)||(h>.524f&&h<.557f)))col=col*.43f;
            if(hall&&h>.525f&&h<.548f&&line>.307f)col=col*.58f;
            float grain=.921f+.079f*cosf(phi*29+5*h);
            col=col*grain;
        }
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
    if(hall)color=color*(1-.61f*smooth((len(p)-5.6f)*.29f));
    else color=mix(color,V{.934f,.741f,.51f},sat((len(p-v.c.at)-5.31f)*(mood==3?.0038f:.021f)));
    return color;
}
extern "C" void render(int n,int mood,Look* cast,Pose* pose,float* fold,int view,int w,int h,int aa,int threads,uint8_t* out){
    omp_set_num_threads(threads);
    Set s(n,mood,cast,pose,fold);auto c=camera(s,view,w,h);c.w*=aa;c.h*=aa;c.scale*=aa;
    s.make(c.eye,w,0);s.props();
    V sun=unit(mood==0?V{.81f,1.18f,1.81f}:V{-.74f,-.53f,1.41f});
    float span=mood==3?43:mood==2?22:18;
    int size=w>=1200?2240:1460;
    Buffer shade(Projection(s.center+sun*39,s.center,span,size,size,true),true);
    Buffer image(c,false);
    #pragma omp parallel sections
    {
        #pragma omp section
        shade.draw(s.m);
        #pragma omp section
        image.draw(s.m);
    }
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        V rgb;
        for(int j=0;j<aa;j++)for(int i=0;i<aa;i++)
            rgb+=evaluate(s.m,image,shade,x*aa+i,y*aa+j,sun,mood);
        rgb=rgb*(.792f/(aa*aa));
        int k=3*(y*w+x);
        for(float a:{rgb.x,rgb.y,rgb.z})out[k++]=uint8_t(255*powf(film(a),1/2.2f)+.5f);
    }
}

#include "checks.hpp"
