import os,sys,struct,zlib
from gi.repository import Gio,GLib
v=Gio.bus_get_sync(Gio.BusType.SESSION)
r,w=os.pipe(); l=Gio.UnixFDList.new(); n=l.append(w); os.close(w)
a,_=v.call_with_unix_fd_list_sync("org.kde.KWin","/org/kde/KWin/ScreenShot2","org.kde.KWin.ScreenShot2","CaptureActiveScreen",GLib.Variant("(a{sv}h)",({},n)),None,0,9000,l,None)
i=a.unpack()[0]; b=b""; del l
R=0 if i["format"] in (16,17,18) else 2; h,s,wd=i["height"],i["stride"],i["width"]
while len(b)<h*s:
    x=os.read(r,1<<20)
    if not x: break
    b+=x
raw=b"".join(b"\0"+bytes(c for p in range(0,wd*4,4) for c in (b[y*s+p+R],b[y*s+p+1],b[y*s+p+2-R])) for y in range(h))
def ch(t,d): return struct.pack(">I",len(d))+t+d+struct.pack(">I",zlib.crc32(t+d))
open(sys.argv[1],"wb").write(b"\x89PNG\r\n\x1a\n"+ch(b"IHDR",struct.pack(">IIBBBBB",wd,h,8,2,0,0,0))+ch(b"IDAT",zlib.compress(raw))+ch(b"IEND",b""))
print(wd,h)
