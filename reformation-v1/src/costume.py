"""Layered dress on a neutral, removable fitting form. Metres. Front at -Y."""
from builders import *
from scipy.interpolate import PchipInterpolator
import sys

roles=['faculty','friar','pressman','trader','matron','field','crown','clerk','guard']
years=[1520,1600]
K=V([.014,.013,.019])
ivory=V([.842,.836,.798])
flour=V([.677,.611,.493])
wine=V([.257,.017,.028])
vermilion=V([.536,.058,.022])
ink=V([.026,.053,.099])
indigo=V([.041,.121,.191])
jade=V([.021,.136,.097])
bark=V([.109,.048,.026])
mustard=V([.52,.239,.026])
caramel=V([.191,.074,.029])
copper=V([.33,.141,.054])
steel=V([.499,.537,.552])
gilt=V([.921,.555,.115])
hide=V([.077,.035,.021])
wood=V([.314,.21,.138])
def sample(profile,z):
    return PchipInterpolator(V(profile)[:,0],V(profile)[:,1:])(z)

class Suit(Model):
    def __init__(self,key,year):
        super().__init__(years.index(year)*13+roles.index(key)+202)
        self.late=year==1600
        self.role=key
        self.rich=key in ('trader','matron','clerk','crown')
        self.f=key=='matron'
    def cord(self,name,path,r,c,k=FLAT,n=7):
        p=V(path)
        e=unit(np.gradient(p,axis=0));axis=np.eye(3)[np.argmin(abs(e).max(0))]
        a=unit(np.cross(e,axis));b=np.cross(e,a)
        t,s=np.meshgrid(lin(0,2*pi,n),np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))])
        self.grid(name,k,p[:,None]+r*(a[:,None]*cos(t)[...,None]+b[:,None]*sin(t)[...,None]),t*r,s,c)
    def cut(self,name,pr,c,k=FLAX,fold=0.,pleats=14,opening=0,trim=None,band=None,
            offset=(0,0,0),arm=0,ornament=False,drape=0.,n=64,warp=0.,seam=False):
        # Interpolate radii along the length. Use one material chart per panel.
        lo,hi=pr[0][0],pr[-1][0]
        q=lin(lo,hi,max(len(pr)*2,8,round((hi-lo)*36)))
        z=np.unique(np.r_[q,V(pr)[:,0]])
        a,b=np.meshgrid(lin(0,1,n),z);t=(b-lo)/(hi-lo)
        o=opening if np.isscalar(opening) else opening[0]*(1-t)+opening[1]*t
        u=o+a*(2*pi-2*o)
        r=sample(pr,b);x,y=r[...,0],r[...,1]
        ph=pleats*u+warp*sin(6*b+2*u)+.27*sin(3*u-2*b)
        fold_h=fold*(.71+.29*cos(t*pi))*(sin(ph)+.211*cos(2*ph)+.136*sin(7*u+3*b))
        fold_h+=fold*.112*sin(7*u+25*b)
        fold_h=np.maximum(fold_h,-.71*np.minimum(x,y))
        px=(x+fold_h)*sin(u);py=-(y+fold_h)*cos(u)
        if r.shape[-1]>2:py+=r[...,2]
        if arm:
            elbow=np.interp(b,[.847,1.126,1.398,1.463],[.348,.31,.19,.175])
            px+=arm*elbow;py+=np.interp(b,[.847,1.13,1.394],[-.077,.023,0])
        p=xyz(px,py,b-drape*(1-t)**2*(.185*sin(5*u)+.82*cos(u)))+offset
        # Woven lozenges are locked to the material, independent of lighting.
        color=np.broadcast_to(c,p.shape).copy()
        color*=np.clip(1+.092*sin(4*u+b*3)+.049*cos(8*u+2*b),.7,1.2)[...,None]
        if ornament:
            d=abs(cos(11*u)+.818*cos(47*b+1.68*sin(2*u)))
            color+=np.where((d>1.33)[...,None],V(c)*.76,.0)
        self.grid(name,k,p,u*np.mean(x),b,color)
        if trim:
            tc,tr,tk=trim
            self.cord(name+'-hem',p[0],tr,tc,tk)
            if np.any(o):
                for i in [0,-1]:self.cord(name+'-front',p[:,i],tr*1.21,tc,tk)
        if seam:
            self.cord(name+'-piping',p[-1],.0038,flour,FLAX)
        if band:
            tc,tr,tk=band
            self.cord(name+'-braid',p[np.argmin(abs(z-lo-.028))],tr,tc,tk)
        return p

    def head(self):
        # No hair, eyes or portrait. All visible wood can be hidden by node prefix.
        self.cut('form-neck',[(1.36,.067,.073),(1.45,.062,.064),(1.549,.056,.056)],wood,WOOD,n=30)
        self.cut('form-head',[(1.483,.019,.031,-.057),(1.502,.054,.058,-.039),(1.537,.073,.079,-.02),
                 (1.608,.087,.102,-.001),(1.671,.083,.093,.016),(1.708,.055,.07,.019),(1.726,.002,.002,.024)],wood,WOOD,n=46)
        for a in [-1,1]:
            self.ball('form-ear',[a*.084,-.006,1.564],[.014,.014,.032],wood,14,WOOD)
            self.ball('form-hand',[a*.359,-.086,.813],[.027,.043,.084],wood,18,WOOD)
            self.ball('form-thumb',[a*.34,-.121,.823],[.017,.02,.043],wood,14,WOOD)
    def shoe(self,a,c):
        late=self.late
        x=a*.104
        self.ball('sole',[x,-.042,.021],[.057 if late else .067,.146,.02],K,22,TAR)
        self.ball('shoe',[x,-.022,.054],[.058,.129,.052],c,20,TAR)
        self.ball('toe',[x,-.104,.045],[.049 if late else .071,.084,.033],c,22,TAR)
        if late:self.brick('heel',[x,.059,.024],[.081,.062,.048],K,TAR)
        self.brick('vamp',[x,-.064,.091],[.098,.032,.012],c*1.46,TAR)
        if self.rich:
            self.loop('clasp',[x,-.069,.101],X*.024,Y*.015,.003,gilt,GOLD,18,6)
    def hose(self,c,pants=None,short=False,slash=False):
        for a in [-1,1]:
            self.shoe(a,hide if not self.rich else K)
            o=X*.104*a
            self.cut('hose',[(.064,.045,.045),(.158,.036,.039),(.327,.058,.064),(.475,.053,.058),
                (.531,.059,.061),(.719,.086,.09),(.862,.093,.108),(.949,.085,.105)],c,FLAX,fold=.0016,offset=o,n=40)
            if pants is not None:
                if short:
                    pr=[(.663,.095,.098),(.686,.124,.148),(.754,.144,.178),(.831,.131,.17),(.941,.081,.115)]
                else:
                    pr=[(.49,.062,.059),(.522,.068,.071),(.589,.093,.098),(.743,.108,.133),(.913,.096,.128)]
                p=self.cut('breeches',pr,pants,FLAX,.007,10,offset=o,trim=(hide,.006,TAR),warp=.718)
                if slash:
                    for i in range(2,64,6):
                        q=p[:,i:i+4].copy()
                        q+=unit(q-(q[...,2:]*Z+o))*.0062
                        u,v=np.meshgrid(lin(0,.028,q.shape[1]-1),lin(0,.29,len(q)-1))
                        self.grid('panes',FLAX,q,u,v,self.panec)
                        self.cord('piping',q[:,0],.0028,(copper if self.role=="trader" else gilt) if self.rich else flour,FLAT)
        if pants is not None:self.ball('seat',[0,.01,.869],[.18,.136,.11],pants,22,FLAX)
    def waist(self,z=.984,c=hide,w=.056,rx=.179,ry=.134,pouch=False):
        self.cut('girdle',[(z-w/2,rx,ry),(z+w/2,rx-.004,ry-.001)],c,TAR)
        self.loop('buckle',[0,-ry-.008,z],X*.034,Z*w*.483,.006,gilt,BRONZE,26)
        self.bar('tongue',[0,-ry-.009,z],[.033,-ry-.009,z],.004,gilt,GOLD)
        if pouch:
            self.ball('purse',[-rx*.769,-.113,z-.111],[.081,.048,.092],caramel,22,TAR)
            self.brick('flap',[-rx*.769,-.161,z-.094],[.117,.018,.053],hide,TAR,-.14)
            self.ball('stud',[-rx*.767,-.177,z-.104],[.009]*3,gilt,10,GOLD)
            for j in [-1,1]:self.bar('ties',[-rx*.766+j*.029,-.132,z],[-rx*.76+j*.028,-.138,z-.109],.008,hide,TAR)

    def sleeve(self,c,style='plain',puff=None,cuff=None):
        for arm in [-1,1]:
            broad=style in ['bell','habit']
            r=.136 if broad else .059
            pr=[(.878,r,r),(.976,r*.955,r), (1.073,.105 if broad else .069,.096 if broad else .066),
              (1.148,.097 if broad else .081,.108 if broad else .081),(1.289,.089,.098),(1.379,.096,.109),(1.418,.086,.088),(1.456,.019,.023)]
            if style=='rolled':
                pr=[(.882,.04,.049),(.991,.048,.056),(1.072,.058,.055),(1.167,.051,.053)]
                self.cut('form-arm',pr,wood,WOOD,arm=arm)
                pr=[(1.078,.066,.074),(1.114,.086,.083),(1.187,.091,.088),(1.303,.082,.087),(1.383,.09,.101),(1.446,.021,.019)]
            p=self.cut('sleeve',pr,c,FLAX,.0068 if broad else .0049,11,arm=arm,warp=1.46,n=44,
                       trim=(c*.78,.0049,FLAX))
            if style=='rolled':
                self.cut('rolled',[(1.052,.08,.079),(1.077,.089,.086),(1.091,.081,.08),(1.113,.091,.091),(1.148,.081,.089)],c*1.16,FLAX,.0045,12,arm=arm,warp=1.39)
            if puff is not None:
                pr=[(1.152,.082,.089),(1.214,.114,.119),(1.311,.125,.138),(1.383,.105,.111),(1.455,.049,.064),(1.471,.008,.01)]
                g=self.cut('puff',pr,puff,FLAX,.008,12,arm=arm,warp=.716,trim=(c,.009,FLAX),n=72)
                for i in range(0,72,6):
                    v=g[:,i:i+4].copy()
                    v+=unit(v-g[:,:72].mean(1)[:,None])*.006
                    a,b=np.meshgrid(lin(0,.028,3),lin(0,.33,len(v)-1))
                    self.grid('slashed',FLAX,v,a,b,c)
                    self.cord('sleeve-trim',v[:,0],.0023,(copper if self.role=="trader" else gilt) if self.rich else c,FLAT)
            if cuff is not None:
                self.cut('cuff',[(.85,.066,.063),(.904,.064,.066),(.928,.056,.066)],cuff,FLAX,.0039,13,arm=arm,trim=(cuff,.004,FLAX),seam=True)
    def doublet(self,c,flat=False,motif=False):
        t=self.late
        pr=[(.897,.189,.153,-.011),(.96,.169,.142,-.011 if t else -.001),(1.039,.159,.116,0),
           (1.209,.182,.135,.004),(1.321,.214,.141,0),(1.396,.231,.118,.002),
           (1.437,.168,.101,.004),(1.465,.078,.079,0)]
        p=self.cut('doublet',pr,c,FLAX,.003,16,ornament=motif,n=96)
        if not flat:
            self.cord('binding',p[:,0],.006,c*.61,FLAX)
            for j in range(1,14):
                z=.931+j*.038
                rz=sample(pr,z)
                self.ball('buttons',[.007,rz[2]-rz[1]-.01,z],[.0081,.0066,.0081],
                      gilt if self.rich else hide,9,GOLD if self.rich else FLAT)
    def ruff(self,r=.169,turns=31):
        u,v=np.meshgrid(lin(0,2*pi,turns*12),lin(0,1,9))
        rad=.064+(r-.064)*v
        p=xyz(rad*sin(u),-1.028*rad*cos(u),1.486+.037*v-.022*cos(u)+(.015+.021*v)*sin(u*turns))
        self.grid('ruff',FLAX,p,u*.16,v*.1,ivory)
        self.cord('selvage',p[-1],.0027,marble,FLAT,5)
        self.cord('insert',p[-2],.0017,flour,FLAT,5)
        self.grid('fan',FLAX,p-xyz(0,0,.01+.008*v),u*.13,v*.091,flour)
        self.cut('band',[(1.422,.087,.08),(1.504,.085,.083)],flour)
    def collar(self,w=.131):
        self.cut('collar',[(1.373,w*1.17,w+.021),(1.438,w,.13),(1.471,.082,.077)],ivory,
                 FLAX,.002,10,opening=(.114,.023),trim=(flour,.0037,FLAX),drape=.018)
    def cap(self,c,r=.16,h=.06,jewel=False):
        z=1.633
        self.cut('cap',[(z,.101,.116),(z+.029,.104,.119),(z+.041,r*.854,r*.74),(z+.042+h*.33,r,r*.91),(z+h+.026,r*.76,r*.723),(z+h+.04,.003,.004)],
            c,FLAX,.0041,10,warp=.88,drape=.016 if not self.late else 0,offset=[0,0,.008],trim=(c*.74,.007,TAR))
        self.loop('hat-band',[0,.006,z+.028],X*.11,Y*.122,.007,c*1.72,FLAX)
        if jewel:self.ball('hat-pin',[-.077,-.086,1.666],[.022,.018,.021],gilt,14,GOLD)
    def brim(self,c,r,h,straw=False):
        self.cut('crown',[(1.653,.107,.124),(1.677,.112,.126),(1.679+h*.78,.09,.105),(1.683+h,.077,.089),(1.685+h,.001,.003)],c,FLAX,.002,9)
        a,b=np.meshgrid(lin(0,2*pi,96),lin(.101,r,14))
        self.grid('brim',FLAX,xyz(b*sin(a),-b*1.1*cos(a),1.659-(b-.1)*(.173+.22*cos(a)+.109*sin(3*a))),a*.16,b,c)
        self.loop('band',[0,.0,1.682],X*.111,Y*.124,.011,hide,TAR)
        if straw:
            for j in range(1,12,2):
                rr=.102+(r-.102)*j/12
                angle=u[0]; self.cord('plait',xyz(rr*sin(angle),-rr*1.1*cos(angle),1.659-(rr-.1)*(.173+.22*cos(angle)+.109*sin(3*angle))),.002,c*.712)
    def livery(self,c):
        t=lin(-1,1,80)
        q=xyz(.192*t,-.169+.066*t*t,1.192+.215*abs(t)**1.79)
        self.cord('chain',q,.008,gilt,GOLD)
        for v in q[::4]:self.ball('livery',v,[.013,.009,.013],gold,10,GOLD)
        self.loop('medal',[0,-.173,1.161],X*.034,Z*.041,.009,gilt,GOLD)
        self.ball('medal',[0,-.178,1.161],[.032,.008,.038],c,20,BRONZE)
    def cloak(self,c,border,end=.21,wide=.325,opening=(.56,.29),ermine=False):
        broad=self.role in ('clerk','crown') and (self.late or self.role=='crown')
        width=.295 if broad else .245
        depth=.236 if broad else .193
        pr=[(end,wide,wide*.881,.006),(.759,width,depth,.016),(.869,width*.955,depth*.95,.013),
             (1.09,.206,.161,.008),(1.339,.239,.156,.007),(1.434,.217,.132,.011),(1.464,.092,.098,.009)]
        p=self.cut('gown',pr,c,FLAX,.0169,16,opening,trim=(border,.012,FLAX),band=(border,.007,FLAX),warp=.668,drape=.034,n=100)
        if not self.late or ermine:
            q=self.cut('revers',[(1.048,.234,.199),(1.276,.257,.202),(1.391,.278,.203),(1.437,.246,.177),(1.472,.167,.154),(1.489,.113,.123)],
                      border,FLAX,.007,16,opening=(.838,.526),trim=(border*.72,.009,FLAX),n=74)
            if ermine:
                for row in q[2:-1:4]:
                    for x in row[3:-1:6]:
                        v=unit(x*V([1,1,0]))
                        self.ball('spots',x+v*.001,[.006,.006,.014],K,8)
        if self.late and self.role=='faculty':
            self.cut('stole',[(.86,.224,.181),(1.271,.243,.179),(1.383,.266,.174),(1.429,.199,.132),(1.45,.111,.093)],
                     K*1.64,FLAX,.005,8,opening=(.759,.482),trim=(K*.5,.011,FLAX))
    def scholar(self):
        t=self.late
        self.hose(K*2)
        self.doublet(K*2)
        self.sleeve(K,'bell',cuff=ivory)
        self.cloak(K*1.17,hide if not t else K*.82,.162 if not t else .092,.342 if t else .307,(.327,.199))
        if t:
            self.ruff(.152,35)
            self.cap(K,.117,.081)
            self.brick('square',[0,0,1.77],[.264,.264,.021],K,FLAX,pi/4)
            self.cord('tassel',[[0,0,1.784],[.129,-.033,1.788],[.184,-.064,1.752],[.181,-.062,1.645]],.0065,copper,FLAX)
        else:
            self.collar(.109)
            self.cap(K,.169,.064)
    def habit(self):
        t=self.late
        self.hose(hide);c=hide*1.44 if not t else V([.063,.044,.029])
        self.sleeve(c,'habit')
        self.cut('habit',[(.061,.327,.248),(.346,.286,.23),(.75,.226,.184),(.972,.182,.148),
               (1.212,.217,.162),(1.381,.241,.156),(1.451,.091,.096)],c,FLAX,.017,15,warp=1.318,drape=.022,n=92,trim=(c*.77,.005,FLAX))
        self.cut('cowl',[(1.236,.27,.189,.022),(1.361,.29,.187,.016),(1.425,.232,.151,.009),(1.511,.119,.122,.023)],c*1.28,FLAX,.009,19,warp=.895,drape=.065)
        if t:
            self.cut('hood',[(1.389,.148,.147,.032),(1.57,.129,.141,.031),(1.731,.112,.142,.01),
                     (1.782,.071,.094,.017),(1.812,.003,.004,.027)],c,FLAX,.007,10,opening=(1.22,.463),trim=(c*1.46,.007,FLAX))
        else:
            self.cut('hood',[(.968,.014,.039,.204),(1.168,.121,.084,.189),(1.334,.156,.088,.166),
               (1.494,.115,.059,.129),(1.508,.081,.047,.122)],c*1.073,FLAX,.012,11,warp=1.13)
            self.cap(c*.69,.102,.071)
        for i in range(2):
            self.loop('cord',[0,0,.957+.012*i],X*.207,Y*.169,.008,flour,FLAX,66)
        for j in [0,1]:
            q=lin(0,1,24)
            p=xyz(-.087+.032*j+.023*sin(q*4),-.167-.064*q,.972-(.438+.092*j)*q)
            self.cord('rope',p,.0076,flour,FLAX)
            for loc in p[12::5]:self.ball('knot',loc,[.016,.016,.021],flour,10,FLAX)
    def labour(self,craft):
        t=self.late
        c=(indigo if t else caramel) if craft else (moss if t else copper)
        self.hose(bark if t else (ink if craft else hide),c*.83 if t else None)
        self.doublet(flour if craft else c,flat=craft)
        self.sleeve(flour,'rolled' if craft or not t else 'plain')
        self.cut('skirt',[(.734 if t else .628,.23,.173),(.846,.212,.153),(.983,.177,.142)],c,FLAX,.009,12,opening=(.29,.016),warp=.81)
        if craft:
            # A stained apron with a square bib and a tied back.
            u,z=np.meshgrid(lin(-1,1,36),lin(.382 if not t else .621,1.308 if not t else 1.047,44))
            w=np.interp(z,[.419,.766,1.012,1.133,1.308],[.232,.232,.201,.139,.115])
            y=np.interp(z,[.419,.729,.971,1.046,1.297],[-.162,-.195,-.172,-.149,-.173])
            p=xyz(w*u,y+.039*u*u+.012*cos(17*u+6*z),z+.009*cos(u*6)*np.maximum(0,1-z))
            st=(.74+.173*sin(6*u+z)*sin(15*z)+.11*sin(3*u+2*z))
            col=st[...,None]*(bark if t else caramel)
            for i in range(62):
                q=(u-self.r.uniform(-.8,.8))**2+((z-self.r.uniform(.6,1.162))*4)**2
                col[q<self.r.uniform(.0004,.005)]*=.151
            self.grid('apron',TAR,p,u*.22,z,col)
            self.cord('top-edge',p[-1],.006,hide,TAR)
            for j in [0,-1]:
                self.cord('edge',p[:,j],.004,hide,TAR)
                a=p[-1,j]
                if not t:
                    self.cord('suspender',[a,[a[0],-.102,1.406],[a[0],-.026,1.463],[a[0],.117,1.395],[a[0],.14,1.021]],.016,hide,TAR)
            for j in [-1,1]:
                v=lin(0,1,16)
                self.cord('tape',xyz(.066*j*v,.183+.01*sin(5*v),.981-.202*v),.009,c,TAR)
            if t:
                self.collar(.109)
                self.brim(K,.148,.091)
                self.cut('jerkin',[(.889,.198,.162),(1.17,.192,.156),(1.386,.244,.151),(1.452,.101,.09)],c,FLAX,.004,10,opening=(.248,.481),trim=(K,.007,TAR))
            else:self.cap(burg,.129,.085)
        else:
            self.collar(.121 if t else .101)
            if t:self.cap(caramel,.156,.078)
            else:self.brim(pine,.232,.102)
        self.waist(.981,w=.034,rx=.204 if craft else .183,ry=.184 if craft else .149,pouch=not craft)
    def civilian(self,admin):
        t=self.late
        c=(ink if t else wine) if admin else (K*1.49 if t else jade)
        base=(wine*.62 if admin else K*4.12) if t else mustard*.71
        self.panec=c
        self.hose(K*2.12,base if t else None,True,t)
        self.doublet(c*1.4,motif=True)
        self.sleeve(c,'plain',base if (not admin or t) else None,ivory)
        if not t:
            self.cloak(c,caramel if admin else bark,.342 if admin else .485,.292,(.654,.417))
            self.cap(c*.715,.158,.082,True)
            self.collar(.132)
        else:
            if admin:self.cloak(c,K,.561,.259,(1.01,.686))
            self.ruff(.159 if admin else .207,38)
            self.brim(c,.171 if admin else .146,.119 if admin else .152)
        self.waist(.981,pouch=not admin)
        if admin:self.livery(wine)
    def woman(self):
        t=self.late
        self.hose(K*1.82)
        c=wine if not t else ink
        alt=mustard if not t else copper
        lo=.066
        if t:
            pr=[(lo,.552,.447),(.252,.493,.402),(.593,.388,.34),(.85,.263,.249),(.984,.153,.13)]
        else:pr=[(lo,.429,.356),(.28,.376,.298),(.662,.26,.217),(.879,.207,.178),(.984,.154,.117)]
        self.cut('kirtle',[(h+.026 if h==lo else h,x-.008,y-.012) for h,x,y in pr],alt,FLAX,.006,18,trim=(gilt,.008,GOLD),n=96,ornament=True)
        pr2=[(h,x+.026,y+.026) for h,x,y in pr]
        self.cut('gown',pr2,c,FLAX,.021,19,opening=(.497 if t else .251,.053),trim=(gilt,.008,GOLD),
                 band=(gilt,.006,GOLD),n=120,warp=.752,drape=.009)
        self.sleeve(c,'plain',flour if not t else wine,ivory)
        self.cut('bodice',[(.922,.175,.156),(.991,.164,.139),(1.082,.143,.11),(1.24,.174,.139),(1.334,.193,.159),(1.418,.214,.115),
             (1.447,.104,.099)],c,FLAX,.0028,10,ornament=True,trim=(gilt,.006,GOLD),n=80)
        for i in [-1,1]:
            q=lin(0,1,21)
            self.cord('lace',xyz(i*(.008+.141*q),-.166+.016*sin(q*4),.976+.397*q),.007,gilt,GOLD)
            for j in range(8):
                x=.019+.011*j;z=1.035+.034*j
                self.bar('laces',[i*x,-.159,z],[-i*(x+.009),-.163,z+.041],.003,gilt,GOLD)
        self.livery(jade)
        if t:
            self.ruff(.191,39)
            self.brim(K,.149,.119)
        else:
            self.collar(.125)
            self.cut('coif',[(1.436,.084,.078,.096),(1.548,.123,.142,.031),(1.667,.127,.133,.014),
                (1.716,.112,.122,.011),(1.754,.007,.012,0)],ivory,FLAX,.003,13,opening=(1.306,.19),trim=(flour,.005,FLAX))
            self.loop('goldwork',[0,.007,1.661],X*.137,Y*.138,.011,gilt,GOLD)
        self.ball('bun',[0,.119,1.566],[.083,.068,.081],flour,20,FLAX)
    def ruler(self):
        t=self.late
        c=wine*.811 if not t else V([.033,.049,.151])
        self.panec=c*.98
        self.hose(ivory,mustard if t else wine,True,True)
        self.doublet(c,motif=True)
        self.sleeve(c,'plain',gold*.72,ivory)
        self.cloak(wine if not t else ink*1.6,ivory,.428 if not t else .129,.353,(.831,.591),True)
        if t:self.ruff(.206,41)
        else:self.collar(.12)
        self.livery(ink)
        self.waist(.969,gilt)
        self.cap(wine,.12,.092)
        self.cut('circlet',[(1.665,.132,.131),(1.677,.134,.136),(1.714,.139,.141)],
                  gilt,GOLD,trim=(gilt,.007,GOLD),band=(gold,.004,GOLD))
        for i in range(12):
            a=i*pi/6
            pt=V([sin(a),-cos(a),0])
            self.ball('jewel',pt*.138+Z*1.685,[.014,.014,.016],wine if i%2 else jade,12,BRONZE)
            self.bar('point',pt*.137+Z*1.698,pt*.15+Z*1.763,.021,gilt,GOLD,8,.003)
            self.ball('seed',pt*.15+Z*1.763,[.011]*3,ivory,12)
        if t:
            for i in range(4):
                a=i*pi/2;u=V([cos(a),sin(a),0]);s=lin(0,pi/2,27)
                self.cord('arches',u*.139*cos(s)[:,None]+xyz(0,0,1.719+.122*sin(s)),.012,gilt,GOLD)
            self.ball('orb',[0,0,1.855],[.029]*3,gilt,20,GOLD)
    def soldier(self):
        t=self.late
        c=K*1.47 if t else wine
        self.panec=c
        self.hose(bark if t else flour,c if t else mustard,not t,not t)
        self.doublet(c,flat=True)
        self.sleeve(c,'plain',None if t else mustard,bark)
        metal=steel*.347 if t else steel
        p=self.cut('cuirass',[(.951,.205,.186),(1.012,.196,.189),(1.069,.192,.176),
             (1.246,.221,.193),(1.363,.223,.169),(1.421,.194,.116),(1.448,.121,.11)],
             metal,BRONZE,.002 if t else .0057,28,trim=(iron,.009,BRONZE),n=140)
        for j in [0,1]:
            for q in p[2+j*11,:-1:7]:self.ball('rivet',q,[.006,.006,.006],gilt,8,GOLD)
        self.cut('gorget',[(1.36,.235,.171),(1.412,.182,.153),(1.451,.104,.11),(1.483,.091,.088)],
                  metal,BRONZE,trim=(gilt,.004,GOLD))
        self.waist(1.012,rx=.209,ry=.209)
        for side in [-1,1]:
            if t:
                for i in range(7):
                    a,v=np.meshgrid(lin(.048,1.292,26),lin(0,1,4))
                    u=side*a
                    h=.959-i*.044-.047*v
                    r=.209+i*.011+.008*v
                    p=xyz(r*sin(u),-.985*r*cos(u),h+.028*(a-.68)**2)
                    self.grid('tasset',BRONZE,p,a*.25,h,metal)
                    self.cord('tasset-rim',p[-1],.0031,iron,BRONZE,6)
                    for q in [1,6,20,25]:
                        self.ball('rivet',p[2,q],[.0056]*3,gilt,8,GOLD)
                for a0 in [.189,1.028]:
                    r=.22;u=side*a0
                    self.beam('buckle-tab',[r*sin(u),-r*cos(u),1.004],[(r+.011)*sin(u),-(r+.011)*cos(u),.924],.012,.029,hide,TAR)
                    self.ball('pin',[(r+.015)*sin(u),-(r+.015)*cos(u),.951],[.008]*3,gilt,9,GOLD)
            else:
                self.ball('knee',[side*.105,-.059,.51],[.081,.049,.087],steel,20,BRONZE)
        self.cut('helmet',[(1.644,.108,.128),(1.683,.114,.133),(1.754,.083,.101),(1.782,.006,.008)],metal,BRONZE,
             trim=(iron,.006,BRONZE))
        u,r=np.meshgrid(lin(0,2*pi,88),lin(.105,.181 if t else .213,10))
        self.grid('guard-brim',BRONZE,xyz(r*sin(u),-r*1.121*cos(u),1.652+(r-.105)*(.521*cos(2*u) if t else -.256)),u*.16,r,metal)
        for j in [-1,1]:
            self.cord('strap',[[j*.167,-.067,1.362],[j*.158,-.041,1.446],[j*.151,.041,1.446],[j*.143,.111,1.381],[j*.108,.174,1.278]],.022,hide,TAR)
        if t:
            self.ball('comb',[0,0,1.728],[.013,.128,.119],metal,36,BRONZE)
            for j in [-1,1]:
                self.ball('ear-plate',[.104*j,.011,1.568],[.016,.064,.094],metal,18,BRONZE)
        else:
            s=lin(0,1,25)
            for j in range(3):
                self.cord('plume',xyz(-.059-.139*s+.034*sin(4*s+j),.061+.141*s,1.708+.115*sin(2.868*s)+.049*s*j),.018,
                       [vermilion,ivory,ochre][j],FLAX)
    def create(self):
        self.head()
        actions=dict(faculty=self.scholar,friar=self.habit,pressman=lambda:self.labour(True),
           trader=lambda:self.civilian(False),matron=self.woman,field=lambda:self.labour(False),
           crown=self.ruler,clerk=lambda:self.civilian(True),guard=self.soldier)
        actions[self.role]()
        return self

if __name__=='__main__':
    (ROOT/'scenes').mkdir(exist_ok=True)
    for key in sys.argv[1:] or roles:
        for year in years:Suit(key,year).create().save(key+'-'+str(year))
