#pragma once
#include "geo.hpp"
struct Look {
    float x,y,angle,height,bulk,age,female,hair,beard,variation;
    V skin,hairColor,whiskers,robe,mantle,band;
    float width,bridge,chin,gap,line,seed,role,delay,span,phase,seat,pace,clothWidth,drop,sleeve,belt,outer,hue;
};
struct Pose{float travel,yaw,tilt,bow,side,breath,hand,speak,blink,gaze;V foot[2];float arm,sway,lip,engaged;};
static_assert(sizeof(Look)==46*sizeof(float)&&sizeof(Pose)==20*sizeof(float));
struct Actor{
    Look a;Pose p;float *fold;
    int mood,detail;
    bool seated,walk;
    float scale,width,shoulder,hip;
    V collar;
    Mesh &m;
    Actor(Look a,Pose p,float *table,int mood,int detail,Mesh &m):
        a(a),p(p),fold(table),mood(mood),detail(detail),seated(mood==0),walk(mood==2),m(m){
        scale=a.height/1.72f;width=clamp(a.bulk*.88f+.12f*scale,.824f,1.127f);
        hip=seated?a.seat+.107f*scale:.533f*a.height-.027f*sq(p.sway);
        shoulder=hip+(seated?.504f:.512f)*scale+p.breath;
        float lean=seated?.079f+.175f*p.bow+.049f*sinf(a.phase*3.1f):(a.role==5?.116f:a.role==8?.105f:.012f)+.08f*p.bow;
        collar={p.side+.042f*p.sway,lean,shoulder+.028f};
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
        bool veil=!baby&&!seated&&a.female&&int(a.variation)%3!=1;
        float sideburn=a.line*.001f;
        float jaw=.077f*a.chin;
        float breadth=.080f*a.width;
        int n=resolution(38,22,10),h=resolution(23,14,7);
        auto surface=[&](float phi,float t){
            float x=sinf(phi),y=cosf(phi),s=t*2-1;
            float k=powf(max(.0001f,1-s*s),.413f);
            float lower=smooth((.46f-t)*3.42f);
            float wide=mix(breadth,jaw*.85f,lower)*k;
            float cheek=expf(-sq((t-.416f)*11))*expf(-sq((abs(x)-.574f)*4.3f));
            float lid=expf(-sq((t-.524f)*17))*expf(-sq((abs(x)-.389f)*7));
            float brow=expf(-sq((t-.602f)*18))*expf(-sq((abs(x)-.452f)*4.4f));
            float chin=expf(-sq((t-.141f)*8))*expf(-sq(x*1.87f));
            float top=.546f+sideburn*4.49f-.38f*(1-y)+.018f*cosf(5*phi+a.phase);
            if(hair==2||hair==5)top+=.123f;
            if(hair==3||hair==5||hair==2)top+=.72f*smooth((t-.611f)*4.3f);
            if(hair==3)top+=.127f;
            if(veil)top=.693f-.49f*(1-y);
            float mop=smooth((t-top)*34);
            float lengths=hair==7?.089f:hair==1?.037f:.018f;
            float locks=.006f*cosf(19*phi+3*t)+.003f*sinf(37*phi-7*t);
            float coat=mop*((veil?.021f:hair==0||hair==4?.015f:.008f)+locks);
            float mask=smooth((.23f+.204f*powf(abs(x),2.f)-t)*31)*smooth((y-.08f)*6);
            if(!beard)mask=0;
            float under=mask*beard*(.68f+.28f*cosf(phi)+.07f*sinf(phi*21));
            float z=.228f*t-.007f+mop*.007f-under*lower;
            z-=mop*(veil?.118f:lengths)*smooth((.21f-y)*3.4f)*smooth((.52f-t)*3);
            V col=mix(skinColor,a.whiskers,mask);
            col=mix(col,veil?a.mantle:a.hairColor,mop);
            col=col*(.87f-.32f*lid+.112f*cheek+.081f*brow+.21f*t+(.105f*mop+.093f*mask)*cosf(phi*27+3*t));
            float skull=mix(.104f,.09f,lower);
            float depth=(skull*k+.009f*cheek-.009f*lid+.005f*brow+.024f*chin)*y-.012f+.009f*lower;
            return Vertex{local(x*(wide+coat+under*.205f),depth+y*(coat+under*.363f),z),{},col,0};
        };
        skin(m,n,h,Flesh,[&](int i,int j){return surface(tau*i/n,float(j)/h);});
        if(detail==0)return;
        for(int side:{-1,1}){
            V ear=local(side*breadth,-.013f,.094f);
            m.oval(ear,unit(local(0,0,1)-root)*(.031f*extent),.0141f*extent,skinColor*.81f,8,5,Flesh);
            float cx=side*.0312f*a.gap;
            V left=local(cx-.0145f,.086f,.109f),right=local(cx+.0145f,.086f,.109f);
            m.stick(left,right,.004f*extent,.0037f*extent,rgb(0x41271c),6,Flesh);
            if(detail==2){
                V o=local(cx,.0894f,.110f);
                m.oval(o,(right-left)*.401f,extent*.0038f*(1-p.blink),rgb(0xbb9d7d),7,4,Gaze);
                m.oval(local(cx+.014f*p.gaze,.0925f,.110f),unit(local(0,0,1)-root)*(extent*.0043f*(1.01f-p.blink)),extent*(.0043f-.0037f*p.blink),rgb(0x2c1a13),6,4,Gaze);
            }
            m.tube({local(cx-.017f*side,.092f,.121f),local(cx,.092f,.126f+.003f*a.hue),local(cx+.018f*side,.079f,.121f)},.0049f*extent,.002f*extent,a.hairColor*.68f,6,0,0,Hair);
        }
        m.tube({local(0,.079f,.132f),local(0,.106f,.084f),local(0,.093f,.076f)},
            .008f*extent,.013f*extent,skinColor,9,0,0,Flesh);
        m.oval(local(0,.108f,.082f),unit(local(1,0,0)-root)*(.014f*extent),
            .009f*a.bridge*extent,skinColor,8,4,Flesh);
        m.oval(local(0,.094f+.11f*beard,.054f),unit(local(1,0,0)-root)*(.021f*extent),
            (.0037f+.004f*p.lip)*extent,rgb(0x652f22),9,4,Flesh);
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
            for(int j=0;j<28;j++){
                float phi=golden*j,u=.72f+.232f*wave(1.37f*j);
                V start=surface(phi,u).p;
                m.oval(start,Z*.011f*extent,.010f*extent,a.hairColor*(.64f+.24f*wave(phi)),6,4,Hair);
            }
        }
    }
    void clothes(){
        int n=resolution(64,32,12),ny=seated?resolution(40,20,20):resolution(32,20,10);
        int variant=int(a.variation);
        bool shawl=!seated&&(a.outer||variant%3!=1);
        float H=scale;
        float bottom=seated?.126f:max(.13f,clamp(1.33f-a.drop*1.61f,.132f,.27f)*H);
        float size=clamp(a.clothWidth,.82f,1.08f);
        skin(m,n,ny,Garment,[&](int i,int j){
            float u=float(i)/n,v=float(j)/ny,phi=tau*u,s=sinf(phi),c=cosf(phi);
            float F=fold[int(v*16+.5f)*64+int(u*64+.5f)%64];
            float lower=smooth((.55f-v)*2.91f);
            float swing=p.arm*(1-v)*.32f;
            float torsion=.323f*p.yaw+.171f*p.sway;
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
                base={collar.x*trunk,y,zz};
            }else{
                float z=mix(bottom,collar.z,v);
                float k=smooth((v-.432f)*10);
                float shoulderBand=smooth((v-.668f)*4.92f);
                float width0=.239f*size+.016f*sinf(a.phase+2*v);
                w=mix(width0,.161f,k)*width+.069f*shoulderBand*width;
                w=min(w,(.177f+.051f*(1-smooth((v-.09f)*4.9f))+.075f*smooth((v-.58f)*6.5f))*width);
                float lift=walk?max(p.foot[0].z,p.foot[1].z):0;
                float swingSide=mix(p.foot[0].y,p.foot[1].y,smooth(.5f+s*1.71f));
                w=max(w,.238f*(1-smooth((v-.129f)*4.93f)));
                d=(.167f-.038f*k+.024f*shoulderBand)*width+.095f*lower;
                base={collar.x*k+.021f*p.sway*(1-k),collar.y*k+lower*swingSide*.81f,z+lower*lift};
            }
            float edge=smooth((v-.864f)/.136f);
            w=mix(w,.076f*width,edge);d=mix(d,.067f,edge);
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
            if((seated||shawl)&&v>=cap)color=a.mantle;
            if(!seated){
                float belt=clamp(.37f*a.belt,.016f,.045f);
                if(abs(v-.551f)<belt)color=a.band;
                if(shawl&&abs(v-cap)<.04f)color=mix(a.band,a.mantle,.28f);
                if(shawl&&abs(s-.28f)<.232f&&v>.38f)color=a.mantle;
            }
            if(j==0||(j==1&&variant%3==1))color=mix(color,a.band,.63f);
            float hemLight=.67f+.31f*v+.054f*sinf(phi*21+a.seed)+.13f*cosf(12*phi+v*3)+2*F;
            if(seated){
                float edgeDist=abs(s+.071f*c);
                if(v>=cap)color=a.mantle;
                if(v>.54f && edgeDist<.278f) color=a.robe;
                if(abs(v-.598f)<.021f)color=color*.73f;
            }
            return Vertex{pt,{},color*hemLight,0,u,v};
        });
    }
    void hands(){
        float s=scale;
        bool talk=a.role==7||a.role==4;
        V color=seated||a.outer||int(a.variation)%3!=1?a.mantle:a.robe;
        V center={.0f,.394f,hip+.185f};
        for(float side:{-1.f,1.f}){
            float twist=.28f*p.yaw+.14f*p.sway;
            V base=collar+rotate({side*.163f*width,-.008f,-.127f*s},twist);
            float asym=sinf(a.phase*2.7f+2.13f*side);
            float gest=sq(wave(4.27f*a.seed+side))*(.81f+.19f*p.hand);
            V elbow,wrist;
            if(seated){
                elbow={p.side*.58f+side*(.239f*width+.016f*asym),.201f+.039f*asym,hip+.202f*s+.022f*asym};
                wrist={side*(.124f+.033f*asym),.379f+.041f*asym,a.seat+.199f+.035f*gest};
                if(int(a.variation)%3==1){
                    wrist.x*=.77f;
                    wrist.y+=.045f*side;
                    wrist.z+=.019f*(1+side);
                }
                if(gest>.51f&&side>0&&a.role!=4&&a.role!=2){
                    float h=smooth((gest-.51f)*2.05f);
                    wrist+=V{-.061f,.037f,.175f}*h;
                }
                if(int(a.variation)==5&&a.role!=4&&a.role!=2&&side<0){
                    elbow.y+=.034f;
                    wrist=V{-.121f,.343f,hip+.313f+.041f*p.hand};
                }
                if(a.role==2)wrist=center+V{.132f*side,0,.003f};
                if(a.role==4&&side<0){
                    elbow=mix(elbow,base+V{side*.113f,.202f,-.061f},p.hand);
                    wrist=mix(wrist,base+V{-.096f,.288f,.277f},p.hand);
                }
            }else{
                elbow=base+V{side*(.087f+.012f*asym),.043f+.068f*asym+side*p.arm*.238f,-.251f*s};
                wrist=elbow+V{side*.02f,.054f+side*p.arm*.284f,-.238f*s+.163f*sq(p.arm)};
                if(!walk){
                    float up=smooth((gest-.16f)*1.42f);
                    wrist=mix(wrist,V{side*(.116f+.02f*asym),max(.353f,collar.y+.305f),hip+.162f+.078f*asym},up);
                    elbow.y+=up*.208f;
                    wrist.y+=.129f*4*up*(1-up);
                }
                if(a.role==8&&side>0){wrist={.292f,.248f,hip+.023f};elbow.y=.117f;}
                if(talk&&side>0){
                    wrist+=V{-.034f,.158f,.26f}*p.hand;
                    elbow+=V{0,.071f,.078f}*p.hand;
                }
                if(a.role==6){
                    elbow={side*.281f,.261f,hip+(side<0?.131f:.018f)+p.breath};
                    wrist=side<0?V{-.133f,.457f,hip+.137f+p.breath}:V{.094f,.349f,hip-.131f+p.breath};
                }
            }
            if(!seated&&a.role!=6&&a.role!=8){
                // Keep a lateral corridor open for the backswing.
                float reach=smooth((.297f-wrist.y)*7.1f);
                float extent=.237f*width+.046f+.019f*cosf(a.phase);
                wrist.x=mix(wrist.x,side*max(extent,wrist.x*side),reach);
                elbow.x=mix(elbow.x,side*max(.218f*width+.041f,elbow.x*side),reach);
            }
            if(!seated&&a.role!=6&&a.role!=8&&!walk){
                // During a gesture keep the forearm extended, with room for a sleeve.
                float d=len(wrist-elbow);
                if(d<.189f)wrist.y+=.64f*(.189f-d);
            }
            V end=wrist+unit(wrist-elbow)*.059f;
            if(a.role==6)end=wrist+(side<0?V{.056f,.006f,.009f}:V{-.053f,-.011f,.009f});
            if(seated&&(a.role!=4||side>0))
                end=wrist+unit(V{-(.42f+.21f*asym)*side,.575f+.31f*asym,-.087f-.044f*asym})*.059f;
            if(seated&&int(a.variation)==5&&a.role!=4&&a.role!=2&&side<0)
                end=wrist+V{.039f,-.006f,.058f};
            if(a.role==4&&side<0)end+=Z*.029f*p.hand;
            V cuff=mix(elbow,wrist,seated?.76f:.43f+.129f*a.sleeve);
            int n=resolution(13,9,5);
            m.part=5;
            m.tube({mix(collar,base,.534f)-Z*.038f,base,mix(base,elbow,.55f)+X*(side*.009f),
                    mix(base,elbow,.88f),elbow,mix(elbow,cuff,.46f),cuff},
                .079f*width,.049f*width,color*.91f,n,.116f,a.phase,Garment,.32f);
            m.part=side<0?2:3;
            m.tube({mix(elbow,cuff,.86f),cuff},.052f*width,.051f*width,a.band,n,.01f,a.phase,Trim);
            m.stick(cuff,wrist,.044f,.028f,a.skin,n,Flesh);
            m.oval(mix(wrist,end,.54f),(end-wrist)*.712f,.032f*s,a.skin,8,5,Flesh);
            if(detail){
                V vector=unit(end-wrist);
                V right=unit(cross(vector,(a.role==6||(seated&&(a.role!=4||side>0)))?Z:X));
                V top=cross(vector,right);
                for(int j=0;j<4;j++){
                    V knuckle=end+right*((j-1.46f)*.0132f);
                    float length=.05f-.005f*abs(j-1.2f);
                    V tangent=vector;
                    if(a.role==4&&side<0)tangent=unit(vector+right*((j-1.5f)*.21f*p.hand));
                    m.tube({knuckle,knuckle+tangent*.024f,knuckle+tangent*length+top*(.011f*side)},
                            .008f,.0064f,a.skin,5,0,0,Flesh);
                }
                m.oval(wrist+vector*.039f+right*(.028f*side),vector*.031f,.012f,a.skin,6,4,Flesh);
            }
        }
        m.part=4;
        if(a.role==2){
            for(int j:{-1,1}){
                V side={float(j),0,.158f};
                V across={0,.165f,-.083f};
                V up={0,.46f,.89f};
                V mid=center+side*.067f;
                box(m,mid,side*.134f,across,up*.022f,rgb(0x62331e),Leather);
                box(m,mid+up*.016f,side*.124f,across*.957f,up*.014f,rgb(0xedd8a6),Page);
                for(int k=-3;k<4;k++)box(m,mid+up*.024f+across*(k*.087f),side*.082f,across*.016f,up*.001f,rgb(0x604c38),Page);
            }
        }
        if(a.role==8){
            V b={.297f,.329f,.016f},t={.292f,.240f,hip+.11f};
            m.tube({b,mix(b,t,.57f)+X*.013f,t,t+V{-.016f,.039f,.014f}},.016f,.02f,rgb(0x583923),9,.089f,a.seed,Frame);
        }
    }
    void make(){
        if(a.role==10){
            m.part=8;
            V head={-.097f,.313f,1.286f+p.breath};
            m.oval(head-V{-.079f,.005f,.182f},V{-.111f,0,.184f},.086f,a.robe,15,12,Garment);
            m.tube({head+V{.064f,.039f,-.098f},head+V{.104f,.087f,-.125f},head+V{.132f,.064f,-.062f}},.032f,.022f,a.skin,7,0,0,Flesh);
            face(head,.729f,true);
            return;
        }
        m.part=1;clothes();m.part=0;
        V neck=collar+V{0,.025f,.047f};
        m.stick(collar-Z*.067f,neck+Z*.065f,.071f,.06f,a.skin,12,Flesh);
        face(neck,scale*.62f+.38f);
        hands();m.part=7;
        for(int i=0;i<2;i++){
            V foot=p.foot[i];
            m.oval(foot+V{0,.047f,.046f},Y*(.139f*scale),.046f,rgb(0x392619),12,6,Leather);
            float boot=seated?.18f:max(.13f,clamp(1.33f-a.drop*1.61f,.132f,.27f)*scale)+.052f;
            m.stick(foot+Z*.034f,foot+Z*(boot+max(p.foot[0].z,p.foot[1].z)-foot.z),.034f,.036f,a.band,8,Garment);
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
