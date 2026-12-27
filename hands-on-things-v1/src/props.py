from shapes import *

def furnished(a):
    g=Shapes(a)
    m=g.m;k=m.key
    b=g.box;c=g.stick;o=g.ball;t=m.u;add=g.node
    def lines(n,w,depth,z,x=0):
        for i in range(6):
            for side in [-1,1]:
                l=w*(.4-.029*((i*2+side)%3))
                b(n,[side*w*.233,x+i*depth/8-depth*.281,z],[l,.004,.0014],edge)
    def book(n):
        b(n,[0,0,0],[.258,.256,.032],wine)
        b(n,[0,0,0],[.258,.239,.026],ivory)
        if k=='read':
            b(n,[0,0,-.016],[.227,.239,.0006],ivory)
            lines(n,.227,.219,-.0164)
            b(n,[0,0,.016],[.009,.255,.0005],edge)
        for side in [-1,1]:
            if k=='read' and side<0:continue
            b(n,[0,0,side*.014],[.258,.256,.004],wine)
            for x in [-.101,.101]:b(n,[x,0,side*.016],[.003,.213,.0008],brass,4)
            for y in [-.103,.103]:b(n,[0,y,side*.016],[.203,.003,.0008],brass,4)
            b(n,[0,0,side*.016],[.066,.066,.0008],brass,4,rz(pi/4))
        for x in [-.121,.121]:b(n,[x,0,0],[.014,.258,.032],edge)
    def seat(n):
        b(n,[0,-.033,0],[.547,.066,.491],wood)
        for i in [-1,1]:
            for j in [-1,1]:b(n,[i*.224,-m.seat*.5,j*.191],[.044,m.seat,.048],edge)
            b(n,[i*.221,.27,-.211],[.046,.613,.054],wood)
        for y in [.264,.452]:b(n,[0,y,-.211],[.441,.112,.046],wood)
    def dowel(n,r=.0145,h=.11):
        c(n,-Y*h*.5,Y*h*.5,r,edge,0,24)
    def crossbar(n,l,w):
        b(n,[0,0,0],[l,.024,w],wood)
    wine='7e2f23'
    if 'desk' in m.objects:
        for i in range(5):
            b('desk',[0,-.037,(i-2)*.142],[1.412,.074,.141],color(wood)*(.84+.07*i))
        for x in [-.566,.563]:
            for z in [-.264,.258]:b('desk',[x,-m.desk*.502,z],[.07,m.desk,.072],edge)
    if 'door' in m.objects:
        for x in [-.077,.883]:
            b('jamb',[x,1.024,0],[.141,2.048,.194],wood)
            b('jamb',[x,1.984,0],[.192,.139,.218],edge)
        b('jamb',[.393,2.076,0],[1.178,.131,.223],edge)
        for i in range(7):
            b('door',[(i+.5)*.113,.996,0],[.111,1.962,.067],color(wood)*(.81+.062*(i%4)))
        for h in [.187,1.01,1.735]:
            b('door',[.392,h,-.043],[.767,.114,.047],edge)
            for i in range(5):o('door',[.076+i*.159,h,-.069],.011,brass,4)
        c('door',[.711,1.177,-.033],[.711,1.177,-.083],.011,brass,4)
        o('knob',[0,0,0],.019,brass,4,22)
    if 'book' in m.objects:book('book')
    if k=='reveal':
        center,left=m.objects['roller1'][0],m.objects['roller-1'][0]
        span=center[:,0]*2
        add('sheet',.5*(center+left),I,xyz(span,1,1))
        b('sheet',[0,0,0],[1,.372,.002],ivory)
        for j in [-1,1]:
            n='roller'+str(j)
            c(n,[0,-.223,0],[0,.223,0],.0145,wood,0,24)
            for v in [-1,1]:o(n,[0,.226*v,0],.023,brass,4)
            for i in range(9):
                b('sheet',[j*.212,.107-.028*i,.0013],[.307-.036*(i%3),.007,.0012],edge)
        b('sheet',[0,.144,.0013],[.57,.013,.0013],red)
    if k=='close':
        b('block',[0,0,0],[.231,.059,.316],ivory)
        b('block',[0,-.033,0],[.234,.011,.332],edge)
        b('cover',[.114,0,0],[.228,.013,.318],wine)
        b('cover',[.112,-.007,0],[.102,.003,.124],brass,4)
        o('stud',[0.,0.,0.],.019,brass,4,22)
    if k=='underline':
        b('page',[0,0,0],[.391,.004,.311],ivory)
        for j in range(8):
            for l in range(5):b('page',[-.124+.062*l,.0027,.023+.028*(j-4)],[.044+.007*((l+j)%2),.001,.006],dark)
        c('pen',-.069*Y,.127*Y,.0085,red,0,20)
        c('pen',-.094*Y,-.061*Y,.001,dark,0,14,.0085)
        v=np.maximum(.00001,.267*ramp(t,.213,.807))
        add('rule',xyz(.143-v*.5,m.desk+.0067,.363),I,xyz(v,1,1))
        b('rule',[0,0,0],[1,.001,.004],red)
    if 'cup' in m.objects:
        dowel('cup',.0145,.161)
        g.trunk('cup',[0,0,0],Y,[(.042,.016),(.075,.072),(.143,.082),(.143,.073),(.098,.059),(.066,.014)],brass,4,30)
        c('cup',-.121*Y,-.105*Y,.067,brass,4,24)
        c('cup',-.109*Y,-.068*Y,.058,brass,4,22,.0145)
    if 'dish' in m.objects:
        g.trunk('dish',[0,0,0],Y,[(-.076,.001),(-.076,.147),(-.016,.189),(-.012,.175),(-.058,.122),(-.058,.001)],blue,0,42)
        for s in [-1,1]:
            c('dish',[.213*s,-.06,0],[.213*s,.079,0],.006,brass,4,20)
            c('dish',[.213*s,-.059,0],[.149*s,-.059,0],.005,brass,4)
            o('dish',[.058*s,-.015,0],[.059,.049,.057],clay,0,18)
    if k=='choose':
        g.trunk('basket',[0,0,0],Y,[(0,.142),(.121,.19),(.126,.186),(.119,.181),(.015,.135)],wood,1,32,.019)
        for j in range(4):g.trunk('basket',[0,0,0],Y,[(.017+j*.03,.155+.011*j),(.029+j*.03,.159+.011*j)],edge,1,32)
        for j in range(10):
            o('basket',[.126*np.sin(j*2.12),.103,.126*np.cos(j*2.12)],.045,green if j%2 else red)
        o('apple',[0,0,0],.019,red,0,22)
    for n in ['seat','chair']:
        if n in m.objects:seat(n)
    if k=='rise':
        c('cane',-Y*.928,Y*.104,.018,wood,0,26)
        o('cane',Y*.103,.036,brass,4,18)
        c('cane',-Y*.928,-Y*.869,.021,dark)
    if k in ['kneel','wake']:
        w='bed'
        b(w,[0,-.109,0],[1.966,.212,.914],ivory,1)
        b(w,[0,-.219,0],[2.003,.114,.934],wood)
        for j in [-1,1]:
            for l in [-1,1]:b(w,[j*.916,-.239,.391*l],[.077,.564,.077],edge)
        b(w,[.961,.096,0],[.071,.631,.948],edge)
        o(w,[.67,.049,0],[.223,.073,.34],stone,1,22)
        b(w,[-.488,-.033,0],[.916,.081,.918],blue,2)
        if k=='wake':c('post',-Y*.644,Y*.512,.0145,wood,0,24)
    if k=='car':
        for x in [-.913,.954]:
            for z in [-.167,-1.163]:
                c('vehicle',[x,-.213,z+.076],[x,-.213,z-.079],.233,dark,0,24)
                c('vehicle',[x,-.213,z+.083],[x,-.213,z+.089],.137,grey,4,20)
        for j in [-1,1]:
            b('vehicle',[j*.984,.072,-.658],[.929,.467,1.418],blue)
            b('vehicle',[j*.618,.633,-.601],[.087,.921,1.25],blue)
        b('vehicle',[0,1.092,-.63],[1.317,.079,1.413],blue)
        b('vehicle',[0,.037,-1.167],[1.57,.409,.337],blue)
        b('vehicle',[0,-.044,-.133],[1.36,.081,.972],dark)
        b('vehicle',[0,.303,-.441],[.642,.681,.134],edge)
        b('vehicle',[-.613,.186,.491],[.088,.611,.911],blue)
        dowel('door-bar')
        c('door-bar',[0,0,0],[-.188,0,0],.017,grey)
    if k=='peg':
        b('rack',[0,-.692,.132],[.13,1.601,.121],wood)
        b('rack',[0,-1.456,.087],[.584,.047,.374],edge)
        c('rack',[0,0,.114],[0,0,-.031],.009,grey,4)
        o('rack',[0,0,-.027],.015,brass,4)
        dowel('pin',.006)
        centre=m.objects['pin'][0]
        f=np.maximum(0,t-.679)
        # Inextensible strips pivot below the pin. Displacement decays to rest.
        for j in range(13):
            v=j/12
            ang=.415*np.sin(f*36-v*.26)*np.exp(-12*f)*ramp(t,.55,.701)
            r=roll(ang)
            q=centre+apply(r,xyz(.0,-.038-j*.049,-.035))
            w=.058+.266*ramp(v,0,.461)
            n=add('linen'+str(j),q,r)
            for d in range(10):
                b(n,[(d-4.5)*w*.1,0,.017*np.sin(d*2.36)],[w*.103,.056,.038],
                  'e3ba63' if j in (1,10) else wine,2)
    if k=='drape':
        pos=m.objects['hem1'][0];x=pos[:,0]
        for s in [-1,1]:dowel('hem'+str(s),.006)
        for i in range(17):
            a=i/8.-1
            q=pos.copy();q[:,0]*=a
            q[:,2]-=.016*np.sin(6*a)+.024
            n=add('fold'+str(i),q,I,xyz(x/.273,1,1))
            b(n,[0,-.29+.02*abs(a),0],[.037,.593,.058],blue,2)
            b(n,[0,-.551+.02*abs(a),-.006],[.037,.022,.059],ivory)
            b(n,[0,.046,-.103],[.037,.034,.211],blue,2)
            b(n,[0,-.175,-.204],[.037,.45,.038],blue,2)
    if k=='shed':
        for j in range(17):
            a=j/8.-1
            pos=m.objects['mantle'][0]
            high=pos[:,1]
            f=ramp(t,.295,.864)
            q=xyz(pos[:,0]+a*(.267+.113*f),high,pos[:,2]+.086*a*a+.012*np.sin(5*a))
            for i in range(13):
                h=.061*i
                low=high-h
                p=xyz(q[:,0]+.046*a*np.sin(7*h),np.maximum(.029+abs(a)*.015,low),
                      q[:,2]-.062*np.sin(h*4+t*9)*f-.598*np.maximum(0,.052-low))
                name=add('wool%d.%d'%(i,j),p)
                b(name,[0,0,0],[.056,.068,.056],ivory if i in (1,11) else red,1)
    if k=='ignite':
        g.trunk('lamp',[0,0,0],Y,[(0,.093),(.054,.115),(.134,.05),(.174,.021)],brass,4,24)
        c('lamp',[0,.159,0],[0,.217,0],.006,dark)
        dowel('taper',.0085,.203)
        o('taper',Y*.114,[.014,.024,.014],'ffb620')
        c('taper',Y*.107,Y*.168,.017,'ffdf5e',0,12,.001)
        add('fire',[.08,m.desk+.212,.417],I,xyz(.001+.999*ramp(t,.544,.652),.001+1.12*ramp(t,.544,.652),.001+ramp(t,.544,.652)))
        o('fire',Y*.042,[.029,.047,.029],'ff9e22')
        c('fire',Y*.049,Y*.114,.027,'ffdb5a',0,12,.002)
    if k=='draw':
        for i in range(20):
            a=i*pi*.1
            b('well',[.476*np.sin(a),-.267,.476*np.cos(a)],[.145,.541,.089],color(stone)*(.73+.25*np.sin(a*3)**2),0,ry(a))
        g.trunk('pail',[0,0,0],Y,[(-.336,.109),(-.093,.131),(-.093,.119),(-.288,.097)],wood,0,24)
        for y in [-.296,-.136]:c('pail',Y*y,Y*(y+.019),.133 if y>-.2 else .122,dark,4,26)
        for s in [-1,1]:
            c('pail',X*.131*s-.161*Y,.131*s*X+.056*Y,.0145,edge,0,20)
        c('well',[0,-.064,0],[0,-.05,0],.462,'347999',0,54)
        add('water',m.objects['pail'][0]+xyz(0,-.27+.166*ramp(t,.445,.538),0))
        c('water',Y*0,.009*Y,.111,'3e9dad',0,28)
    if k=='break':
        for s in [-1,1]:
            name='piece'+str(s)
            # Split oval with parallel sides at the finger pads.
            col,angle=np.meshgrid(lin(0,1,14),lin(0,2*pi,48))
            u=np.cos(angle);w=np.sin(angle)
            oval=np.sqrt(np.maximum(0,1-((1-col)*.999)**3.8))
            v=.018*np.sign(w)*np.minimum(1,abs(w)*2.2)
            bread=xyz(-s*col*.124,.087*oval*u,v)
            g.grid(name,bread,'c4772c')
            for end in (0,-1):
                profile=bread[:,end]
                g.grid(name,np.stack((profile,profile*[1,0,0]),axis=1),'fff2bb' if end else 'a35519')
            for j in range(10):
                o(name,[-s*.122,.0155*j-.069,.001],[.004,.015,.017],ivory)
            for j in range(3):
                o(name,[-s*(.082+.006*j),.037*(j-1),.017],[.025,.005,.001],ivory,0,12,rz(.449))
            for i in range(6):
                u=ramp(t,.35+i*.032,.77+i*.028)
                center=m.objects[name][0]
                fall=xyz(-s*(.12+u*.083),.041-.021*i-1.26*u*u,.117*(u-.41))
                n=add('crumb%d.%d'%(s,i),center+fall,I,xyz(*([.01+.99*np.sin(pi*u)]*3)))
                o(n,[0,0,0],.003+.00051*i,ivory)
    if k=='mend':
        dowel('stick');dowel('shuttle',.0085,.19)
        for j in range(11):
            c('net',[(j-5)*.042,-.201,0],[(j-5)*.042,.185,0],.002,edge)
            c('net',[-.21,(j-5)*.036,0],[.21,(j-5)*.036,0],.002,edge)
        b('net',[0,-.204,0],[.524,.019,.031],wood)
        for x in [-.219,.219]:b('net',[x,-.034,0],[.023,.68,.034],wood)
        g.link('thread',m.objects['shuttle'][0]+apply(m.objects['shuttle'][1],Y*.094),[.054,1.166,.453],.0025,ivory)
    if k=='sort':
        for j in range(3):
            n='coin'+str(j)
            for i in range(16):
                c(n,Y*(-.055+.006875*i),Y*(-.048125+.006875*i),.018,brass if i%2 else 'cd8739',4,24)
            for x in [-1,1]:c('desk',[x*.112,.001,.016+j*.068],[x*.112,.005,.016+j*.068],.026,brass,4,24)
    if k=='phone':
        dowel('phone',.0145,.226)
        b('phone',[.034,0,.024],[.048,.19,.018],dark)
        b('phone',[.034,.013,.034],[.043,.129,.003],blue)
        for s in [-1,1]:
            o('phone',[0,s*.093,0],[.031,.039,.029],dark)
            c('phone',[0,s*.096,0],[0,s*.096,.047],.033,dark,0,22)
        b('desk',[-.236,.016,-.302],[.102,.032,.09],dark)
    if k=='point':
        b('photo',[0,0,0],[.403,.347,.023],edge)
        b('photo',[0,0,-.013],[.36,.304,.004],ivory)
        b('photo',[0,-.338,.012],[.041,.342,.032],wood)
        b('photo',[0,-.388,0],[.239,.034,.167],edge)
        for x,y,c0 in [(-.081,-.026,green),(.059,.027,wine)]:
            o('photo',[x,y+.041,-.017],[.046,.061,.005],skin)
            o('photo',[x,y+.084,-.018],[.048,.029,.006],hair)
            o('photo',[x,y-.059,-.018],[.072,.066,.005],c0)
    return g
