// Included inside Actor. Angles are in degrees. +Y is the front of the chest.
void hands(V *j,bool draw){
    for(int i=0;i<2;i++){
        float s=i?1.f:-1.f;
        float *a0=p.armset[i];
        auto angle=[&](int k){return a0[k]*(pi/180.f);};
        float ab=angle(1),bend=angle(0),up=angle(2),turn=p.twist+s*angle(3),roll=angle(4),wf=angle(7);
        V shoulder=collar+rotate({s*.171f*width,-.006f,-.092f*scale},p.twist);
        V arm=rotate({s*sinf(ab),sinf(bend)*cosf(ab),-cosf(bend)*cosf(ab)},p.twist);
        V fore=forward(turn)*cosf(up)+Z*sinf(up);
        V across=rotate(X,turn),inward=unit(cross(across,fore));
        V normal=inward*cosf(roll)-across*(s*sinf(roll));
        V lateral=across*cosf(roll)+inward*(s*sinf(roll));
        V longAxis=fore*cosf(wf)+normal*sinf(wf);
        V palm=normal*cosf(wf)-fore*sinf(wf);
        V elbow=shoulder+arm*(.303f*scale),wrist=elbow+fore*(.263f*scale);
        V hand=wrist+longAxis*(.088f*extent);
        j[6+i]=shoulder;j[8+i]=elbow;j[10+i]=wrist;j[12+i]=hand;
        j[66+i]=hand+palm*.045f;j[64+i]=hand;
        if(draw){
            m.part=2+i;
            V cloth=seated||a.outer||int(a.variation)%3!=1?a.mantle:a.robe;
            V along=unit(cross(arm,rotate(X,p.twist))),axis=cross(along,arm);
            skin(m,40,18,Garment,[&](int k,int v){
                float t=v/18.f,phi=k*tau/40;
                V u=along*cosf(phi)+axis*sinf(phi);
                float w=.073f-.012f*t+.013f*sq(t)+.006f*sinf(9*phi+.8f*t)+.004f*sinf(3*phi+4*t+a.seed);
                V offset=u*w*width-Z*(.024f*sq(t));
                V c=((v==16||v==14)?a.band:cloth)*(.835f+.078f*sinf(7*phi-3*t)+.065f*cosf(13*phi+6*t));
                return Vertex{mix(shoulder,elbow,.92f*t)+offset-arm*.007f,{},c,0};
            });
            m.oval(shoulder-arm*.016f,arm*.08f,.075f*width,cloth,23,15,Garment);
            m.oval(elbow-arm*.018f,arm*.079f,.052f*width,a.skin*.762f,18,12,Flesh);
            m.tube({elbow,elbow+fore*.058f,mix(elbow,wrist,.62f),wrist},.047f*width,.023f*extent,a.skin,22,0,0,Flesh,0,1.21f);
            m.oval(wrist,fore*.038f,.0235f*extent,a.skin,16,10,Flesh);
            skin(m,22,12,Flesh,[&](int k,int v){
                float phi=k*tau/22,t=v/12.f;
                float w=.024f+.016f*smooth(t*2.4f)-.004f*smooth((t-.83f)*6);
                float d=.019f+.004f*sinf(t*pi)-.006f*t;
                V end=hand+longAxis*.014f;
                return Vertex{mix(wrist,end,t)+(lateral*(cosf(phi)*w)+palm*(sinf(phi)*d))*extent,{},a.skin*(.921f-.073f*cosf(phi*5)),0};
            });
            m.oval(hand-longAxis*.006f,lateral*(.035f*extent),.019f*extent,a.skin,16,10,Flesh);
        }
        int item=int(a0[9]);
        for(int d=0;d<5;d++){
            float flex=d==1?angle(6):angle(5);
            int base=24+i*20+d*4;
            float spread=(2.5f-d)*s;
            V tangent=unit(longAxis+lateral*(spread*a0[8]));
            V root=hand+lateral*(spread*.0187f*extent)+longAxis*((d==4?-.002f:.007f)*extent);
            if(!d){
                root=wrist+(longAxis*.028f+lateral*(s*.023f)+palm*.004f)*extent;
                tangent=unit(longAxis*.52f+lateral*(.78f*s));
            }
            static const float L[5][3]={{.034f,.027f,.022f},{.038f,.023f,.018f},{.043f,.026f,.019f},{.04f,.024f,.018f},{.032f,.017f,.016f}};
            j[base]=root;
            for(int k=0;k<3;k++){
                float omega=flex*(k==0?.51f:k==1?1.29f:1.72f);
                if(!d)omega=.17f+.175f*k+.137f*omega;
                V dir=tangent*cosf(omega)+palm*sinf(omega);
                V end=root+dir*(L[d][k]*extent);
                j[base+1+k]=end;
                if(draw){
                    float r=(d==0?.0111f:.0097f)*extent*(d==4?.865f:1)*(1-.115f*k);
                    m.stick(root,end,r,r*.862f,a.skin,10,Flesh);
                    m.oval(root,dir*r*1.11f,r*1.026f,a.skin,10,6,Flesh);
                    if(k==2){
                        m.oval(end,dir*r*.91f,r*.861f,a.skin,10,6,Flesh);
                        m.oval(end-dir*.0042f-palm*(r*.57f),dir*.0058f,r*.565f,a.skin*1.172f,8,5,Flesh);
                    }
                }
                root=end;
            }
        }
        if(item){
            V u=longAxis,v=lateral,n=palm;
            V contact=hand+longAxis*.013f+n*(.018f*extent);
            j[64+i]=contact;
            if(!draw)continue;
            m.part=6;
            if(item==1){
                V wood=rgb(0x5c3523);
                box(m,contact+n*.022f,u*.211f,v*.157f,n*.034f,rgb(0xdecda4),Page);
                for(float delta:{.003f,.041f})box(m,contact+n*delta,u*.22f,v*.169f,n*.006f,wood,Frame);
                box(m,contact+n*.022f+v*.082f,u*.22f,v*.009f,n*.044f,wood,Frame);
                for(float t:{-.083f,.079f})box(m,contact+n*.022f+u*t+v*.082f,u*.009f,v*.014f,n*.048f,rgb(0xcd963e),Leather);
                for(int l=0;l<4;l++){
                    float a=.16f-.016f*l;
                    box(m,contact+n*.0445f,u*a,v*.003f,n*.001f,rgb(0xb48349),Leather);
                }
            }else{
                float heights[]={0,.008f,.016f,.052f,.09f,.108f,.112f,.109f,.062f,.012f,.009f};
                float radii[]={.033f,.037f,.032f,.045f,.05f,.053f,.052f,.048f,.042f,.024f,0};
                skin(m,44,10,Leather,[&](int k,int r){
                    float f=k*tau/44;
                    V c=rgb(r==4||r==6?0xe8b473:r>7?0x5b2e1b:0xa74e2d);
                    return Vertex{contact+n*heights[r]+(u*sinf(f)+v*cosf(f))*radii[r],{},c,0};
                });
            }
        }
    }
}
