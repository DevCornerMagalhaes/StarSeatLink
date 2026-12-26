"""Read-only DirectInput 8 continuity check for the EVO R. Windows only."""
import ctypes as c
import time
import uuid
import sys

P = c.c_void_p
D = c.c_uint32
G = c.c_ubyte * 16
def guid(s):
    return G.from_buffer_copy(uuid.UUID(s).bytes_le)

class Instance(c.Structure):
    _fields_ = [('size',D),('instance',G),('product',G),('kind',D),('name',c.c_wchar*260),
                ('productName',c.c_wchar*260),('ff',G),('page',c.c_ushort),('usage',c.c_ushort)]

class Object(c.Structure):
    _fields_ = [('guid',P),('offset',D),('kind',D),('flags',D)]

class Format(c.Structure):
    _fields_ = [('size',D),('objSize',D),('flags',D),('dataSize',D),('count',D),('objects',P)]

def call(obj,index,types,*args):
    addr = c.cast(obj,c.POINTER(c.POINTER(P)))[0][index]
    result = c.WINFUNCTYPE(c.c_long,P,*types)(addr)(obj,*args)
    if result < 0:
        raise RuntimeError(f'DirectInput method {index} returned {result & 0xffffffff:08X}')
    return result

def devices(di):
    found = []
    @c.WINFUNCTYPE(c.c_int,c.POINTER(Instance),P)
    def collect(ptr,ctx):
        x = ptr.contents
        if bytes(x.product)[:4] == bytes.fromhex('1d230002'):
            found.append((bytes(x.instance),x.name))
        return 1
    call(di,4,[D,P,P,D],4,collect,None,1)
    return found

def monitor(seconds):
    di,dev = P(),P()
    module = c.windll.kernel32.GetModuleHandleW
    module.restype = P
    factory = c.windll.dinput8.DirectInput8Create
    factory.argtypes = [P,D,P,P,P]
    if factory(module(None),0x800,guid('bf798031-483a-4da2-aa99-5d64ed369700'),c.byref(di),None):
        raise RuntimeError('DirectInput8Create failed')
    try:
        baseline = devices(di)
        if len(baseline)!=1:
            raise RuntimeError(f'Expected one EVO R, found {len(baseline)}')
        key,name = baseline[0]
        print(name,uuid.UUID(bytes_le=key),flush=True)
        call(di,3,[P,P,P],G.from_buffer_copy(key),c.byref(dev),None)
        objects = (Object*128)(*(Object(None,i,12|(i<<8),0) for i in range(128)))
        fmt = Format(c.sizeof(Format),c.sizeof(Object),1,128,128,c.addressof(objects))
        call(dev,11,[P],c.byref(fmt))
        desktop = c.windll.user32.GetDesktopWindow
        desktop.restype = P
        call(dev,13,[P,D],desktop(),10)
        call(dev,7,[])
        buttons = (c.c_ubyte*128)()
        start = time.monotonic()
        previous = None
        count = 0
        while time.monotonic()-start < seconds:
            call(dev,25,[])
            call(dev,9,[D,P],128,buttons)
            current = [i+1 for i,b in enumerate(buttons) if b&128]
            if previous != current:
                print(round(time.monotonic()-start,3),'buttons',current,flush=True)
                previous = current
            if count%20==0 and devices(di)!=baseline:
                raise RuntimeError('DirectInput enumeration changed')
            count += 1
            time.sleep(.015)
        if devices(di)!=baseline:
            raise RuntimeError('DirectInput enumeration changed')
        print(count,'reads without reacquisition; instance stable',flush=True)
    finally:
        if dev:
            call(dev,8,[])
            call(dev,2,[])
        call(di,2,[])

if __name__ == '__main__':
    monitor(float(sys.argv[1]) if len(sys.argv)>1 else 15)
