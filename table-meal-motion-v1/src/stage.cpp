#include "projection.hpp"
#include "table.hpp"
void scene(Mesh &m,Cast d,V *poses,V *points,float *cue,int count,Thing *objects,
           int mode,bool audit=false){
    for(int i=0;i<d.count;i++){
        V o=poses[i];
        Guest guest{points+68*i,cue+10*i,{o.x,o.y,0},o.z,i};
        int l=i<2?2:1;
        if(!audit&&(mode==0&&i>3))l=0;
        actor(m,d,guest,l,i*16);
    }
    for(int i=0;i<count;i++){
        m.part=300+i;
        vessel(m,objects[i],d.mode);
    }
    if(!audit)stage(m,d,poses);
}
extern "C" void paint(Cast *data,V *poses,V *points,float *cue,int count,Thing *objects,Lens *lens,int w,int h,int aa,int threads,uint8_t *out){
    Cast d=*data;
    omp_set_num_threads(threads);
    Mesh m;
    m.v.reserve(281000);m.f.reserve(550000);
    scene(m,d,poses,points,cue,count,objects,w>1300);
    V sun=unit(V{-.79f,-.877f,1.36f}),center={0,-.324f,d.h+.233f};
    bool wide=lens->span*len(lens->at-lens->eye)>3.5f;
    int side=wide?2304:w>1100?1600:1104;
    Buffer shade(Projection(center+sun*21,center,wide?12.f:3.357f,side,side,true),true);
    Buffer image(Projection(lens->eye,lens->at,lens->span,w*aa,h*aa,false),false);
    #pragma omp parallel sections
    {
        #pragma omp section
        shade.draw(m);
        #pragma omp section
        image.draw(m);
    }
    #pragma omp parallel for schedule(dynamic,8)
    for(int y=0;y<h;y++)for(int x=0;x<w;x++){
        V rgb;
        for(int j=0;j<aa;j++)for(int i=0;i<aa;i++)rgb+=evaluate(m,image,shade,x*aa+i,y*aa+j,sun,3);
        float dim=1.f-.52f*sq(float(x)/w-.5f)-.389f*sq(float(y)/h-.5f);
        rgb=rgb*(dim*1.11f/(aa*aa));
        int k=3*(y*w+x);
        for(float a:{rgb.x,rgb.y,rgb.z})out[k++]=uint8_t(255*powf(film(a),1/2.2f)+.5f);
    }
}
#include "check.hpp"
extern "C" int visible(Cast*d,V *poses,V *pose,float *cue,int n,Thing *objects,Lens*l,int selected){
    Mesh m;
    scene(m,*d,poses,pose,cue,n,objects,1);
    Buffer screen(Projection(l->eye,l->at,l->span,960,540,false),false);
    screen.draw(m);
    int pixels=0;
    for(int tri:screen.face)if(tri>=0&&m.v[m.f[tri].a].part==300+selected)pixels++;
    return pixels;
}
