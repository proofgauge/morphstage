#pragma once
#include "geo.hpp"
struct Look {
    float x,y,angle,height,bulk,age,female,hair,beard,variation;
    V skin,hairColor,whiskers,robe,mantle,band;
    float width,bridge,chin,gap,line,seed,role,delay,span,phase,seat,pace,clothWidth,drop,sleeve,belt,outer,hue;
};
struct Pose{float travel,yaw,tilt,bow,side,breath,hand,speak,blink,gaze;V foot[2];float arm,sway,lip,engaged,lean,rock,twist,anger,surprise,rub,look,leave;float armset[2][10];};
static_assert(sizeof(Look)==46*sizeof(float)&&sizeof(Pose)==48*sizeof(float));
struct Actor{
    Look a;Pose p;float *fold;
    int mood,detail;
    bool seated,walk;
    float scale,width,shoulder,hip;
    V collar,neck;float extent;
    Mesh &m;
    Actor(Look a,Pose p,float *table,int mood,int detail,Mesh &m):
        a(a),p(p),fold(table),mood(mood),detail(detail),seated(mood==0||mood==2||mood==3),walk(false),m(m){
        scale=a.height/1.72f;width=clamp(a.bulk*.88f+.12f*scale,.824f,1.127f);
        hip=seated?a.seat+.107f*scale:(.063f+.85f*cosf(.07156f))*scale-.00093f;
        shoulder=hip+(seated?.504f:.512f)*scale+p.breath;
        float lean=(seated?.057f:.021f)+.072f*p.bow+p.lean;
        collar={p.side+.042f*p.sway,lean,shoulder+.028f};
        neck=collar+V{0,.025f,.036f};extent=scale*.62f+.38f;
    }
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
        int n=resolution(100,36,24),h=resolution(62,28,16);
        auto surface=[&](float phi,float t){
            float x=sinf(phi),y=cosf(phi),s=t*2-1;
            float k=powf(max(.0001f,1-s*s),.413f);
            float lower=smooth((.46f-t)*3.42f);
            float wide=mix(breadth,jaw*.85f,lower)*k;
            float cheek=expf(-sq((t-.416f)*11))*expf(-sq((abs(x)-.574f)*4.3f));
            float lid=expf(-sq((t-.524f)*17))*expf(-sq((abs(x)-.389f)*7));
            float brow=expf(-sq((t-.602f)*18))*expf(-sq((abs(x)-.452f)*4.4f));
            float chin=expf(-sq((t-.141f)*8))*expf(-sq(x*1.87f));
            float top=.615f+sideburn*4.99f-.38f*(1-y)+.018f*cosf(5*phi+a.phase);
            if(hair==2||hair==5)top+=.123f;
            if(hair==3||hair==5||hair==2)top+=.72f*smooth((t-.611f)*4.3f);
            if(hair==3)top+=.127f;
            if(veil)top=.693f-.49f*(1-y);
            float mop=smooth((t-top)*34);
            float lengths=hair==7?.089f:hair==1?.037f:.018f;
            float locks=(.0035f*cosf(19*phi+3*t)+.002f*sinf(37*phi-7*t))*(veil?.59f:1.f);
            float coat=mop*((veil?.021f:hair==0||hair==4?.015f:.008f)+locks);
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
        if((hair==4||hair==0)&&!veil&&detail==2){
            for(int j=0;j<81;j++){
                float phi=golden*j,u=.72f+.232f*wave(1.37f*j);
                V start=surface(phi,u).p;
                m.oval(start,Z*.009f*extent,.006f*extent,a.hairColor*(.64f+.24f*wave(phi)),6,4,Hair);
            }
        }
    }
    void clothes(){
        int n=resolution(112,60,28),ny=seated?resolution(72,40,28):resolution(68,40,24);
        int variant=int(a.variation);
        bool shawl=!seated&&(a.outer||variant%3!=1);
        float H=scale;
        float bottom=seated?(mood==0?.009f:.126f):max(.13f,clamp(1.33f-a.drop*1.61f,.132f,.27f)*H);
        float size=clamp(a.clothWidth,.82f,1.08f);
        skin(m,n,ny,Garment,[&](int i,int j){
            float u=float(i)/n,v=float(j)/ny,phi=tau*u,s=sinf(phi),c=cosf(phi);
            float F=fold[int(v*16+.5f)*64+int(u*64+.5f)%64];
            float lower=smooth((.55f-v)*2.91f);
            float swing=p.arm*(1-v)*.32f;
            float torsion=p.twist;
            float front=smooth(.49f+.69f*c);
            V base;float w,d;
            if(seated){
                // Closed cross-sections run from the hem over the knees to the neck.
                float zz=v>=.35f?a.seat:mix(bottom,a.seat,v/.35f);
                float knee=smooth((v-.35f)*10);
                float lap=smooth((v-.45f)*10);
                float trunk=smooth((v-.54f)*2.19f);
                float y=mix(.446f,.213f,knee);
                y=mix(y,.072f,lap);
                y=mix(y,collar.y,trunk);
                w=mix(.216f,.21f*width,knee)+.021f*trunk*width;
                d=mix(.123f,.302f,knee)-.167f*lap+.017f*trunk;
                // First clear the board, then turn around the thighs.
                zz+=min(1.f,max(0.f,(v-.45f)*10))*.186f;
                zz+=min(1.f,max(0.f,(v-.55f)/.45f))*(collar.z-a.seat-.186f);
                zz+=front*.086f*smooth((v-.31f)*7.14f)*(1-smooth((v-.45f)*10));
                if(mood==0){
                    w=mix(.332f,.196f*width,smooth((v-.187f)*3.09f));
                    d=mix(.233f,.16f,smooth((v-.236f)*3.317f));
                    y=mix(.167f,.031f,smooth((v-.321f)*4.626f));
                    y=mix(y,collar.y,trunk);
                    zz=.024f+.207f*smooth(v/.54f)+max(0.f,(v-.54f)/.46f)*(collar.z-.231f);
                }
                base={collar.x*trunk,y,zz};
            }else{
                float z=mix(bottom,collar.z,v);
                float k=smooth((v-.257f)*1.76f);
                float shoulderBand=smooth((v-.668f)*4.92f);
                float width0=.239f*size+.016f*sinf(a.phase+2*v);
                w=mix(width0,.161f,k)*width+.069f*shoulderBand*width;
                w=min(w,(.182f+.062f*(1-smooth((v-.09f)*2.81f))+.061f*smooth((v-.554f)*3.6f))*width);
                float lift=walk?max(p.foot[0].z,p.foot[1].z):0;
                float swingSide=mix(p.foot[0].y,p.foot[1].y,smooth(.5f+s*1.71f));
                w=max(w,.238f*(1-smooth((v-.129f)*4.93f)));
                d=(.167f-.038f*k+.024f*shoulderBand)*width+.095f*lower;
                base={collar.x*k+.021f*p.sway*(1-k),collar.y*k+lower*swingSide*.81f,z+lower*lift};
            }
            float edge=smooth((v-.875f)/.125f);
            w=mix(w,.072f*width,edge);d=mix(d,.067f,edge);
            float wrinkle=F*(.59f+lower*.78f)+(.003f+.004f*lower)*sinf(19*phi+v*3+1.25f*p.sway);
            float h=lower*(.014f*sinf(7*phi+a.seed+v*4)+.008f*cosf(17*phi+3*v));
            wrinkle*=.41f+.59f*smooth(v*4.2f);
            if(!seated)wrinkle*=1-.459f*smooth((v-.151f)*6)*smooth((.642f-v)*6);
            if(seated){
                h*=1-smooth((v-.21f)*8);
                wrinkle*=.65f+.49f*smooth((v-.57f)*5);
            }
            if(seated&&v>.565f){
                // Sweep the mantle into the hanging band.
                wrinkle+=.017f*smooth((v-.565f)*18)*smooth((.287f-abs(s+.073f*c))*16);
            }
            V local={s*(w+wrinkle),c*(d+wrinkle),h};
            V pt=base+rotate(local,torsion*smooth((v-.49f)*2));
            V color=a.robe;
            float cap=.565f+.088f*sinf(phi)*cosf(a.seed)+.074f*abs(c);
            if((seated||shawl)&&v>=.71f)color=a.mantle;
            if(!seated){
                float belt=clamp(.37f*a.belt,.016f,.045f);
                if(abs(v-.551f)<belt)color=a.band;
                if(shawl&&abs(v-.695f)<.012f)color=mix(a.band,a.mantle,.28f);
                if(shawl&&v>.71f&&abs(s-.28f)<.065f)color=a.mantle*.85f;
            }
            if(j==0||(j==1&&variant%3==1))color=mix(color,a.band,.63f);
            float hemLight=.67f+.31f*v+.054f*sinf(phi*21+a.seed)+.13f*cosf(12*phi+v*3)+2*F;
            if(seated){
                float edgeDist=abs(s+.071f*c);
                if(v>.67f)color=a.mantle;
                if(v>.665f && edgeDist<.071f) color=mix(a.robe,a.mantle,.132f);
                if(abs(v-.658f)<.014f)color=a.band;
            }
            return Vertex{pt,{},color*hemLight,0,u,v};
        });
    }
    V headAt(float x,float y,float z)const{
        float tilt=p.tilt,turn=a.hue+p.yaw,bow=p.bow;
        float u=cosf(tilt)*x+sinf(tilt)*z,v=-sinf(tilt)*x+cosf(tilt)*z;
        return neck+rotate({u,y*cosf(bow)+v*sinf(bow),-y*sinf(bow)+v*cosf(bow)},turn)*extent;
    }

    #include "arms.hpp"
    void make(V* j,bool draw=true){
        j[0]={seated?0.f:.033f*p.sway,0,hip};j[1]=collar;
        j[2]=headAt(0,.067f,.002f);j[3]=headAt(0,.114f,.085f);
        j[4]=headAt(-.0312f*a.gap,.096f,.109f);j[5]=headAt(.0312f*a.gap,.096f,.109f);
        j[14]=p.foot[0];j[15]=p.foot[1];j[16]={0,0,a.seat};j[17]=headAt(0,0,.228f);
        for(int i=0;i<2;i++){
            float s=i?1:-1;
            j[18+i]=j[0]+X*(s*.095f*width);
            j[22+i]=p.foot[i]+Z*(.063f*scale);
            if(!seated){
                V d=j[22+i]-j[18+i];
                V bend=unit(Y-unit(d)*dot(Y,unit(d)));
                j[20+i]=mix(j[22+i],j[18+i],.5f)+bend*sqrtf(max(0.f,sq(.425f*scale)-.25f*dot(d,d)));
            }else j[20+i]=mood==0?V{s*.282f,.221f,.136f}:V{s*.114f,.409f,hip+.007f};
        }
        hands(j,draw);
        if(!draw)return;
        m.part=1;clothes();
        if(seated){
            m.part=9;
            ellipsoid(m,{0,.091f,a.seat+.073f},{.139f*width,.066f,.073f},a.robe*.625f,Garment,16);
            if(mood==0)for(float sign:{-1.f,1.f}){
                V knee={sign*.282f,.221f,.136f};
                m.tube({{sign*.09f,.036f,.144f},knee,{sign*.216f,.297f,.088f},{sign*.09f,.336f,.071f}},
                    .116f,.061f,a.robe*.934f,14,.109f,a.phase,Garment);
            }
        }
        m.part=0;
        m.stick(collar-Z*.067f,neck+Z*.065f,.064f,.057f,a.skin,12,Flesh);
        // Collar bindings follow a bias cut across the chest.
        float drop=seated?.247f:.38f;
        for(int panel:{0,1}){
            int weave=94;
            skin(m,weave,30,Garment,[&](int i,int j){
                float u=float(i)/weave, v=j/30.f,phi=tau*u;
                float s=sinf(phi),c=cosf(phi);
                float yoke=.644f-.158f*s+.16f*sinf(2*phi+a.phase);
                float down=panel?.021f+.077f*v:drop*v*yoke;
                float ridge=panel?.005f*sinf(13*phi+4*v):.009f*sinf(8*phi+v*5)+.004f*sinf(19*phi-2*v);
                float w=panel?.073f+.096f*v:.08f+.158f*smooth(v*1.62f);
                float h=panel?.075f+.073f*v:.079f+.103f*smooth(v*1.64f);
                V d=rotate({s*(w*width+ridge),c*(h*width+ridge),.016f-down},p.twist);
                V col=panel?a.mantle*(.76f+.17f*sinf(7*phi-3*v)):a.mantle*(.83f+.24f*sinf(8*phi+5*v));
                if(j==27||j==29)col=panel?a.band:a.band*.84f;
                return Vertex{collar+d,{},col,0};
            });
        }
        face(neck,extent);
        m.part=7;
        for(int i=0;i<2;i++){
            V foot=p.foot[i];
            V toe=mood==0?unit(V{(i?-.9f:.9f),1.f,0}):Y;
            V crossFoot=cross(toe,Z);
            float widthFoot=.048f*scale;
            skin(m,12,6,Leather,[&](int v,int j){
                float angle=tau*v/12,slab=j/6.f;
                V col=j<2?rgb(0x3b2418):j==3?rgb(0x805534):rgb(0x69412a);
                float flat=1-.24f*slab-.733f*powf(slab,4);
                V pos=foot+toe*(.041f+.127f*scale*cosf(angle)*flat-.025f*slab)
                    +crossFoot*(widthFoot*sinf(angle)*flat)+Z*(slab*(.085f-.021f*cosf(angle)));
                return Vertex{pos,{},col,0};});
            float boot=seated?.174f:max(.13f,clamp(1.33f-a.drop*1.61f,.132f,.27f)*scale)+.052f;
            if(mood!=0)m.stick(foot+Z*.034f,foot+Z*(boot+max(p.foot[0].z,p.foot[1].z)-foot.z),.034f,.036f,a.band,8,Garment);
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
