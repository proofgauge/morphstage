// Geometry checks independent of camera, occlusion and the lighting pass.
struct T {
    V a,b,c;
    Bound box;
    int part;
    T(V a,V b,V c,int part):a(a),b(b),c(c),part(part){
        box.include(a);box.include(b);box.include(c);
    }
    bool pierce(V x,V y)const{
        V d=y-x,e=b-a,f=c-a,q=cross(d,f);
        float det=dot(e,q);
        if(abs(det)<1.e-13f)return false;
        float u=dot(x-a,q)/det;
        if(u<0||u>1)return false;
        V w=cross(x-a,e);
        float v=dot(d,w)/det;
        if(v<0||u+v>1)return false;
        float t=dot(f,w)/det;
        return t>1.e-5f&&t<.99999f;
    }
    bool test(const T &z)const{
        return box.overlap(z.box)&&(pierce(z.a,z.b)||pierce(z.b,z.c)||pierce(z.c,z.a)||
                z.pierce(a,b)||z.pierce(b,c)||z.pierce(c,a));
    }
};
T tri(const Mesh &m,int i){
    auto f=m.f[i];
    return {m.v[f.a].p,m.v[f.b].p,m.v[f.c].p,m.v[f.a].part};
}
bool separated(Set &s,int i,int j){
    if(!s.bounds[i].overlap(s.bounds[j]))return true;
    V diff=s.origin(j)-s.origin(i);
    for(V d:{unit(diff),forward(s.cast[i].angle),forward(s.cast[i].angle+pi/2)}){
        if(dot(d,diff)<0)d=-d;
        float hi=-1e6f,lo=1e6f;
        for(int k=s.from[i];k<s.to[i];k++)hi=max(hi,dot(s.m.v[k].p,d));
        for(int k=s.from[j];k<s.to[j];k++)lo=min(lo,dot(s.m.v[k].p,d));
        if(hi<lo)return true;
    }
    return false;
}
int pairTest(Set &s,int i,int j){
    int parts=0;
    for(int x=s.initial[i];x<s.final[i];x++){
        T a=tri(s.m,x);
        if(!a.box.overlap(s.bounds[j])||(parts&(1<<a.part)))continue;
        for(int y=s.initial[j];y<s.final[j];y++){
            T b=tri(s.m,y);
            if(a.test(b)){parts|=1<<a.part;break;}
        }
    }
    return parts;
}
bool chairTest(Set &s,int i,int j){
    // Conservative local box enclosing every solid of the chair below cushion,
    // and one for both posts, rails and their heads. Touching the top is legal.
    V o=s.origin(j);
    float h=s.cast[j].seat;
    float angle=-s.cast[j].angle;
    Bound lower={{-.257f,-.216f,-.001f},{.257f,.225f,h}};
    Bound rear={{-.256f,-.222f,h},{.256f,-.155f,h+.486f}};
    for(int u=s.initial[i];u<s.final[i];u++){
        auto f=s.m.f[u];
        Bound box;
        for(int k:{f.a,f.b,f.c})box.include(rotate(s.m.v[k].p-o,angle));
        if(box.overlap(lower)||box.overlap(rear))return true;
    }
    return false;
}
int clothTest(Set &s,int i){
    // Partition the wrap by height. Check against both free forearms, hands,
    // props and the opposite hand. The sleeve yoke and collar are sewn joins.
    vector<T> cells[48],left;
    auto bin=[](float z){return clamp(int(z*25),0,47);};
    Bound arm;
    for(int k=s.from[i];k<s.to[i];k++){
        auto &v=s.m.v[k];if((v.part>=2&&v.part<=4)||v.part==7)arm.include(v.p);
    }
    int hit=0;
    for(int k=s.initial[i];k<s.final[i];k++){
        auto t=tri(s.m,k);
        if(t.part==1&&arm.overlap(t.box)){
            for(int l=bin(t.box.lo.z);l<=bin(t.box.hi.z);l++)cells[l].push_back(t);
        }
        if(t.part==2)left.push_back(t);
        if(((t.part>=2&&t.part<=4)||t.part==7)&&!(hit&(1<<t.part))){
            for(int l=bin(t.box.lo.z);l<=bin(t.box.hi.z);l++)
                for(auto &b:cells[l])if(t.test(b)){hit|=1<<t.part;break;}
        }
        if(t.part==3&&!(hit&32))for(auto &b:left)if(t.test(b)){hit|=32;break;}
    }
    return hit;
}
// Test disjoint panels of the drape against one another. Blocks follow the
// actual garment triangles, not their projection into a viewing direction.
bool crossings(Set &s,int i){
    if(s.cast[i].role==10)return false;
    int start=s.initial[i],end=start,cols=0;
    while(end<s.final[i]&&s.m.v[s.m.f[end].a].part==1)end++;
    while(cols+start<end&&s.m.v[s.m.f[start+cols].a].v==0)cols+=2;
    if(cols==0||(end-start)%cols)return true;
    int rows=(end-start)/cols;
    struct Tile{Bound b;int first,last;};
    vector<Tile> tiles;
    vector<T> faces;faces.reserve(end-start);
    for(int j=start;j<end;j++)faces.push_back(tri(s.m,j));
    for(int y=0;y<rows;y++)for(int x=0;x<cols;x+=8){
        int k=y*cols+x;
        Bound box;
        for(int j=k;j<k+8;j++){box.include(faces[j].box.lo);box.include(faces[j].box.hi);}
        tiles.push_back({box,k,k+8});
    }
    for(int a=0;a<int(tiles.size());a++){
        auto& h=tiles[a];
        for(int b=a;b<int(tiles.size());b++){
            auto& z=tiles[b];
            if(!h.b.overlap(z.b))continue;
            for(int j=h.first;j<h.last;j++){
                if(!faces[j].box.overlap(z.b))continue;
                for(int k=max(j+1,z.first);k<z.last;k++){
                    if(!faces[j].box.overlap(faces[k].box))continue;
                    Face u=s.m.f[j+start],v=s.m.f[k+start];
                    bool sewn=false;
                    for(int l:{u.a,u.b,u.c})for(int r:{v.a,v.b,v.c}){
                        auto &x=s.m.v[l],&y=s.m.v[r];
                        if(l==r||(x.v==y.v&&abs(x.u-y.u)==1))sewn=true;
                    }
                    if(!sewn&&faces[j].test(faces[k]))return true;
                }
            }
        }
    }
    return false;
}
extern "C" void examine(int n,int mood,Look* data,Pose* pose,float* fold,int quality,int w,int threads,float* results,V* prev,V* hist,int capacity,int tick){
    omp_set_num_threads(threads);
    Set s(n,mood,data,pose,fold);
    auto c=camera(s,0,w,w*9/16);
    s.make(c.eye,w,quality);
    #pragma omp parallel for schedule(dynamic,2)
    for(int i=0;i<n;i++){
        float *r=results+12*i;
        Bound box;
        for(int u=s.from[i];u<s.to[i];u++)box.include(c.project(s.m.v[u].p));
        r[0]=box.hi.y-box.lo.y;r[1]=s.to[i]-s.from[i];
        r[2]=s.final[i]-s.initial[i];
        r[3]=clothTest(s,i);
        r[11]=crossings(s,i);
        for(int j=i+1;j<n;j++)if(!separated(s,i,j)){
            int hit=pairTest(s,i,j);
            if(hit){r[4]=hit;r[5]=j+1;}
        }
        if(mood==0)for(int j=0;j<n;j++){
            if(len(s.origin(i)-s.origin(j))>1.32f)continue;
            if(chairTest(s,i,j))r[6]=j+1;
        }
        r[7]=s.bounds[i].lo.z;
        if(!prev)continue;
        if(s.to[i]>capacity){r[8]=-1;continue;}
        for(int j=s.from[i];j<s.to[i];j++){
            const auto &v=s.m.v[j];
            V pos=v.p;
            if(tick){
                V step=pos-prev[j];
                r[8]=max(r[8],len(step));
                if(tick>1){
                    V prevStep=prev[j]-hist[j];
                    if(dot(step,prevStep)<0){
                        float reverse=min(len(step),len(prevStep));
                        if(reverse>r[9]){r[9]=reverse;r[10]=v.part;}
                    }
                }
                hist[j]=prev[j];
            }
            prev[j]=pos;
        }
    }
}
