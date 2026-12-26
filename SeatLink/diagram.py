"""Interactive, supersampled controller schematic. Coordinates are in display pixels."""
from functools import lru_cache
from weakref import WeakMethod
from math import sin,cos,pi
from PIL import Image, ImageDraw, ImageFont
from leds import LEFT,RIGHT,PALETTE,LAMPS

W,H,S = 480,480,3
INK='#0b1420'
EDGE='#536477'
WHITE='#e0eaf5'
MUTE='#95adc6'
CYAN='#60e2ef'

@lru_cache(None)
def font(size,bold):
    return ImageFont.truetype('segoeuib.ttf' if bold else 'segoeui.ttf',size*S)

class Art:
    def __init__(self,img):
        self.img=img
        self.d=ImageDraw.Draw(img)
    def box(self,x,y,w,h,r,fill,line=None,width=1):
        self.d.rounded_rectangle((x*S,y*S,(x+w)*S,(y+h)*S),r*S,fill,line,round(width*S))
    def text(self,x,y,t,size=12,color=WHITE,bold=True,anchor='mm'):
        self.d.text((x*S,y*S),t,font=font(size,bold),fill=color,anchor=anchor)
    def line(self,pts,fill=EDGE,width=1):
        self.d.line([round(v*S) for v in pts],fill,round(width*S),joint='curve')
    def poly(self,pts,fill,edge=None):
        self.d.polygon([round(v*S) for v in pts],fill,edge,width=S)
    def disc(self,x,y,r,color,line=None):
        self.d.ellipse(((x-r)*S,(y-r)*S,(x+r)*S,(y+r)*S),color,line,S)
    def screw(self,x,y):
        self.disc(x,y,3,'#0a1019','#4b5969')
        self.line([x-1,y+1,x+1,y-1],'#64778c')
    def hat(self,x,y,r,cross=False):
        self.disc(x,y,r+3,'#090e16','#475769')
        self.disc(x,y,r,'#334254','#738194')
        for k in range(16):
            a=pi*k/8
            self.line([x+cos(a)*(r-3),y+sin(a)*(r-3),x+cos(a)*r,y+sin(a)*r],'#101b27')
        self.disc(x,y,r-4,'#192431','#4b596a')
        if cross:
            for a in (0,pi/2):
                self.line([x-cos(a)*6,y-sin(a)*6,x+cos(a)*6,y+sin(a)*6],'#778594',3)
    def rocker(self,x,y):
        self.box(x-16,y,32,39,6,'#0c121d','#434f5d')
        self.box(x-13,y+3,26,33,4,'#8794a3')
        self.box(x-12,y+3,24,29,4,'#dce4ed')
        self.box(x-9,y+15,18,9,2,'#586473')
        self.line([x-9,y+17,x+9,y+17],'#84919f')
    def grip(self,left,extra):
        # Draw the grip in right-handed coordinates, mirrored for the left hand.
        def x(v): return 480-v if left else v
        def shell(points,fill,edge=None):
            self.poly([x(v) if j%2==0 else v for j,v in enumerate(points)],fill,edge)
        e=extra
        self.box(224,158+e,32,44,4,'#101821',EDGE)
        self.box(174,161+e,132,16,7,'#0b111a','#536174')
        self.box(180,158+e,120,13,6,'#384656','#657485')
        shell([193,92,203,119,207,155+e,219,163+e,274,162+e,283,148+e,270,122,272,87],
              '#243141','#607083')
        shell([207,107,218,132,224,154+e,251,155+e,243,136,252,115],'#121d29')
        if e:
            shell([204,132,197,143,201,164,209,171,212,215,203,229,203,256,225,258,220,222,219,162,214,142],'#263547','#516376')
            shell([268,128,262,161,268,202,276,222,282,244,290,245,284,220,277,198,272,158],'#364656','#516376')
            shell([206,219,255,227,261,257,208,256],'#1d2937','#586679')
            self.screw(217,246)
        for j in range(0,max(0,e-39),6):
            self.line([x(227),153+j,x(249),153+j],'#36485a',1.2)
        self.hat(x(213),132,10,True)
        self.screw(x(268),148+e)
        shell([173,64,185,44,202,37,276,37,298,48,309,78,296,102,275,105,261,119,223,121,188,111,174,91],
              '#2e3d4e','#758497')
        shell([179,67,193,47,227,43,263,46,280,43,299,62,300,83,279,97,253,113,222,115,190,104,180,88],
              '#172331','#465566')
        shell([222,59,253,59,261,73,250,83,238,79],'#3b4959','#566476')
        self.hat(x(206),76,15)
        self.hat(x(276),68,14,True)
        self.hat(x(255),99,13,True)
        self.disc(x(214),105,10,INK)
        self.disc(x(214),103,8,'#ae3542','#f17772')
        self.line([x(210),100,x(216),99],'#ff9388',1.5)
        self.screw(x(287),91)
    def base(self,y):
        self.box(124,y+54,232,11,5,'#060c13','#3b4859')
        self.poly([133,y+56,143,y+16,164,y,316,y,337,y+16,347,y+56,338,y+60,142,y+60],
                  '#233040','#66778a')
        self.line([143,y+22,337,y+22],'#101926',2)
        for j in range(3):
            x=193+j*47
            self.box(x-18,y+4,36,15,3,'#0d151e','#4d5f71')
            self.text(x,y+11,'F'+str(j+1),9,MUTE)
        for x in (179,240,301):
            self.box(x-15,y+27,30,29,5,INK,EDGE)
            self.box(x-11,y+29,22,23,4,'#425266')
            for k in range(5):
                self.line([x-10,y+31+k*4,x+10,y+31+k*4],'#15202b',2)
        self.box(222,y+34,36,11,3,'#85909c','#b8c2cb')
        self.screw(149,y+49)
        self.screw(331,y+49)

def layout(pid):
    left=pid=='0205'
    e=0 if left else 110
    y=188+e
    # x, y, clickable label center, label
    points={10:(240,49,84 if left else 396,61,'RGB oval'),
            11:(292 if left else 188,54,396 if left else 84,109,'Grip dot'),
            LEFT:(160,y+15,75,y+15,'Base red'),RIGHT:(320,y+15,405,y+15,'Base blue')}
    if left:
        points.update({12:(148,298,122,298,'A1'),13:(148,330,122,330,'A2'),
                       14:(201,356,201,378,'B1'),15:(244,356,244,378,'B2'),16:(287,356,287,378,'B3'),
                       17:(338,382,338,382,''),18:(354,362,354,362,''),19:(370,382,370,382,'')})
    return points

@lru_cache(2)
def background(pid):
    left=pid=='0205'
    img=Image.new('RGB',(W*S,H*S),INK)
    a=Art(img)
    a.box(0,0,W-1,H-1,10,'#101c2a','#354759')
    for x in range(16,W,16):
        for y in range(34,264 if left else 406,16):
            a.disc(x,y,.65,'#273746')
    a.text(19,18,'GLADIATOR  EVO',12,WHITE,True,'lm')
    a.text(460,18,'LEFT   /   0205' if left else 'RIGHT   /   0200',11,MUTE,True,'rm')
    e=0 if left else 110
    a.grip(left,e)
    a.base(188+e)
    if left:
        a.text(39,283,'GNX',11,MUTE)
        a.text(39,298,'SEM',12,WHITE)
        a.line([21,313,57,313],EDGE)
        a.box(71,270,338,163,10,'#1b2633','#647588')
        a.box(81,273,318,125,6,'#283443','#425263')
        a.box(80,399,320,31,5,'#17212d','#3a4b5d')
        for x in (91,389):
            for y in (282,420): a.screw(x,y)
        for y in (298,330):
            a.box(106,y-12,32,24,4,'#111c28','#536374')
        a.line([101,314,144,314],INK,3)
        for x in (162,239):
            a.box(x,280,74,64,4,'#131d2a','#526173')
        for x,tx,t in ((215,180,'SW1'),(259,295,'SW2')):
            a.rocker(x,293)
            a.text(tx,312,t,10,MUTE)
        a.box(99,348,79,45,4,'#131e2c','#516173')
        a.text(120,370,'START',9,MUTE)
        a.disc(156,371,16,'#08111a',EDGE)
        a.disc(156,371,12,'#b53132','#ff7964')
        a.line([151,364,161,364],'#ee6559',2)
        for x in (201,244,287):
            a.box(x-19,348,38,45,4,'#0f1824','#4c5a6b')
            a.box(x-15,366,30,23,3,'#314050','#68788a')
        a.box(320,280,68,124,5,'#101b28','#536272')
        a.box(348,288,12,49,2,INK,EDGE)
        a.box(315,297,78,29,6,'#465664','#8594a2')
        for j in range(5):
            a.line([319,302+j*5,389,302+j*5],'#192636',2)
        a.box(346,294,16,35,4,'#354453','#627587')
        a.text(354,344,'FLAPS',10,WHITE)
        a.text(354,397,'GEAR',9,MUTE)
        a.text(124,415,'MODE',10,MUTE)
        a.disc(168,418,18,'#b6c4d2',WHITE)
        a.line([159,411,177,424],WHITE,6)
        a.box(230,403,38,23,4,'#354453',EDGE)
        a.text(249,414,'C1',11)
        a.text(303,414,'UP / DN',9,MUTE)
        a.box(340,405,28,30,4,INK,EDGE)
        a.box(335,416,38,23,5,'#394958','#6b8096')
        a.line([342,423,366,423],'#64788a',2)
    else:
        a.text(240,408,'Select a light or its label to edit its rule',13,MUTE,False)
    return img


def render(pid,selected,phase,hover=None,assigned=None):
    img=background(pid).copy()
    a=Art(img)
    for i,(x,y,u,v,label) in layout(pid).items():
        focus=i==selected
        over=i==hover
        accent=CYAN if focus else WHITE if over else '#657f99'
        if i<=11:
            side=1 if u>x else -1
            bend=x+side*32
            end=u-side*52
            path=[x,y,bend,y,end-side*14,v,end,v]
            if i==11:
                path=[x,y,x+side*17,y,x+side*40,v,end,v]
            if i<0:
                path=[x,y,end,v]
            a.line(path,accent,1.6 if focus else 1)
            a.box(u-52,v-16,104,32,8,'#163d4b' if focus else '#17293a',accent)
        a.text(u,v,label,13 if i<=11 else 12,CYAN if focus else WHITE)
        color=phase.get(i,'Off')
        tint=PALETTE[color] if color!='Off' else '#192533'
        ring=accent if focus or over else {LEFT:'#e45b65',RIGHT:'#589bfa'}.get(i,'#cb9d51' if i in phase else '#7b90a7')
        w,h=(20,6) if i==10 else (6,6) if i<=11 else (4,8) if i<14 else (9,4) if i<17 else (6,6)
        if focus or over:
            a.box(x-w-6,y-h-6,2*w+12,2*h+12,h+6,'#0a2330',accent,1.6)
        a.box(x-w-2,y-h-2,2*w+4,2*h+4,h+2,'#050b11',ring,1.6)
        a.box(x-w+1,y-h+1,w*2-2,h*2-2,h-1,tint)
        if color!='Off' and w>4:
            a.line([x-w+4,y-h+3,x+w-4,y-h+3],'#e1f6ff')
    a.line([17,445,463,445],'#324356')
    a.text(18,462,'SELECTED',10,CYAN,True,'lm')
    a.text(88,462,LAMPS[selected],13,WHITE,True,'lm')
    a.text(460,462,('Assigned' if selected in (phase if assigned is None else assigned) else 'Unassigned') if not hover else LAMPS[hover],12,MUTE,False,'rm')
    return img.resize((W,H),Image.Resampling.LANCZOS)

def hit(pid,x,y):
    if pid=='0205' and 323<=x<=385 and 351<=y<=395:
        points=layout(pid)
        return min((17,18,19),key=lambda i:(points[i][0]-x)**2+(points[i][1]-y)**2)
    for i,(px,py,u,v,_) in layout(pid).items():
        if abs(px-x)<=(25 if i==10 else 17) and abs(py-y)<=17:
            return i
        if abs(u-x)<=(53 if i<=11 else 17) and abs(v-y)<=16:
            return i
    return None

class Diagram:
    def __init__(self,canvas,choose):
        self.canvas=canvas
        self.choose=WeakMethod(choose)
        self.item=canvas.create_image(0,0,anchor='nw')
        self.hover=None
        self.args=None
        canvas.bind('<Motion>',self.motion)
        canvas.bind('<Leave>',lambda _:self.motion(None))
        canvas.bind('<Button-1>',self.click)

    def motion(self,event):
        if not self.args:
            return
        i=hit(self.args[0],event.x,event.y) if event else None
        if self.hover!=i:
            self.hover=i
            self.canvas.config(cursor='hand2' if i is not None else '')
            self.update(*self.args)

    def click(self,event):
        if self.args:
            i=hit(self.args[0],event.x,event.y)
            if i is not None:
                callback=self.choose()
                if callback:
                    callback(i)

    def update(self,pid,selected,phase,assigned):
        if self.args and self.args[0]!=pid:
            self.hover=None
            self.canvas.config(cursor='')
        self.args=pid,selected,phase,assigned
        from PIL import ImageTk  # Classic window only, so the exe does not carry Tkinter.
        self.photo=ImageTk.PhotoImage(render(pid,selected,phase,self.hover,assigned),master=self.canvas)
        self.canvas.itemconfigure(self.item,image=self.photo)
