// Refittable binary hierarchy for triangle crossings of a deforming surface.
// Vertices arrive as the exact float32 points that go into the cache.
#include <algorithm>
#include <cmath>
#include <numeric>
#include <vector>
#include <array>
using namespace std;
namespace {
struct V {
    double x,y,z;
    V operator-(V b) const{return {x-b.x,y-b.y,z-b.z};}
    V cross(V b) const{return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
    double dot(V b) const{return x*b.x+y*b.y+z*b.z;}
};
struct F { int v[3]; };
struct Box {
    float l[3],h[3];
    void join(const Box &a,const Box &b){
        for(int j=0;j<3;j++){l[j]=min(a.l[j],b.l[j]); h[j]=max(a.h[j],b.h[j]);}
    }
    bool hits(const Box& b)const{
        return (h[0]>=b.l[0]) & (h[1]>=b.l[1]) & (h[2]>=b.l[2])
             & (l[0]<=b.h[0]) & (l[1]<=b.h[1]) & (l[2]<=b.h[2]);
    }
};
struct Node {Box b; int l,r;};
struct Tree {
    vector<F> tri;
    vector<Node> nodes;
    vector<int> perm;
    vector<Box> boxes;
    vector<V> points;
    int count,limit,*pairs;
    Tree(int n,int m,const F* f,const float* v):tri(f,f+m),perm(m),boxes(m),points(n){
        iota(perm.begin(),perm.end(),0);
        nodes.reserve(m*2);
        build(0,m,v);
    }
    int build(int p,int q,const float* v){
        int i=nodes.size();
        nodes.push_back({});
        if(q-p<=6){nodes[i].l=-p-1;nodes[i].r=q;return i;}
        auto center=[&](int a,int k){
            auto t=tri[a].v;
            return v[3*t[0]+k]+v[3*t[1]+k]+v[3*t[2]+k];
        };
        float size=-1;
        int k=0;
        for(int j=0;j<3;j++){
            float lo=1e9,hi=-lo;
            for(int s=p;s<q;s++){float c=center(perm[s],j);lo=min(lo,c);hi=max(hi,c);}
            if(hi-lo>size){size=hi-lo;k=j;}
        }
        int mid=(p+q)/2;
        nth_element(perm.begin()+p,perm.begin()+mid,perm.begin()+q,
                    [&](int a,int b){return center(a,k)<center(b,k);});
        nodes[i].l=build(p,mid,v);nodes[i].r=build(mid,q,v);
        return i;
    }
    void refit(const float* v){
        for(int i=0;i<(int)points.size();i++)points[i]={v[3*i],v[3*i+1],v[3*i+2]};
        for(int i=nodes.size()-1;i>=0;--i){
            auto& n=nodes[i];
            if(n.l>=0){n.b.join(nodes[n.l].b,nodes[n.r].b);continue;}
            for(int j=-1-n.l;j<n.r;++j){
                auto &b=boxes[j];
                auto f=tri[perm[j]].v;
                for(int k=0;k<3;k++){
                    float a=v[3*f[0]+k],c=v[3*f[1]+k],d=v[3*f[2]+k];
                    b.l[k]=min(a,min(c,d));b.h[k]=max(a,max(c,d));
                }
                if(j==-1-n.l)n.b=b;else n.b.join(n.b,b);
            }
        }
    }
    // Shared edges are mesh adjacency. For a single shared vertex, still
    // test the opposite edges (a folded fan can cross itself).
    bool cut(const int* a,const int* b){
        V u=points[b[0]],e=points[b[1]]-u,f=points[b[2]]-u,n=e.cross(f);
        double d[3];
        for(int j=0;j<3;j++)d[j]=n.dot(points[a[j]]-u);
        for(int j=0;j<3;j++){
            int k=(j+1)%3;
            if((d[j]>=0 && d[k]>=0)||(d[j]<=0 && d[k]<=0))continue;
            if(a[j]==b[0]||a[j]==b[1]||a[j]==b[2]||a[k]==b[0]||a[k]==b[1]||a[k]==b[2])continue;
            V s=points[a[j]]-u, t=points[a[k]]-u;
            V w=s.cross(t);
            double x=w.dot(e), y=-w.dot(f), z=d[k]-d[j]-x-y;
            if((x>=0&&y>=0&&z>=0)||(x<=0&&y<=0&&z<=0))return true;
        }
        return false;
    }
    void test(int i,int j){
        if(!boxes[i].hits(boxes[j]))return;
        auto a=tri[perm[i]].v,b=tri[perm[j]].v;
        int shared=0;
        for(int k=0;k<3;k++)shared+=(a[k]==b[0])|(a[k]==b[1])|(a[k]==b[2]);
        if(shared>1)return;
        if(cut(a,b)||cut(b,a)){
            if(count<limit){pairs[count*2]=perm[i];pairs[count*2+1]=perm[j];}
            count++;
        }
    }
    void visit(int i,int j){
        auto &a=nodes[i],&b=nodes[j];
        if(i!=j&&!a.b.hits(b.b))return;
        if(a.l<0 && b.l<0){
            for(int p=-1-a.l;p<a.r;p++)for(int q=i==j?p+1:-1-b.l;q<b.r;q++)test(p,q);
        } else if(i==j){visit(a.l,a.l);visit(a.r,a.r);visit(a.l,a.r);}
        else if(a.l<0){visit(i,b.l);visit(i,b.r);}
        else if(b.l<0){visit(a.l,j);visit(a.r,j);}
        else {visit(a.l,b.l);visit(a.l,b.r);visit(a.r,b.l);visit(a.r,b.r);}
    }
};
}
extern "C" {
Tree* make_tree(int n,int m,const F* f,const float* v){return new Tree(n,m,f,v);}
void release(Tree* t){delete t;}
int check(Tree* t,const float* v,int* pairs,int limit){
    t->count=0;t->pairs=pairs;t->limit=limit;t->refit(v);t->visit(0,0);return t->count;
}
}
extern "C" void skin(int count,const double* v,const unsigned short* ids,
                     const float* w,const double* transforms,double *out){
    for(int i=0;i<count;i++,ids+=4,w+=4,v+=3,out+=3){
        out[0]=out[1]=out[2]=0;
        for(int k=0;k<4;k++){
            if (!w[k]) continue;
            auto m=transforms+12*ids[k];
            for(int j=0;j<3;j++,m+=4)
                out[j]+=w[k]*(m[0]*v[0]+m[1]*v[1]+m[2]*v[2]+m[3]);
        }
    }
}
// Jacobi relaxation in local flexion zones only. Keep a fixed exterior.
extern "C" void relax(double* p, int count,const int* ids,const int* ptr,
                      const int* col,const double* val,const double* steps,int iterations){
    vector<double> work(3*count);
    // Retire converged regions without changing simultaneous updates.
    vector<int> live(count);
    iota(live.begin(),live.end(),0);
    int remaining=count;
    for(int it=0;it<iterations;it++){
        int active=0;
        for(int n=0;n<remaining;++n){
            int i=live[n];
            double t=min(1.,steps[i]-it)*.79;
            if(t<=0)continue;
            live[active++]=i;
            double x=0,y=0,z=0;
            for(int k=ptr[i];k<ptr[i+1];++k){
                auto q=p+3*col[k];
                x+=val[k]*q[0]; y+=val[k]*q[1]; z+=val[k]*q[2];
            }
            auto v=p+3*ids[i];
            work[3*i]=(x-v[0])*t;work[3*i+1]=(y-v[1])*t;work[3*i+2]=(z-v[2])*t;
        }
        remaining=active;
        for(int n=0;n<remaining;++n){
            int i=live[n];
            auto v=p+3*ids[i];
            for(int k=0;k<3;k++)v[k]+=work[3*i+k];
        }
    }
}

// Depth envelope along a supplied contact normal. The first two coordinates
// are in sample intervals and z is the physical height in metres.
extern "C" void envelope(const float *p, int nt, const int *tri, int n, float *height){
    for(int i=0;i<nt;i++){
        const float *a=p+3*tri[i*3], *b=p+3*tri[i*3+1], *c=p+3*tri[i*3+2];
        int x0=max(0,(int)ceil(min({a[0],b[0],c[0]})));
        int x1=min(n-1,(int)floor(max({a[0],b[0],c[0]})));
        int y0=max(0,(int)ceil(min({a[1],b[1],c[1]})));
        int y1=min(n-1,(int)floor(max({a[1],b[1],c[1]})));
        if(x0>x1||y0>y1)continue;
        float dx=b[0]-a[0],dy=b[1]-a[1],ex=c[0]-a[0],ey=c[1]-a[1];
        float det=dx*ey-dy*ex;
        if(abs(det)<1e-9f)continue;
        for(int y=y0;y<=y1;y++)for(int x=x0;x<=x1;x++){
            float l=((x-a[0])*ey-(y-a[1])*ex)/det;
            float r=(dx*(y-a[1])-dy*(x-a[0]))/det;
            if(l>=0&&r>=0&&r+l<=1){
                float &h=height[y*n+x];
                h=max(h,a[2]+l*(b[2]-a[2])+r*(c[2]-a[2]));
            }
        }
    }
}

extern "C" int between(Tree *t,const float *v,int *pairs,int limit){
    t->count=0;t->pairs=pairs;t->limit=limit;t->refit(v);
    // Two equal triangle counts, built on disjoint bind-space halves.
    t->visit(t->nodes[0].l,t->nodes[0].r);
    return t->count;
}
