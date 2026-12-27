#include "projection.hpp"
constexpr int POINTS=68;
void pairScene(Look *cast,Pose *state,float *fold,int *modes,V *points,Mesh &m,bool draw){
    for(int i=0;i<2;i++){
        int k=m.v.size();
        V o={cast[i].x,cast[i].y,0};
        Actor actor(cast[i],state[i],fold+17*64*i,modes[i],2,m);
        V *j=points+i*POINTS;
        actor.make(j,draw);
        for(int l=0;l<POINTS;l++)j[l]=o+rotate(j[l],cast[i].angle);
        if(!draw)continue;
        m.part=9;
        if(modes[i]==3)chair(m,cast[i].seat,cast[i].seed);
        place(m,k,o,cast[i].angle);
    }
}
extern "C" void gather(Look *cast,Pose *state,float *fold,int *modes,V *points,int frames){
    Mesh m;
    for(int i=0;i<frames;i++)pairScene(cast,state+2*i,fold,modes,points+POINTS*2*i,m,false);
}
void court(Mesh &m){
    RNG r{432};
    m.part=10;
    for(int j=0;j<5;j++){
        for(int x=-8;x<9;x++)
            plank(m,{x*.566f+j%2*.283f,2.01f+r(-.008f,.008f),.122f+j*.244f},
              {.561f,.422f,.24f},rgb(0x92816b)*r(.67f,1.19f),StoneTile);
    }
    for(int k=-7;k<7;k++)plank(m,{.701f*k,2,1.271f},{.695f,.51f,.108f},rgb(0xa69785)*r(.84f,1.06f),StoneTile);
    for(float x:{-3.2f,-2.08f,1.8f,3.f}){
        V a={x,1.62f,0};V c=rgb(0xac9574);
        m.stick(a,a+Z*4,.195f,.153f,c,30,StoneTile);
        for(int d=0;d<5;d++)plank(m,a+Z*(.046f+.092f*d),{.52f-.019f*d,.52f-.019f*d,.091f},c*r(.77f,1.15f),StoneTile);
    }
    for(float x:{-3.91f,2.751f}){
        V a={x,3.74f,0};
        m.stick(a,a+Z*1.99f,.09f,.039f,rgb(0x513627),9,Frame);
        for(int b=0;b<54;b++){
            V w=a+Z*1.98f+r.disk(.84f)+Z*r(-.36f,.59f);
            m.stick(a+Z*1.19f,w,.018f,.004f,rgb(0x4c3520),5,Frame);
            for(int leaf=0;leaf<61;leaf++){
                V v=w+r.jitter(.185f);
                m.oval(v,r.jitter(.086f),.015f,rgb(0x777747)*r(.63f,1.16f),4,3,LEAF);
            }
        }
    }
}
extern "C" void paint(Look *cast,Pose *state,float *fold,int *modes,Lens *lens,int w,int h,int aa,int count,uint8_t *out){
    omp_set_num_threads(count);
    Mesh m;V points[POINTS*2]={};
    pairScene(cast,state,fold,modes,points,m,true);
    court(m);
    V sun=unit(V{.39f,-.89f,1.06f}),focus=V{0,0,1};
    int side=w>1000?1792:1008;
    Buffer shade(Projection(focus+sun*21,focus,4.81f,side,side,true),true);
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
        for(int j=0;j<aa;j++)for(int i=0;i<aa;i++)rgb+=evaluate(m,image,shade,x*aa+i,y*aa+j,sun,1);
        float dim=1.f-.57f*sq(float(x)/w-.5f)-.47f*sq(float(y)/h-.5f);
        rgb=rgb*(dim*.813f/(aa*aa));
        int k=3*(y*w+x);
        for(float a:{rgb.x,rgb.y,rgb.z})out[k++]=uint8_t(255*powf(film(a),1/2.2f)+.5f);
    }
}
