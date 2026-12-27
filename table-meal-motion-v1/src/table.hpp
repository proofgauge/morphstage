#pragma once
#include "actor.hpp"
enum Item {LoafL,LoafR,Cup,Jug,Towel,Bowl,Plate,Basin,Dish,Olives,Pitcher};
struct Thing{float type;V p,b,u;};
void vessel(Mesh &m,const Thing &o,int mode){
    int k=int(o.type);V b=o.b,u=o.u,center=o.p;
    bool modern=mode==3;
    auto at=[&](float x,float y,float z){return center+x*cross(b,u)+y*b+z*u;};
    auto ring=[&](float r,float z,V col,int n=64,float height=.0018f){
        vector<V> path;
        for(int i=0;i<=n;i++)path.push_back(at(r*cosf(tau*i/n),r*sinf(tau*i/n),z));
        m.tube(path,height,height,col,6,0,0,Trim);
    };
    V chalk=rgb(0xe5d5af),clay=rgb(0xa04c2c),dark=rgb(0x532819),blue=rgb(0x174453);
    auto lathe=[&](vector<pair<float,float>> data,V c,int n=56){
        for(int j=1;j<int(data.size());j++){
            skin(m,n,1,Trim,[&](int i,int row){
                float phi=tau*i/n;
                auto [r,z]=data[j-1+row];
                float pour=(k==Jug||k==Pitcher)?smooth((z-.061f)*29)*powf(sat(-sinf(phi)),24):0;
                V p=at(r*cosf(phi),r*sinf(phi)-.013f*pour,z+.007f*pour);
                V col=c*(.821f+.12f*sin(4*phi)+.05f*noise(i,j));
                if(j>int(data.size()/2))col=col*.78f;
                return Vertex{p,{},col,0};
            });
        }
    };
    if(k==Cup){
        lathe({{0,-.057f},{.03f,-.057f},{.0325f,-.052f},{.033f,-.043f},{.044f,-.031f},{.044f,.041f},{.046f,.052f},{.044f,.057f},{.039f,.057f},{.039f,-.032f},{.022f,-.043f},{0,-.043f}},modern?rgb(0xd1e3d7):clay);
        ring(.044f,.051f,modern?blue:chalk);ring(.044f,.041f,dark);ring(.033f,-.047f,chalk);
        for(int i=0;i<21;i++){
            float phi=tau*i/21;
            m.oval(at(.044f*cosf(phi),.044f*sinf(phi),.033f),u*.0034f,.00111f,modern?blue:chalk,6,4,Trim);
        }
    }else if(k==Pitcher){
        V glaze=rgb(0x9e4830);
        lathe({{0,-.103f},{.043f,-.103f},{.051f,-.1f},{.061f,-.078f},{.058f,-.06f},{.044f,-.035f},{.044f,.04f},{.045f,.071f},{.052f,.091f},{.048f,.097f},{.039f,.097f},{.037f,.038f},{.037f,-.041f},{.052f,-.07f},{.04f,-.09f},{0,-.09f}},glaze);
        for(auto rz:vector<pair<float,float>>{{.059f,-.084f},{.060f,-.075f},{.045f,.054f}})ring(rz.first,rz.second,chalk);
    }else if(k==Jug){
        V glaze=modern?rgb(0x186774):rgb(0xa55439);
        lathe({{0,-.180f},{.068f,-.18f},{.068f,-.17f},{.078f,-.159f},{.092f,-.132f},{.101f,-.106f},{.102f,-.086f},{.096f,-.078f},{.084f,-.061f},{.056f,-.042f},{.044f,-.037f},{.044f,.048f},{.047f,.072f},{.052f,.091f},{.048f,.097f},{.039f,.097f},{.037f,.038f},{.037f,-.041f},{.063f,-.066f},{.091f,-.106f},{.049f,-.16f},{0,-.16f}},glaze);
        for(auto rz:vector<pair<float,float>>{{.101f,-.114f},{.102f,-.096f},{.093f,-.075f},{.045f,.054f}})ring(rz.first,rz.second,chalk);
        for(int j=0;j<33;j++){
            float t=tau*j/33;
            m.oval(at(.102f*cosf(t),.102f*sinf(t),-.105f),u*.0072f,.00241f,chalk,7,5,Trim);
        }
        vector<V> grip;
        for(int i=0;i<=22;i++){
            float t=i/22.f;
            grip.push_back(at(0,.039f+.066f*t+.092f*sinf(t*pi),.074f-.17f*t));
        }
        m.tube(grip,.014f,.013f,glaze,12,0,0,Trim);
    }else if(k==Plate){
        box(m,center+Z*.006f,X*.408f,b*.21f,Z*.012f,rgb(0x99582c),Frame);
        for(int i:{-1,1})box(m,center+b*(i*.099f)+Z*.01f,X*.39f,b*.005f,Z*.0044f,chalk,Trim);
    }else if(k==Dish||k==Bowl||k==Olives||k==Basin){
        float r=k==Basin?.233f:k==Dish?.121f:k==Olives?.15f:.105f;
        float h=k==Basin?.144f:k==Dish?.023f:k==Olives?.069f:.079f;
        lathe({{0,0},{r*.62f,0},{r*.66f,.007f},{r*.853f,h*.312f},{r,h-.007f},{r,h},{r-.008f,h},{r*.761f,h*.442f},{r*.57f,.011f},{0,.011f}},k==Basin?blue:modern?chalk:rgb(0x975638));
        ring(r-.003f,h,modern?blue:chalk);
        ring(r*.67f,.009f,dark);
        if(k==Dish||k==Olives){
            RNG rng{741};
            for(int i=0;i<(k==Olives?88:23);i++){
                V f=rng.disk(r*.725f);
                float z=.028f+(h-.011f)*(1-sq(len(f)/r))*rng(0,1);
                V c=i%4?rgb(0x56663a):rgb(0x36232a);
                if(k==Dish)c=i%3?rgb(0x754334):rgb(0xb56531);
                m.oval(center+f+Z*z,unit(rng.jitter())*.0173f,.0128f,c*rng(.67f,1.18f),9,7,FRUIT);
            }
        }
    }else if(k==Towel){
        V linen=rgb(0xe2d4b3);
        lathe({{0,-.045f},{.042f,-.045f},{.044f,-.034f},{.044f,.035f},{.036f,.042f},{0,.042f}},linen);
        skin(m,28,20,Garment,[&](int i,int j){
            float f=i/28.f,t=j/20.f;
            V p=at(.033f+.074f*t,(f-.5f)*.092f,-.028f-.015f*t+.006f*sinf(f*19+.54f*t));
            return Vertex{p,{},(j==15||j==18?blue:linen),0};
        },false);
        for(int i=0;i<22;i++){
            V p=at(.106f,(i/21.f-.5f)*.092f,-.043f+.006f*sinf(i/21.f*19+.54f));
            m.stick(p,p+X*.017f-Z*.005f,.0013f,.00083f,linen,6,Garment);
        }
    }else{
        // Two complementary crusts. The open face has a single shared seam until separation.
        float s=k==LoafL?-1:1;V toast=rgb(0xbf702e),flour=rgb(0xe4b264);
        auto seam=[](float y,float z){return .0087f*(noise(y*127,z*171)-.5f)+.003f*sinf(132*y+51*z);};
        auto crust=[&](float f,float y,float z){
            float d=sqrtf(max(0.f,1-y*y));
            float x=mix(-s*.068f+seam(y*.044f,z),s*.044f*d,f);
            float grain=smooth(f*3)*(.0018f*noise(f*37,228*z)+.0024f*noise(f*9,103*z)-.0021f);
            float rind=.044f+(1-f)*grain-.0037f*(1-f)*sq(z/.042f);
            return at(x,y*rind,z);
        };
        auto crown=[&](float f,float y){
            float swelling=sqrtf(max(0.f,1-f*f))*(1-y*y);
            float salt=noise(f*21,y*8);
            float cut=expf(-sq((f+.12f*y-.38f)*29))+.84f*expf(-sq((f+.13f*y-.76f)*29));
            return .029f+(.026f-.009f*cut)*swelling+.0038f*salt+.0024f*noise(f*5,y*4);
        };
        for(int side:{-1,1}){
            skin(m,26,24,FRUIT,[&](int i,int j){
                float y=j/12.f-1,f=i/26.f;
                float light=noise(f*21,y*8);
                float z=side<0?-.037f:crown(f,y);
                V c=mix(toast,flour,.26f+.32f*light);
                c=c*(.58f+.261f*light+.139f*noise(f*7,y*4));
                if(abs(f+.12f*y-.38f)<.038f||abs(f+.13f*y-.76f)<.034f)c=mix(c,flour,.86f);
                return Vertex{crust(f,y,z),{},c,0};
            },false);
        }
        skin(m,24,20,FRUIT,[&](int i,int j){
            float y=i/12.f-1,z=mix(-.037f,crown(0,y),j/20.f);
            return Vertex{crust(0,y,z),{},flour*(.884f+.487f*noise(y*19,z*361)),0};
        },false);
        for(int w:{-1,1}){
            skin(m,26,8,FRUIT,[&](int i,int j){
                float f=i/26.f,z=mix(-.037f,crown(f,w),j/8.f);
                return Vertex{crust(f,w,z),{},toast*(.44f+.57f*noise(14*f,108*z)+.13f*noise(5*f,44*z)),0};
            },false);
        }
        skin(m,40,9,FRUIT,[&](int i,int j){
            float y=sinf(pi*(i/40.f-.5f));
            float z=mix(-.037f,crown(1,y),j/9.f);
            return Vertex{crust(1,y,z),{},toast*(.492f+.475f*noise(16*y,121*z)),0};
        },false);
        RNG rng{unsigned(797+k)};
        for(int i=0;i<46;i++){
            float f=rng(.023f,.879f),y=rng(-.83f,.79f);
            V p=crust(f,y,crown(f,y)+.0008f);
            m.oval(p,ray(rng.angle())*.0022f,.00087f,chalk,5,4,FRUIT);
        }
    }
}
void stage(Mesh&m,Cast d,V *poses){
    m.part=501;
    bool city=d.mode==3;
    if(d.mode!=4){
        V wood=rgb(city?0xa0714c:0x804428);
        float w=d.width;
        auto board=[&](float x,float y,float a,float b){
            if(b<.001f)return;
            for(int i=0;i<7;i++){
                plank(m,{x,y+(i-3)*b/7,d.h-.023f},{a,b/7-.0012f,.046f},wood*(.817f+.19f*wave(i*2.44f)));
            }
            for(int i:{-1,1})for(int j:{-1,1}){
                V p={x+(a*.5f-.134f)*i,y+(b*.5f-.122f)*j,0};
                m.stick(p,p+Z*(d.h-.042f),.044f,.058f,wood*.63f,city?6:10,Frame);
            }
        };
        board(0,-.742f,2*w,.904f);
        for(int i=0;i<2;i++){
            float size=d.end[i]-1.194f;
            board((w-.42f)*(i*2-1),-1.194f-size*.5f,.84f,size);
        }
        if(!city){
            V runner=rgb(d.mode==2?0x945036:0xc89b69);
            plank(m,{0,-.875f,d.h+.0004f},{w*2,.386f,.00074f},runner,Garment);
            for(float y:{-.719f,-.732f,-1.013f,-1.029f})
                plank(m,{0,y,d.h+.0009f},{w*2,.006f,.00064f},rgb(0x76402a),Trim);
        }
    }
    for(int i=0;i<d.count;i++){
        int s=m.v.size();
        if(d.mode==0||d.mode==1||(d.mode==4&&i==0)){
            V rug=rgb(i%2?0x783527:0x8c5436);
            float size=d.mode==0?1.81f:.874f;
            plank(m,{0,size/2-.421f,0},{.807f,size,.004f},rug,Garment);
            for(int side:{-1,1})for(float x:{.337f,.348f,.378f}){
                plank(m,{x*side,size/2-.421f,.002f},{.006f,size,.002f},rgb(0xcaa476),Garment);
            }
            if(d.mode==0)ellipsoid(m,{.295f,-.102f,.015f},{.115f,.113f,.013f},rgb(0xd8b588),Garment,24);
        }else {chair(m,d.seat,float(i)*2.316f);place(m,s,{},pi);}
        place(m,s,{poses[i].x,poses[i].y,0},-poses[i].z);
    }
    m.part=502;
    RNG r{78325};
    for(int j=0;j<15;j++)for(int i=-9;i<=9;i++){
        V col=city?rgb(0xb6aa92):rgb(0xa48d70);
        plank(m,{i*.726f+.363f*(j%2),2.05f,.128f+j*.26f},{.722f,.257f,.256f},col*r(.856f,1.13f),StoneTile);
    }
    for(int i=-6;i<=6;i+=2){
        float x=i*.889f+.218f;
        V o={x,1.811f,0};
        V col=rgb(city?0x5b4434:0xc1aa8a);
        if(city)plank(m,o+Z*1.726f,{.099f,.119f,3.452f},col,Frame);
        else{
            m.stick(o,o+Z*2.74f,.119f,.089f,col,18,StoneTile);
            for(int u=0;u<3;u++)plank(m,o+Z*(.041f+.082f*u),{.336f-.038f*u,.336f-.038f*u,.082f},col,StoneTile);
        }
        V center=o+V{.823f,-.096f,1.45f};
        plank(m,center,{.873f,.033f,1.55f},rgb(i%4?0x684337:0x30505b),Garment);
        for(int j=0;j<24;j++){
            V rod=center+X*((j-11.5f)*.036f);
            m.stick(rod-Z*.774f,rod+Z*.774f,.024f,.019f,rgb(i%4?0x7e5041:0x385766)*r(.76f,1.12f),8,Garment);
        }
        for(float y:{-.74f,-.712f,.64f})plank(m,center-Y*.025f+Z*y,{.886f,.015f,.014f},rgb(0xb78743),Trim);
    }
}
