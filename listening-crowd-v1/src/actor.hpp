#pragma once
#include "geo.hpp"
struct Look {
    float x,y,angle,height,bulk,age,female,hair,beard,variation;
    V skin,hairColor,whiskers,robe,mantle,band;
    float width,bridge,chin,gap,line,seed,role,delay,span,phase,seat,pace,clothWidth,drop,sleeve,belt,outer,hue;
};
struct Pose{float travel,yaw,tilt,bow,side,breath,hand,speak,blink,gaze;V foot[2];float arm,sway,lip,engaged,lean,rock,twist,anger,surprise,rub,look,leave;};
static_assert(sizeof(Look)==46*sizeof(float)&&sizeof(Pose)==28*sizeof(float));
struct Actor{
    Look a;Pose p;float *fold;
    int mood,detail;
    bool seated,walk;
    float scale,width,shoulder,hip;
    V collar,neck;float extent;
    Mesh &m;
    Actor(Look a,Pose p,float *table,int mood,int detail,Mesh &m):
        a(a),p(p),fold(table),mood(mood),detail(detail),seated(mood==0||mood==2||mood==3),walk(a.role==9),m(m){
        scale=a.height/1.72f;width=clamp(a.bulk*.88f+.12f*scale,.824f,1.127f);
        hip=seated?a.seat+.107f*scale:.533f*a.height-.027f*sq(p.sway);
        shoulder=hip+(seated?.504f:.512f)*scale+p.breath;
        float lean=(seated?.065f:(a.role==5?.092f:.021f))+.072f*p.bow+p.lean;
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
        int n=resolution(36,24,18),h=resolution(24,16,12);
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
            m.tube({local(cx-.017f*side,.092f,.121f-.008f*p.anger),local(cx,.092f,.126f+.003f*a.hue+.008f*p.surprise),local(cx+.018f*side,.079f,.121f)},.0049f*extent,.002f*extent,a.hairColor*.68f,6,0,0,Hair);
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
        int n=resolution(52,32,20),ny=seated?resolution(40,20,20):resolution(32,20,14);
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
            float edge=smooth((v-.819f)/.181f);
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
                if(v>.54f && edgeDist<.231f) color=mix(a.robe,a.mantle,.332f);
                if(abs(v-.598f)<.021f)color=color*.73f;
            }
            return Vertex{pt,{},color*hemLight,0,u,v};
        });
    }
    V headAt(float x,float y,float z)const{
        float tilt=p.tilt,turn=a.hue+p.yaw,bow=p.bow;
        float u=cosf(tilt)*x+sinf(tilt)*z,v=-sinf(tilt)*x+cosf(tilt)*z;
        return neck+rotate({u,y*cosf(bow)+v*sinf(bow),-y*sinf(bow)+v*cosf(bow)},turn)*extent;
    }
    V cradle() const {
        return V{-.104f+p.rock*.063f+.61f*collar.x, .357f+collar.y*.61f,
            hip+.312f+p.breath+.048f*p.rock};
    }
    void hands(V *j,bool draw){
        float s=scale;
        V color=seated||a.outer||int(a.variation)%3!=1?a.mantle:a.robe;
        for(int i=0;i<2;i++){
            float side=i?1:-1;
            V shoulder=collar+rotate({side*.175f*width,-.022f,-.098f*s},p.twist);
            float asym=sinf(a.phase*2.7f+2.13f*side);
            V elbow,wrist;
            if(seated){
                elbow={p.side*.61f+side*(.249f*width+.018f*asym),.164f+.033f*asym+.59f*p.lean,hip+.196f*s+.021f*asym};
                wrist={side*(.133f+.027f*asym),.356f+.029f*asym,a.seat+.222f+.032f*asym};
                if(mood==0){wrist.x*=1.301f;wrist.y-=.107f;wrist.z+=.054f;}
                wrist.z+=.027f*p.sway+.027f*p.lean;
            }else{
                elbow=shoulder+V{side*.083f,.093f+.041f*asym+side*p.arm*.215f,-.256f*s};
                wrist=elbow+V{side*.034f,.066f+.027f*p.sway+side*p.arm*.246f,-.237f*s+.131f*sq(p.arm)};
                if((int(a.variation)%3==0||a.role==2||a.role==3||a.role==4)&&!walk){
                    elbow.y+=.142f;
                    wrist={side*.132f+collar.x*.44f,.318f+collar.y*.75f,hip+.179f+.044f*asym+p.breath};
                }
            }
            float up=clamp((side<0?.712f:.391f)*p.hand*(1+.221f*asym)+.092f*p.leave,0.f,1.f);
            V target=collar+V{side*(.196f+.064f*p.anger),.324f,.083f+.062f*asym};
            elbow+=V{.026f*side,.084f,.128f}*up;
            wrist=mix(wrist,target,up)+Y*(.089f*4*up*(1-up));
            V palmDir=unit(V{-.214f*side,.58f+up*.52f,-.83f+up*1.53f});
            if(!walk&&wrist.y>.172f)palmDir=unit(mix(palmDir,V{-.611f*side,.69f,.341f+up*.55f},smooth((wrist.y-.172f)*6.83f)));
            if(seated)palmDir=unit(mix(V{-.4f*side,.91f,-.079f},V{-.07f*side,.53f,.881f},up));
            float whisper=(a.role==3||a.role==4)&&side<0?p.speak:0;
            float faceTouch=side>0?p.rub:whisper;
            V eye=headAt(side*.0312f*a.gap,.096f,.11f);
            V atMouth=headAt(-.046f,.139f,.043f);
            V goal=(side>0?eye+V{.007f*sinf(p.rub*6),.028f,.004f*p.sway+.007f*sinf(119*p.breath)}:atMouth);
            V axis=unit(V{side*-.17f,-.184f,1.f});
            wrist=mix(wrist,goal-axis*(side>0?.089f:.055f),faceTouch)
                    +Y*(.049f*4*faceTouch*(1-faceTouch));
            elbow=mix(elbow,collar+V{side*.207f,.233f,-.136f},faceTouch);
            palmDir=unit(mix(palmDir,axis,faceTouch)+Y*(.21f*4*faceTouch*(1-faceTouch)));
            if(a.role==6){
                V head=cradle();
                elbow=head+V{side*.26f+.116f,-.15f,side<0?-.088f:-.299f};
                wrist=head+(side<0?V{-.077f,.045f,-.121f}:V{.143f,.022f,-.301f});
                palmDir=unit(V{-side*.938f,.321f,.073f});
            }
            // Blend the bend with a stable pole before fixing the elbow.
            V span=wrist-shoulder;
            float length=len(span),upper=.301f*s,lower=.264f*s;
            V d=unit(span);
            V pole=unit(V{side*.701f,-.457f,-1.f});
            V e=unit(pole-d*dot(pole,d));
            float axial=.5f*(length+(upper*upper-lower*lower)/max(length,.129f));
            float b=upper*upper-axial*axial;float radius=sqrtf(.0025f+.5f*(b+sqrtf(sq(b)+.000214f)));
            V joint=shoulder+d*axial+e*radius;
            elbow=mix(elbow,joint,a.role==6?.23f:.377f);
            V end=wrist+palmDir*.067f;
            j[6+i]=shoulder;j[8+i]=elbow;j[10+i]=wrist;j[12+i]=end;
            if(!draw)continue;
            V cuff=mix(elbow,wrist,.657f+.197f*a.sleeve);
            int n=resolution(13,8,6);
            m.part=5;
            m.oval(shoulder-Z*.026f,Z*.097f,.078f*width,color,10,6,Garment);
            m.tube({mix(collar,shoulder,.49f)-Z*.033f,shoulder,mix(shoulder,elbow,.61f)+X*(side*.01f),
                    elbow,mix(elbow,cuff,.414f),cuff},
                .078f*width,.049f*width,color*.926f,n,.119f,a.phase,Garment,.32f);
            m.part=side<0?2:3;
            m.stick(mix(elbow,cuff,.88f),cuff,.052f*width,.051f*width,a.band,n,Trim);
            m.stick(cuff,wrist,.044f,.028f,a.skin,n,Flesh);
            m.oval(mix(wrist,end,.54f),(end-wrist)*.741f,.031f*s,a.skin,8,5,Flesh);
            V right=unit(cross(palmDir,X)),top=cross(palmDir,right);
            if(detail==2){
                for(int b=0;b<4;b++){
                    V joint=end+right*((b-1.46f)*.0132f);
                    float length=.05f-.005f*abs(b-1.2f);
                    V tangent=unit(palmDir+right*((b-1.5f)*.105f*p.hand));
                    m.tube({joint,joint+tangent*.024f,joint+tangent*length+top*(.011f*side)},
                            .008f,.0064f,a.skin,5,0,0,Flesh);
                }
                m.oval(wrist+palmDir*.043f+right*(.028f*side),palmDir*.031f,.011f,a.skin,6,4,Flesh);
            }else m.stick(end,end+palmDir*.042f,.025f,.018f,a.skin,6,Flesh);
        }
    }
    void make(V* j,bool draw=true,const Mesh *cached=nullptr){
        if(a.role==10){
            V head=cradle();
            for(int i=0;i<18;i++)j[i]=head;
            j[0]=head+V{.112f,0,-.235f};j[1]=head-Z*.069f;
            auto child=[&](float x,float y,float z){
                float u=cosf(-.1f)*x+sinf(-.1f)*z,v=-sinf(-.1f)*x+cosf(-.1f)*z;
                return head+rotate({u,y*cosf(.02f)+v*sinf(.02f),-y*sinf(.02f)+v*cosf(.02f)},-.4f+p.yaw*.4f)*.693f;
            };
            j[2]=child(0,.067f,.002f);j[3]=child(0,.114f,.085f);
            j[4]=child(-.0312f*a.gap,.096f,.109f);j[5]=child(.0312f*a.gap,.096f,.109f);
            j[17]=child(0,0,.228f);
            j[7]=head+V{.074f,.069f,-.077f};
            j[9]=head+V{.122f,.087f,-.111f};
            j[11]=head+V{.118f,.094f,-.031f};
            if(!draw)return;
            m.part=8;
            m.oval(head+V{.093f,0,-.162f},V{.115f,.01f,-.185f},.105f,rgb(0xe2d9be),16,11,Garment);
            m.tube({head+V{.074f,.069f,-.077f},head+V{.122f,.087f,-.111f},head+V{.118f,.094f,-.031f}},.032f,.022f,a.skin,7,0,0,Flesh);
            m.part=0;face(head,.693f,true);
            return;
        }
        j[0]={seated?0.f:.033f*p.sway,0,hip};j[1]=collar;
        j[2]=headAt(0,.067f,.002f);j[3]=headAt(0,.114f,.085f);
        j[4]=headAt(-.0312f*a.gap,.096f,.109f);j[5]=headAt(.0312f*a.gap,.096f,.109f);
        j[14]=p.foot[0];j[15]=p.foot[1];j[16]={0,0,a.seat};j[17]=headAt(0,0,.228f);
        hands(j,draw);
        if(!draw)return;
        m.part=1;clothes();
        if(seated){
            m.part=9;
            ellipsoid(m,{0,.019f,a.seat+.081f},{.173f*width,.139f,.081f},a.robe*.625f,Garment,16);
            if(mood==0)for(float sign:{-1.f,1.f}){
                V knee={sign*.282f,.221f,.136f};
                m.tube({{sign*.09f,.036f,.144f},knee,{sign*.216f,.297f,.088f},{-sign*.105f,.373f,.079f}},
                    .116f,.061f,a.robe*.934f,14,.109f,a.phase,Garment);
            }
        }
        m.part=0;
        m.stick(collar-Z*.067f,neck+Z*.065f,.064f,.057f,a.skin,12,Flesh);
        if(a.outer||a.female||int(a.variation)%3==0){
            int strap=resolution(38,26,18);
            int slip=int(a.variation)%2==0?-1:1;
            skin(m,strap,8,Garment,[&](int i,int j){
                float u=float(i)/strap, q=j/8.f,ang=tau*u,c=cosf(ang),b=sinf(ang);
                float fold=.012f*sinf(ang*6+1.68f*q+a.seed);
                float drape=(.29f+.074f*sinf(ang*3+a.seed)-.097f*b*slip)*sq(q);
                float span=.074f+.175f*sinf(1.61f*q)+fold;
                V delta=rotate({b*span,c*(.074f+.128f*sinf(1.56f*q)+fold),
                                .023f-.107f*q-drape},p.twist);
                delta.x-=q*collar.x*.34f;
                V shade=j==7?a.band:a.mantle*(.941f+.132f*cosf(7*ang-.93f*q));
                return Vertex{collar+delta,{},shade,0};
            });
        }
        if(cached){
            auto dir=[&](V q){
                float u=cosf(p.tilt)*q.x+sinf(p.tilt)*q.z,v=-sinf(p.tilt)*q.x+cosf(p.tilt)*q.z;
                return rotate({u,q.y*cosf(p.bow)+v*sinf(p.bow),-q.y*sinf(p.bow)+v*cosf(p.bow)},p.yaw+a.hue);
            };
            int k=m.v.size();
            for(auto v:cached->v){v.p=neck+dir(v.p);v.n=dir(v.n);m.v.push_back(v);}
            for(auto f:cached->f)m.tri(k+f.a,k+f.b,k+f.c,f.mat);
        }else face(neck,extent);
        m.part=7;
        for(int i=0;i<2;i++){
            V foot=p.foot[i];
            V toe=mood==0?unit(V{(i?.77f:-.77f),1.f,0}):Y;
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
