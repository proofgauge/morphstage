#pragma once
#include "geo.hpp"
struct Look {
    float age,female,hair,beard,variation;
    V skin,hairColor,whiskers,robe,mantle,band;
    float width,bridge,chin,gap,line,phase,hue;
};
struct Pose{float yaw,tilt,bow,lip,blink,gaze,look,anger,surprise,rock;};
struct Head{
    Look a;Pose p;int detail;Mesh &m;
    int resolution(int near,int mid,int far)const{return detail==2?near:detail?mid:far;}
    void face(V root,float extent,bool baby=false){
        float turn=baby?-.4f+p.yaw*.4f:a.hue+p.yaw,tilt=baby?-.1f:p.tilt,bow=baby?.02f:p.bow;
        auto local=[&](float x,float y,float z){
            float u=cosf(tilt)*x+sinf(tilt)*z,v=-sinf(tilt)*x+cosf(tilt)*z;
            return root+rotate({u,y*cosf(bow)+v*sinf(bow),-y*sinf(bow)+v*cosf(bow)},turn)*extent;
        };
        auto skinColor=a.skin*(baby?1.24f:1.f);
        float beard=baby||!a.beard?0:a.beard==1?.021f:a.beard==3?.097f:a.beard==4?.065f:.047f;
        float hair=baby?0:a.hair;
        bool veil=!baby&&a.female&&int(a.variation)%3!=1;
        float sideburn=a.line*.001f;
        float jaw=.077f*a.chin;
        float breadth=.080f*a.width;
        int n=resolution(60,32,18),h=resolution(40,19,12);
        auto surface=[&](float phi,float t){
            float x=sinf(phi),y=cosf(phi),s=t*2-1;
            float k=powf(max(.0001f,1-s*s),.413f);
            float lower=smooth((.46f-t)*3.42f);
            float wide=mix(breadth,jaw*.85f,lower)*k;
            float cheek=expf(-sq((t-.416f)*11))*expf(-sq((abs(x)-.574f)*4.3f));
            float lid=expf(-sq((t-.524f)*17))*expf(-sq((abs(x)-.389f)*7));
            float brow=expf(-sq((t-.602f)*18))*expf(-sq((abs(x)-.452f)*4.4f));
            float chin=expf(-sq((t-.141f)*8))*expf(-sq(x*1.87f));
            float top=.676f+sideburn*4.99f-.38f*(1-y)+.018f*cosf(5*phi+a.phase);
            if(hair==2||hair==5)top+=.123f;
            if(hair==3||hair==5||hair==2)top+=.72f*smooth((t-.611f)*4.3f);
            if(hair==3)top+=.127f;
            if(veil)top=.693f-.49f*(1-y);
            float mop=smooth((t-top)*34);
            float lengths=hair==7?.089f:hair==1?.037f:.018f;
            float locks=(.0035f*cosf(19*phi+3*t)+.002f*sinf(37*phi-7*t))*(veil?.59f:1.f);
            float coat=mop*(1-smooth((t-.92f)*12.51f))*((veil?.021f:hair==0||hair==4?.01f:.008f)+locks);
            float mask=smooth((.23f+.204f*powf(abs(x),2.f)-t)*31)*smooth((y-.08f)*6);
            if(!beard)mask=0;
            float under=mask*beard*(.68f+.28f*cosf(phi)+.07f*sinf(phi*21));
            float z=.228f*t-.007f+mop*.007f-under*lower-.010f*p.lip*smooth((.26f-t)*5);
            z-=mop*(veil?.143f:lengths)*smooth((.21f-y)*3.4f)*smooth((.52f-t)*3);
            V col=mix(skinColor,a.whiskers,mask);
            col=mix(col,veil?a.mantle:a.hairColor,mop);
            col=col*(.87f-.32f*lid+.112f*cheek+.081f*brow+.21f*t+(.105f*mop+.093f*mask)*cosf(phi*27+3*t));
            if(!mop && y>0 && a.age>60){
                col=col*(1-.127f*smooth((t-.624f)*27)*smooth((.736f-t)*16)*powf(wave(171*t+4*x*x),6));
            }
            float skull=mix(.104f,.09f,lower);
            float depth=(skull*k+.009f*cheek-.009f*lid+.005f*brow+.024f*chin+.011f*expf(-sq((t-.276f)*11))*expf(-sq(x*2.9f)))*y-.012f+.009f*lower;
            return Vertex{local(x*(wide+coat+under*.205f),depth+y*(coat+under*.363f),z),{},col,0};
        };
        skin(m,n,h,Flesh,[&](int i,int j){return surface(tau*i/n,float(j)/h);});

        for(int side:{-1,1}){
            V ear=local(side*breadth,-.013f,.094f);
            m.oval(ear,unit(local(0,0,1)-root)*(.031f*extent),.0141f*extent,skinColor*.81f,8,5,Flesh);
            float cx=side*.0312f*a.gap;
            V left=local(cx-.0145f,.086f,.109f),right=local(cx+.0145f,.086f,.109f);
            m.tube({left,local(cx,.092f,.114f-.005f*p.blink),right},.0017f*extent,.0015f*extent,rgb(0x442315),9,0,0,Flesh);
            if(detail==2){
                V o=local(cx,.0902f,.110f);
                m.oval(o,(right-left)*.472f,extent*.0038f*(1-p.blink),rgb(0xb89e82),16,8,Gaze);
                m.oval(local(cx+.009f*p.gaze,.0939f,.110f-.0036f*p.look),unit(local(0,0,1)-root)*(extent*.0043f*(1.01f-p.blink)),extent*(.0048f-.0044f*p.blink),rgb(0x28180d),14,8,Gaze);
            }
            m.tube({local(cx-.017f*side,.092f,.121f-.006f*p.anger),local(cx,.092f,.126f+.003f*a.hue+.008f*p.surprise),local(cx+.018f*side,.079f,.121f)},.0032f*extent,.0015f*extent,a.hairColor*.68f,6,0,0,Hair);
        }
        m.tube({local(0,.079f,.132f),local(0,.106f,.084f),local(0,.093f,.076f)},
            .008f*extent,.013f*extent,skinColor,9,0,0,Flesh);
        m.oval(local(0,.108f,.082f),unit(local(1,0,0)-root)*(.014f*extent),
            .009f*a.bridge*extent,skinColor,8,4,Flesh);
        float lipY=.092f+.097f*beard;
        m.oval(local(0,lipY,.053f-.0045f*p.lip),unit(local(1,0,0)-root)*(.0215f*extent),
            (.0021f+.0066f*p.lip)*extent,rgb(0x371a15),18,8,Flesh);
        for(float dir:{-1.f,1.f}){
            vector<V> v;
            for(int k=0;k<=8;k++){
                float u=k/4.f-1;
                v.push_back(local(u*.023f,lipY+.001f-.009f*u*u,.053f-.0045f*p.lip+dir*(.003f+.006f*p.lip)*(1-u*u)+.002f*p.rock*u*u));
            }
            m.tube(v,.00252f*extent,.00222f*extent,rgb(dir<0?0xa65841:0x773e33),8,0,0,Flesh);
        }
        for(int s:{-1,1})m.oval(local(.009f*s,.111f,.075f),unit(local(1,0,0)-root)*.0032f,.0017f,skinColor*.36f,8,6,Flesh);
        if(beard){
            int k=detail==2?14:8;
            for(int j=0;j<k;j++){
                float a0=-.925f+1.85f*j/(k-1),len=(.019f+beard*(.66f+.29f*wave(9*a0+a.phase)));
                V start=local(.062f*sinf(a0),.095f*cosf(a0),.036f+.013f*abs(a0));
                V end=local(.054f*sinf(a0),.082f*cosf(a0)+.13f*beard,.027f-len*(1-.36f*abs(a0)));
                m.tube({start,mix(start,end,.51f)+forward(turn)*.005f,end},.011f*extent,
                      .003f*extent,a.whiskers*(.72f+.32f*wave(a.phase+j*3.8f)),5,.059f,0,Hair);
            }
        }
        if(veil){
            for(int side:{-1,1}){
                skin(m,15,19,Garment,[&](int i,int j){
                    float u=i/15.f,v=j/19.f;
                    float phi=.624f+1.64f*u+.43f*(1-v);
                    float radius=.108f+.029f*v+.004f*sinf(31*phi+3*v);
                    V point=local(side*radius*sinf(phi),.006f+radius*cosf(phi),.121f-.146f*v+.027f*u+.019f*cosf(5*u)*v);
                    return Vertex{point,{},(i==1?a.band:a.mantle)*(.81f+.131f*sinf(phi*19+v)),0};
                },false);
            }
        }
        if((hair==4||hair==0)&&!veil&&detail==2){
            for(int j=0;j<72;j++){
                float phi=golden*j,u=.72f+.232f*wave(1.37f*j);
                V start=surface(phi,u).p;
                m.oval(start,unit(start-root-Z*.072f)*.007f*extent,.009f*extent,a.hairColor*(.64f+.24f*wave(phi)),6,4,Hair);
            }
        }
    }
};
void chair(Mesh &m,float h,float seed){
    V wood=rgb(0x64402a)*(.74f+.27f*wave(seed)),leather=rgb(0x885933);
    for(float side:{-1.f,1.f}){
        float x=.223f*side;
        plank(m,{x,-.188f,h+.003f},{.051f,.053f,2*h+.006f},wood);
        m.tube({{x,.182f,0},{x,.182f,h*.35f},{x,.182f,h*.72f},{x,.182f,h-.051f}},.022f,.028f,wood,8,0,0,Frame);
        m.stick({x,-.188f,.161f},{x,.182f,.161f},.017f,.017f,wood,6,Frame);
    }
    plank(m,{0,.006f,h-.055f},{.512f,.436f,.031f},wood);
    plank(m,{0,.009f,h-.021f},{.47f,.381f,.042f},leather,Leather);
    plank(m,{0,-.187f,h+.36f},{.449f,.041f,.151f},wood);
    plank(m,{0,-.188f,h+.142f},{.441f,.033f,.053f},wood);
    plank(m,{0,-.189f,h+.43f},{.48f,.053f,.023f},wood*1.4f);
}
struct Cast{
    int mode,count;float seat,h,width,end[2];unsigned seed;
};
struct Guest{V *j;float *cue;V org;float turn;int i;};
enum Section {TORSO=1,ROBE,HEAD,RF,LF,RS,LS,RA,LA,RH,LH};
// The same vertex ranges are used for contact checks and for drawing.
Look look(int i,const Cast &d){
    RNG rng{d.seed+unsigned(9127*i)};
    Look a{};
    bool city=d.mode==3;
    a.age=i?21+rng.pick(53):42;
    a.female=(i%3==1||i==5||i==9||(!i&&city));
    a.hair=city?7:float((i==0||i==1)?0:(i+2)%8);
    a.beard=(!a.female&&!city)?(i?1+(i%3):1):0;
    a.variation=city?1:i+1;
    int robes[]={0xb96f43,0x366367,0x975036,0x987042,0xd0b68e,0x4b6462,0xa79b72,0x613936,0x89909d};
    int coats[]={0x1e4d61,0x8b3f35,0xb79264,0x413b52,0x61755b,0xa5583c,0x5a6952,0xb59769,0x585e48};
    int skinColors[]={0xaf6945,0xb67c5a,0x945435,0xbf885f,0xa56643,0x98583b};
    a.skin=rgb(skinColors[i%6])*rng(.855f,1.16f);
    a.hairColor=rgb(a.age>58?0x867866:i%2?0x30201b:0x241919);
    a.whiskers=a.hairColor*.827f;
    a.robe=rgb(robes[(i+d.mode*2)%9]);
    a.mantle=rgb(coats[(i+d.mode*3)%9])*rng(.813f,1.21f);
    if(i==0&&!city){a.mantle=rgb(d.mode==4?0x476065:0x294e65);a.robe=rgb(0xceb68a);}
    if(i==1&&!city){a.mantle=rgb(0x984536);a.robe=rgb(0xbe9056);}
    a.band=rgb(i%2?0xe3bf7b:0xb8803b);
    a.width=rng(.898f,1.088f);a.bridge=rng(.867f,1.15f);
    a.chin=rng(.91f,1.12f);a.gap=rng(.956f,1.084f);
    a.line=rng(0,4);a.phase=rng.angle();
    return a;
}
void digit(Mesh&m,V a,V b,float r,V c,int k=8){
    m.stick(a,b,r,r*.95f,c,k,Flesh);
    m.oval(a,Z*r,r,c,k,6,Flesh);
}
void hand(Mesh &m, V *p, V color,int high){
    V ax=p[2],back=p[3],u=p[4];
    V w=p[0],c=p[1];
    m.oval(w,Z*.024f,.023f,color,14,9,Flesh);
    int k=high?24:12;
    V knuckle=(p[9]+p[21])*.5f;
    V across=unit(p[9]-p[21]);
    V side=unit(cross(across,knuckle-w));
    if(dot(side,ax)<0)side=-side;
    skin(m,k,18,Flesh,[&](int i,int j){
        float t=j/18.f,phi=tau*i/k;
        V center=mix(mix(w,c,t),mix(c,knuckle,t),t);
        float depth=.021f+.0017f*sinf(pi*t)-.009f*t*t;
        float width=.021f+.018f*smooth(1.66f*t)-.006f*powf(t,5);
        return Vertex{center+across*(width*sinf(phi))+side*(depth*cosf(phi)),{},color*(.875f+.131f*t),0};
    });
    for(int h=0;h<4;h++){
        V root=p[9+4*h];
        m.stick(mix(w,c,.827f)+across*((1.5f-h)*.013f),root,.012f,.0096f,color,10,Flesh);
    }
    m.stick(p[5],c,.0155f,.017f,color,10,Flesh);
    for(int f=0;f<5;f++){
        V *q=p+5+f*4;
        float r=f==0?.00996f:f==4?.00812f:.0091f;
        if(f==0)m.oval(q[0],back*.024f,.016f,color,12,8,Flesh);
        for(int e=0;e<3;e++)digit(m,q[e],q[e+1],r*(1.09f-.047f*e),color*(.968f+.022f*e),high?11:6);
        m.oval(q[3],Z*r,r,color,high?14:8,8,Flesh);
        if(high){
            V tip=unit(q[3]-q[2]),n=unit((f==0?back:-back)+ax*.24f);
            m.oval(q[3]-tip*.004f+n*(r*.799f),tip*.0083f,r*.371f,mix(color,rgb(0xeca980),.348f),8,7,Flesh);
            m.stick(q[1],mix(q[1],q[2],.059f),r*1.062f,r*1.05f,color*.59f,11,Flesh);
        }
    }
}
void actor(Mesh &m,const Cast &d,Guest g,int detail,int offset){
    V *p=g.j;float *e=g.cue;
    bool recline=d.mode==0,floor=d.mode==1,city=d.mode==3,kneel=d.mode==4&&!g.i;
    bool high=detail>=1;
    int nx=detail==2?56:detail?36:22;
    Look a=look(g.i,d);
    auto tag=[&](int id){m.part=id+offset;};
    V right=p[15],back=cross(Z,right);
    tag(TORSO);
    skin(m,nx,24,Garment,[&](int i,int j){
        float t=j/24.f,phi=i*tau/nx;
        float sinp=sinf(phi),c=cosf(phi);
        V z=unit(p[1]-p[0]);
        V across=unit(mix(rotate(X,-g.turn),right,smooth(t)));
        if(recline)across=unit(across-Z*(.311f*t));
        V deep=unit(cross(z,across));
        float neck=smooth((t-.772f)*4.38f);
        float width=.177f+.029f*cosf(t*2*pi)+.027f*t-.152f*neck;
        float depth=.145f+.014f*cosf(7*t)-.083f*neck;
        float folds=.0067f*sinf(phi*13+3*t+a.phase)+.0043f*cosf(19*phi-4*t);
        if(city)folds*=.48f;
        V line=mix(p[0],p[1],t);
        V point=line+across*((width+folds)*sinp)+deep*((depth+folds)*c);
        V col=(t>.319f||city)?a.mantle:a.robe;
        if(!city&&(j==9||j==22||j==23))col=a.band;
        if(!city&&t>.408f&&t<.86f&&abs(sinp-.484f)<.116f)col=mix(a.band,a.mantle,.384f);
        if(city&&t>.43f&&c<0&&abs(sinp)<.054f)col=a.mantle*.56f;
        return Vertex{point,{},col*(.859f+.126f*cosf(phi*13+3*t+a.phase)+.14f*t),0,i/float(nx),t};
    });
    if(!city){
        skin(m,nx,20,Garment,[&](int i,int j){
            float t=j/20.f,phi=tau*i/nx;
            float w=sinf(phi),q=cosf(phi);
            float length=.185f+.041f*w+.024f*q+.019f*cosf(2*phi+a.phase);
            float r=.007f*sinf(13*phi+t*3)+.009f*cosf(9*phi-t*3+a.phase);
            V pos=p[1]+right*(w*(.079f+.145f*smooth(t*1.62f)+r))+back*(q*(.082f+.078f*smooth(t*1.51f)+r))-Z*(length*t+.008f-.016f*r);
            if(recline)pos+=back*t*.101f;
            V c=(j==17||j==19?a.band:(j<2?a.robe:mix(a.mantle,a.robe,.143f)))*(.853f+8*r+.098f*cosf(5*phi+3*t));
            return Vertex{pos,{},c,0};
        });
    }
    m.stick(p[1]-Z*.063f,p[2]+Z*.048f,.060f,.053f,a.skin,16,Flesh);
    if(!city){
        vector<V> binding;
        for(int h=0;h<=36;h++){
            float phi=h*tau/36;
            binding.push_back(p[1]+right*(.087f*sinf(phi))+back*(.088f*cosf(phi))-
              Z*(.023f-.012f*cosf(phi)+.039f*sq(sinf(phi))));
        }
        m.tube(binding,.0135f,.0135f,a.band,8,.065f,a.phase,Trim);
    }else{
        for(float s:{-1.f,1.f}){
            V c=p[1]+right*(s*.04f)-back*.081f-Z*.038f;
            box(m,c,right*(s*.034f)-Z*.026f,back*.017f-Z*.044f-right*(s*.029f),Z*.008f,rgb(0xe8dec9),Garment);
        }
    }
    tag(ROBE);
    V x0=rotate(X,-g.turn),y0=cross(Z,x0);
    if(floor){
        skin(m,nx,19,Garment,[&](int i,int j){
            float t=j/19.f,phi=i*tau/nx,fade=smooth(t);
            V center=g.org-y0*(.165f*(1-fade))+Z*(.007f+t*.238f);
            float fold=.011f*cosf(14*phi+4*t)+.007f*sinf(21*phi-3*t);
            V r=x0*((.327f-.132f*fade+fold)*sinf(phi))+y0*((.282f-.121f*fade+fold)*cosf(phi));
            return Vertex{center+r,{},(j==1?a.band:a.robe)*(.83f+.091f*sinf(14*phi+4*t)),0};
        });
    }else if(recline){
        skin(m,nx,30,Garment,[&](int i,int j){
            float phi=i*tau/nx,t=j/30.f;
            V base=mix(p[0],(p[11]+p[12])*.5f,t);
            float fold=.007f*cosf(11*phi+4*t)+.008f*sinf(23*phi-5*t);
            V v=base+x0*((.211f-.044f*t+fold)*sinf(phi))+Z*((.128f-.052f*t+fold)*cosf(phi)-.035f*sinf(phi));
            v.z=max(.003f,v.z);
            return Vertex{v,{},(j==29?a.band:a.robe)*(.8f+.17f*t+.121f*sinf(11*phi+4*t)),0};
        });
        ellipsoid(m,p[0]+Z*.018f,{.194f,.181f,.129f},a.robe,Garment,nx/2);
    }else if(kneel||city||d.mode==4){
        for(int s:{0,1}){
            V c=city?rgb(0x292d32):a.robe;
            V hip=p[0]+x0*(.082f*(2*s-1));
            m.tube({hip,mix(hip,p[9+s],.71f),p[9+s]},.125f,.087f,c,19,.09f,a.phase,Garment);
            m.oval(p[9+s],Z*.085f,.089f,c,17,9,Garment);
            float u=d.mode==4&&g.i==1&&s==0?.38f:.855f;
            m.tube({p[9+s],mix(p[9+s],p[11+s],u)},.087f,kneel?.068f:.059f,c,17,.077f,a.phase,Garment);
            m.stick(mix(p[9+s],p[11+s],.309f),p[11+s],.061f,.036f,a.skin,16,Flesh);
        }
        ellipsoid(m,p[0],{.187f,.137f,.106f},city?rgb(0x292d32):a.robe,Garment,25);
    }else{
        skin(m,nx,30,Garment,[&](int i,int j){
            float t=j/30.f,phi=i*tau/nx;
            float lap=smooth((t-.56f)*4.83f),rear=smooth((t-.77f)*4.41f);
            float depth=.111f+lap*.201f-.201f*rear;
            float fold=.008f*cosf(13*phi+5*t)+.004f*sinf(17*phi-3*t);
            V v=g.org+x0*((.205f+fold)*sinf(phi))+y0*((depth+fold)*cosf(phi)-.43f+.226f*lap+.165f*rear);
            v.z=.091f+min(t/.638f,1.f)*(d.seat-.086f)+.134f*lap+.069f*rear;
            return Vertex{v,{},(j==2?a.band:a.robe)*(.866f+.121f*cosf(13*phi+5*t)),0};
        });
        ellipsoid(m,p[0],{.187f,.137f,.106f},a.robe,Garment,24);
    }
    tag(HEAD);
    int mark=m.v.size();
    Pose pose{e[0],0,e[1],e[2],e[3],e[4],e[5],0,.167f*e[8],0};
    Head head{a,pose,detail,m};head.face({},1);
    for(int i=mark;i<int(m.v.size());i++){
        auto &v=m.v[i];
        auto turn=[&](V r){return rotate({r.x,-r.y,r.z},-g.turn);};
        v.p=p[2]+turn(v.p);v.n=turn(v.n);
    }
    for(int f=0;f<2;f++){
        tag(RF+f);
        V ankle=p[11+f],toe=p[13+f];
        bool bare=d.mode==4&&g.i==1&&f==0;
        V color=bare?a.skin:city?rgb(0x2f2422):rgb(0x76452b);
        if(!floor){
            m.tube({ankle+y0*.026f,ankle,mix(ankle,toe,.67f),toe},.047f,.037f,color,16,0,0,bare?Flesh:Leather);
            if(bare){
                ellipsoid(m,ankle-Y*.064f+Z*.013f,{.058f,.105f,.047f},color,Flesh,30);
                for(int k=0;k<5;k++)m.oval(toe+X*(.043f-.02f*k)-Y*(.01f-.003f*k),Y*.024f,.012f-.00081f*k,color,12,7,Flesh);
            }
        }
        V shoulder=p[7+f],elbow=p[66+f],wrist=p[16+25*f];
        V arm=unit(elbow-shoulder),fore=unit(wrist-elbow);
        tag(RS+f);
        V e1=unit(cross(arm,abs(arm.x)<.93f?X:Y)),e2=cross(arm,e1);
        m.oval(shoulder+arm*.029f,arm*.088f,.074f,a.mantle,high?22:11,10,Garment);
        skin(m,high?32:15,14,Garment,[&](int i,int j){
            float phi=tau*i/(high?32:15),t=j/14.f;
            float r=.073f-.014f*t+.006f*cosf(7*phi+a.phase+3*t);
            float cut=city?.57f:.73f;
            V c=!city&&(j==11||j==13)?a.band:a.mantle;
            V v=mix(shoulder,elbow,t*cut)+(e1*sinf(phi)+e2*cosf(phi))*r-Z*(.012f*t);
            return Vertex{v,{},c*(.93f+.123f*cosf(7*phi+a.phase+3*t)),0};
        });
        m.stick(mix(shoulder,elbow,city?.513f:.68f)-Z*.008f,mix(shoulder,elbow,city?.569f:.728f)-Z*.012f,.066f,.059f,a.mantle*.59f,26,Garment);
        tag(RA+f);
        m.stick(mix(shoulder,elbow,.45f),elbow,.049f,.044f,a.skin,16,Flesh);
        m.oval(elbow,arm*.046f,.046f,a.skin*.839f,16,8,Flesh);
        m.tube({elbow,elbow+fore*.063f,mix(elbow,wrist,.6f),wrist},.045f,.021f,a.skin,high?20:10,0,0,Flesh,0,1.41f);
        tag(RH+f);
        hand(m,p+16+25*f,a.skin,high);
    }
}
