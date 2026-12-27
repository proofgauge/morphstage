"""All dates are representative Western European design studies, in CE."""
from types import SimpleNamespace
from numpy import array as V
ink=V([.035,.034,.036])
oat=V([.85,.745,.563])
flax=V([.941,.895,.756])
madder=V([.467,.074,.042])
indigo=V([.056,.147,.216])
woad=V([.12,.224,.285])
yellow=V([.658,.409,.115])
umber=V([.211,.118,.071])
ash=V([.294,.25,.19])
bark=V([.119,.059,.033])
gold=V([.961,.568,.177])
slate=V([.236,.255,.25])
steel=V([.388,.39,.367])
styles={}
def register(name,year,role,base,**items):
    options=dict(role=role,year=year,base=base,mat='Wool',cap='',hood='',cape='',trim=ash,
                 length=1.,female=False,scale=1.,rope=False,poverty=False,apron=False,
                 pouch=False,staff=False,hoodcolor=base,band=True,scap=None,old=False,rich=False)
    styles[name]=SimpleNamespace(**(options|items))
for order,color,hood,scap,year in [
    ('black',ink,ink,ink*.73,940),('white',oat,oat,ash*.57,1160),
    ('grey',ash*.747,ash*.72,None,1250),('preacher',flax,ink,flax*.87,1340)]:
    for role in ('monk','nun'):
        for state in ('up','down'):
            woman=role=='nun'
            register(order+'_'+role+'_'+state,year,role,color,female=woman,
                     cap='veil' if woman else 'tonsure',hood=state,hoodcolor=hood,scap=scap,
                     cape='preach' if order=='preacher' else '',scale=.948 if woman else 1.,
                     rope=order=='grey',poverty=order=='grey')
register('clerk_0750',750,'clerk',ash*.42,cap='tonsure')
register('clerk_1380',1380,'clerk',ink,cap='cap',pouch=True)
for y,color in [(750,yellow),(1150,madder),(1425,indigo)]:
    register(f'bishop_{y:04}',y,'bishop',flax,mat='Flax',cape='mass',trim=color,
             cap='tonsure' if y<1050 else 'mitre',staff=True,band=False)
register('alb_1300',1300,'priest',flax,mat='Flax',cap='tonsure',trim=madder,rope=True)
for y in (1150,1350):
    late=y==1350
    def town(name,base,**items):register(name+'_'+str(y),y,name,base,**items)
    town('worker',madder*.88 if late else yellow*.8,length=.443 if late else .589,
         cap='coif' if late else '',trim=umber)
    town('spinner',indigo if late else madder,female=True,scale=.945,cap='veil' if late else 'coif',
         apron=True,length=.924 if late else .957,trim=oat)
    town('merchant',madder if late else indigo,cap='roll' if late else 'cap',pouch=True,
         length=.825 if late else .974,trim=yellow,rich=True)
    town('child',woad if late else yellow,scale=.682,cap='coif' if not late else '',
         hood='down' if late else '',hoodcolor=madder,length=.54 if late else .698)
    town('elder',umber if late else woad,old=True,staff=True,cap='roll' if late else 'cap',
         hood='down' if late else '',hoodcolor=slate,length=.889 if late else .965)
    town('beggar',ash*.8 if late else umber,poverty=True,length=.577 if late else .744,
         hood='up' if late else '',hoodcolor=umber,rope=True)
register('king_1220',1220,'king',indigo,rich=True,cape='royal',trim=madder,cap='crown')
register('queen_1330',1330,'queen',madder,rich=True,cape='royal',trim=indigo,cap='crown',female=True,scale=.957)
register('knight_1240',1240,'knight',steel,mat='Mail',cap='coif',length=.604,trim=indigo)
register('pilgrim_1350',1350,'pilgrim',woad,trim=umber,cape='rain',length=.691,cap='brim',staff=True,pouch=True)
