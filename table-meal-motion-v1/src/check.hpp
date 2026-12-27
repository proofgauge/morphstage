#pragma once
// Triangle intersection including the in-plane axes of coplanar faces.
struct Tri {
    V x[3];
};
bool crossing(const Tri &a,const Tri &b){
    auto apart=[&](V n){
        if(dot(n,n)<1e-28f)return false;
        V ref=a.x[0];
        float u=dot(n,a.x[1]-ref),v=dot(n,a.x[2]-ref);
        float p=dot(n,b.x[0]-ref),q=dot(n,b.x[1]-ref),r=dot(n,b.x[2]-ref);
        return min({0.f,u,v})>max({p,q,r})||max({0.f,u,v})<min({p,q,r});
    };
    V u[3],v[3];
    for(int i=0;i<3;i++){
        u[i]=a.x[(i+1)%3]-a.x[i];v[i]=b.x[(i+1)%3]-b.x[i];
    }
    V n=cross(u[0],u[1]),m=cross(v[0],v[1]);
    if(apart(n)||apart(m))return false;
    for(auto e:u){
        if(apart(cross(n,e)))return false;
        for(auto f:v)if(apart(cross(e,f)))return false;
    }
    for(auto f:v)if(apart(cross(m,f)))return false;
    return true;
}
float gap(const Bound &a,const Bound &b){
    auto pos=[](V l,V h){return V{max(0.f,l.x-h.x),max(0.f,l.y-h.y),max(0.f,l.z-h.z)};};
    return len(pos(a.lo,b.hi)+pos(b.lo,a.hi));
}
struct SectionBox {
    Bound box;int i=-1,j=-1;
    Tri get(const Mesh&m,int h)const{
        Face f=m.f[h];
        return {m.v[f.a].p,m.v[f.b].p,m.v[f.c].p};
    }
    bool contact(const Mesh &m,const SectionBox &other)const{
        if(i<0||other.i<0||!box.overlap(other.box))return false;
        struct Hit{Tri t;Bound b;};
        vector<Hit> aa;
        for(int a=i;a<j;a++){
            Tri t=get(m,a);Bound b;
            for(auto x:t.x)b.include(x);
            if(other.box.overlap(b))aa.push_back({t,b});
        }
        if(aa.empty())return false;
        for(int a=other.i;a<other.j;a++){
            Tri t=get(m,a);Bound b;
            for(auto x:t.x)b.include(x);
            if(!box.overlap(b))continue;
            for(auto &h:aa)if(h.b.overlap(b)&&crossing(h.t,t))return true;
        }
        return false;
    }
};
V closest(V p,V a,V b,V c){
    V ab=b-a,ac=c-a,ap=p-a;
    float d1=dot(ab,ap),d2=dot(ac,ap);
    if(d1<=0&&d2<=0)return a;
    V bp=p-b;
    float d3=dot(ab,bp),d4=dot(ac,bp);
    if(d3>=0&&d4<=d3)return b;
    float vc=d1*d4-d3*d2;
    if(vc<=0&&d1>=0&&d3<=0)return a+ab*(d1/max(1e-15f,d1-d3));
    V cp=p-c;
    float d5=dot(ab,cp),d6=dot(ac,cp);
    if(d6>=0&&d5<=d6)return c;
    float vb=d5*d2-d1*d6;
    if(vb<=0&&d2>=0&&d6<=0)return a+ac*(d2/max(1e-15f,d2-d6));
    float va=d3*d6-d5*d4;
    if(va<=0&&d4>=d3&&d5>=d6)return b+(c-b)*((d4-d3)/max(1e-15f,d4-d3+d5-d6));
    float s=1/max(va+vb+vc,1e-22f);
    return a+ab*(s*vb)+ac*(s*vc);
}
struct Record {
    int pairCount,bodyIntersections,sleeveCross,handOther,forearm,table,grips,armSelf;
    float tipGap,depth,clearance;
    int total;
    struct Mark{int type,a,b;} marks[32];
    void signal(int reason,int a,int b){
        if(total<32)marks[total++]={reason,a,b};
    }
};
void check(Mesh &m,Record &r,Cast d,V*pts,int n,Thing*obj,int*hold){
    r={};r.clearance=10;
    SectionBox b[360];Bound body[13];
    for(auto &v:m.v){
        b[v.part].box.include(v.p);
        if(v.part<300)body[v.part/16].include(v.p);
    }
    for(int k=0;k<int(m.f.size());k++){
        int id=m.v[m.f[k].a].part;
        if(b[id].i<0)b[id].i=k;
        b[id].j=k+1;
    }
    for(int i=0;i<d.count;i++){
        for(int j=i+1;j<d.count;j++){
            r.pairCount++;
            if(!body[i].overlap(body[j]))continue;
            for(int a=1;a<=LH;a++)for(int z=1;z<=LH;z++){
                if(b[16*i+a].contact(m,b[16*j+z])){
                    r.bodyIntersections++;r.signal(1,16*i+a,16*j+z);
                }
            }
        }
        for(int f=0;f<2;f++){
            int sleeve=i*16+RS+f,hand=i*16+RH+f,arm=i*16+RA+f;
            int item=hold[i*2+f];
            if(b[hand].contact(m,b[i*16+HEAD])){
                r.armSelf++;r.signal(6,hand,i*16+HEAD);
            }
            if(b[arm].contact(m,b[i*16+HEAD])){
                r.armSelf++;r.signal(6,arm,i*16+HEAD);
            }
            for(int k=0;k<n;k++){
                int kind=int(obj[k].type),id=300+k;
                if(kind>=Bowl&&kind<=Olives){
                    r.clearance=min(r.clearance,gap(b[sleeve].box,b[id].box));
                    if(b[sleeve].contact(m,b[id])){r.sleeveCross++;r.signal(2,sleeve,id);}
                }
                if(b[arm].contact(m,b[id])){r.forearm++;r.signal(4,arm,id);}
                if(b[hand].contact(m,b[id])){r.handOther++;r.signal(3,hand,id);}
                if(k!=item)continue;
                r.grips++;
                V *p=pts+i*68+16+25*f;
                // True point-to-triangle distance for each terminal pad centre.
                // Bound the error from the finite tessellation by the inner ball.
                for(int h=0;h<5;h++){
                    V tip=p[8+4*h];float best=10;
                    for(int j=b[id].i;j<b[id].j;j++){
                        auto tri=b[id].get(m,j);
                        V q=closest(tip,tri.x[0],tri.x[1],tri.x[2]);
                        best=min(best,len(tip-q));
                    }
                    float R=h==0?.00996f:h==4?.00812f:.0091f;
                    r.tipGap=max(r.tipGap,best-R*.953f);
                    r.depth=max(r.depth,R-best);
                }
            }
            if(d.mode!=4){
                // Main slab and both returns. Test each triangle against a solid slab.
                for(int section:{sleeve,arm,hand}){
                    bool bad=false;
                    for(int k=b[section].i;k<b[section].j&&!bad;k++){
                        auto q=b[section].get(m,k);
                        for(V v:q.x){
                            if(v.z>=d.h||v.z<d.h-.046f||fabsf(v.x)>=d.width)continue;
                            if(v.y<-.29f&&(v.y>-1.194f||(fabsf(v.x)>d.width-.84f&&v.y>-d.end[int(v.x>0)])))bad=true;
                        }
                    }
                    if(bad){r.table++;r.signal(5,section,0);}
                }
            }
        }
    }
}
extern "C" void audit(Cast*d,V *poses,V *poses3d,float *cue,int n,Thing *objects,int *hold,int frames,int threads,Record *results){
    omp_set_num_threads(threads);
    #pragma omp parallel
    {
        Mesh m;m.v.reserve(272000);m.f.reserve(555000);
        #pragma omp for schedule(dynamic,2)
        for(int i=0;i<frames;i++){
            m.v.clear();m.f.clear();
            V *pts=poses3d+68*d->count*i;
            scene(m,*d,poses,pts,cue+10*d->count*i,n,objects+i*n,1,true);
            check(m,results[i],*d,pts,n,objects+i*n,hold+2*d->count*i);
        }
    }
}
