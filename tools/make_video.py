"""Usage: python3 tools/make_video.py jobs.json out.mp4
Needs: pip install --break-system-packages "piper-tts>=1.5" pillow numpy ; ffmpeg ; Poppins font.
jobs.json: {"date_hi": "31 दिसंबर 2026", "jobs": [{"title","company","area","pay","pay_label"(optional),"exp_hi","skills","say_hi"}]}
Writes out.mp4 and out.mp4.sheet.png, then checks the file. Exit code 0 and "ALL CHECKS PASSED" means it is safe to upload.
Voice: Piper hi_IN rohan, from IIT Madras Indic TTS. COPYRIGHT 2016 TTS Consortium, TDIL, Meity, represented by Hema A Murthy & S Umesh, IIT Madras.
"""
import re
import json,os,subprocess,sys,tempfile,urllib.request,wave
from PIL import Image,ImageDraw,ImageFont
D=json.load(open(sys.argv[1])); OUT=os.path.abspath(sys.argv[2])
C=os.path.expanduser("~/.cache/jobvoice");os.makedirs(C,exist_ok=True)
U="https://huggingface.co/rhasspy/piper-voices/resolve/main/hi/hi_IN/rohan/medium/hi_IN-rohan-medium.onnx"
for e in ("",".json"):
    if not os.path.exists(f"{C}/r.onnx{e}"):urllib.request.urlretrieve(U+e,f"{C}/tmp");os.replace(f"{C}/tmp",f"{C}/r.onnx{e}")
os.chdir(tempfile.mkdtemp())
import numpy as np
def say(t):
    subprocess.run([sys.executable,"-m","piper","-m",f"{C}/r.onnx","--noise-scale","0.5","--noise-w-scale","0.333","--sentence-silence","0.25","-f","t.wav"],input=t.encode(),check=True,stderr=subprocess.DEVNULL)
    w=wave.open("t.wav");return np.frombuffer(w.readframes(w.getnframes()),"<i2").astype(np.float32)/32768,w.getframerate()
P="/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
W,H,BG,Y,WH,S=1080,1920,(20,58,120),(255,200,60),(255,255,255),(190,208,232)
f=lambda s:ImageFont.truetype(P,s)
def block(d,t,y,s,col,gap=1.35):
    c="";L=[]
    for x in t.split():
        n=(c+" "+x).strip()
        if d.textlength(n,font=f(s))<=880:c=n
        else:L.append(c);c=x
    for l in L+[c]:d.text((90,y),l,font=f(s),fill=col);y+=int(s*gap)
    return y
def base():
    im=Image.new("RGB",(W,H),BG);d=ImageDraw.Draw(im);d.rectangle((0,0,W,18),fill=Y)
    d.text((90,150),"हैदराबाद में अकाउंटेंट जॉब्स",font=f(46),fill=S);d.rectangle((0,1690,W,H),fill=Y);d.text((W//2,1790),"hydjobsearch.com",font=f(64),fill=BG,anchor="mm");return im,d
J=D["jobs"];n=len(J);sl=[]
im,d=base();y=block(d,f"{n} अकाउंटेंट जॉब्स",480,120,WH);y=block(d,"हैदराबाद और सिकंदराबाद",y+30,66,Y);block(d,D["date_hi"],y+30,60,S)
sl.append((im,f"हैदराबाद में {n} नई अकाउंटेंट जॉब्स। {D['date_hi']}।"))
for i,j in enumerate(J,1):
    im,d=base();d.text((90,320),f"जॉब {i} / {n}",font=f(64),fill=Y)
    y=block(d,j["title"],440,104,WH,1.2);y=block(d,j["company"]+", "+j["area"],y+15,54,S)
    d.rounded_rectangle((70,y+50,1010,y+300),30,fill=Y);d.text((110,y+75),j.get("pay_label","सैलरी हर महीने"),font=f(40),fill=BG);d.text((110,y+155),j["pay"],font=f(82),fill=BG)
    y+=360;d.text((90,y),"अनुभव",font=f(48),fill=Y);y=block(d,j["exp_hi"],y+72,62,WH)
    d.text((90,y+40),"स्किल्स",font=f(48),fill=Y);y=block(d,j["skills"],y+112,62,WH)
    assert y<1680,("text too long",i);sl.append((im,j["say_hi"]))
im,d=base();y=block(d,"लिंक डिस्क्रिप्शन में हैं",450,104,WH);y=block(d,"अप्लाई करने से पहले देखें कि जॉब खुली है। नौकरी के लिए कभी पैसे न दें।",y+40,58,Y);block(d,"चैनल को सब्सक्राइब करें",y+50,58,S)
sl.append((im,"सभी लिंक डिस्क्रिप्शन में हैं। नौकरी के लिए कभी किसी को पैसे न दें। नई जॉब्स के लिए चैनल को सब्सक्राइब करें।"))
a=[];fl="";au=[];tot=0;sr=22050
for k,(im,t) in enumerate(sl):
    x,sr=say(t)
    fr=int((len(x)/sr+.8)*30)+1;T=fr/30;b=np.zeros(int(T*sr),np.float32);o=int(.3*sr);b[o:o+len(x)]=x;au.append(b);tot+=T
    im.save(f"h{k}.png");a+=["-loop","1","-framerate","30","-t",f"{T:.4f}","-i",f"h{k}.png"]
    fl+=f"[{k}:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1[v{k}];"
b=np.concatenate(au);b=b/max(1e-6,abs(b).max())*.9
w=wave.open("a.wav","wb");w.setnchannels(1);w.setsampwidth(2);w.setframerate(sr);w.writeframes((b*32767).astype("<i2").tobytes());w.close()
m=len(sl);fl+="".join(f"[v{k}]" for k in range(m))+f"concat=n={m}:v=1[v]"
subprocess.run(["ffmpeg","-y","-loglevel","error",*a,"-i","a.wav","-filter_complex",fl,"-map","[v]","-map",f"{m}:a","-c:v","libx264","-crf","20","-pix_fmt","yuv420p","-profile:v","high","-level","4.0","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-ac","2","-c:a","aac","-ar","44100","-movflags","+faststart",OUT],check=True)
s=Image.new("RGB",(m*270,480))
for k,(im,_) in enumerate(sl):s.paste(im.resize((270,480)),(k*270,0))
s.save(OUT+".sheet.png");print("seconds",round(tot))
def ff(*x):
    r=subprocess.run(["ffmpeg","-hide_banner",*x],capture_output=True);return r.returncode,r.stdout,r.stderr.decode(errors="ignore")
c,_,e=ff("-v","error","-i",OUT,"-f","null","-");assert c==0 and not e.strip(),"decode errors: "+e
_,o,_=ff("-v","error","-i",OUT,"-frames:v","1","-vf","scale=270:480","-f","rawvideo","-pix_fmt","rgb24","-")
v=np.frombuffer(o,np.uint8).astype(int);r=np.array(sl[0][0].resize((270,480))).astype(int).ravel()
assert v.size==r.size and abs(v-r).mean()<12,"first frame does not show the intro picture"
_,_,e=ff("-i",OUT,"-vf","blackdetect=d=0.03","-an","-f","null","-");assert "black_start" not in e,"black screen found"
_,_,e=ff("-i",OUT,"-af","volumedetect","-vn","-f","null","-");assert float(re.search(r"mean_volume: (-?[0-9.]+)",e)[1])>-35,"sound is too quiet"
assert tot<175 and os.path.getsize(OUT)<95e6,"video too long or too large"
print("ALL CHECKS PASSED")
