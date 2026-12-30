"""Додає роботу до портфоліо (зміни лише локальні, публікує git push після підтвердження).

Відео: python3 tools/add.py video <файл> <назва-латиницею> --title "…" --text "…" --note "…" [--sound] [--cover секунда]
Фото:  python3 tools/add.py photo <файл> <назва-латиницею> --alt "…"
"""
import argparse,json,pathlib,re,subprocess
from PIL import Image,ImageCms,ImageOps
import io
root=pathlib.Path(__file__).resolve().parent.parent;page=root/'index.html'
a=argparse.ArgumentParser();a.add_argument('kind',choices=['video','photo']);a.add_argument('file');a.add_argument('name')
for k in('title','text','note','alt'):a.add_argument('--'+k,default='')
a.add_argument('--sound',action='store_true');a.add_argument('--cover',type=float,default=1);a=a.parse_args()
if not re.fullmatch(r'[a-z][a-z0-9-]{1,30}',a.name):raise SystemExit('Назва файлу: малі латинські літери, цифри, дефіс')
if any((root/f'{a.name}.{e}').exists() for e in('jpg','mp4')):raise SystemExit('Така назва вже є: оберіть іншу')
t=page.read_text();clean=lambda s:s.replace("'",'’').replace('"','”').replace('\\','').replace('<','').replace('>','').replace('`','').replace('$','')
def jpg(im,dst):
    icc=im.info.get('icc_profile');im=ImageOps.exif_transpose(im)
    if icc:
        try:im=ImageCms.profileToProfile(im,ImageCms.ImageCmsProfile(io.BytesIO(icc)),ImageCms.createProfile('sRGB'),outputMode='RGB')
        except ImageCms.PyCMSError:pass
    im=im.convert('RGB');im.thumbnail((2000,2000),Image.LANCZOS);im.info.clear()
    im.save(dst,quality=92,optimize=True,progressive=True)      # без геолокації та інших метаданих
if a.kind=='photo':
    if not a.alt:raise SystemExit('Потрібен --alt: що на фото')
    mark='</button>\n</div></div></section>\n\n<section class="svc">';assert t.count(mark)==1
    jpg(Image.open(a.file),root/f'{a.name}.jpg')
    new=f'</button>\n<button data-pic="{a.name}"><img loading="lazy" src="{a.name}.jpg" alt="{clean(a.alt)}">'
    t=t.replace(mark,new+mark)
else:
    if not(a.title and a.text and a.note):raise SystemExit('Потрібні --title, --text, --note')
    q=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',a.file]))
    v=next(s for s in q['streams'] if s['codec_type']=='video');au=any(s['codec_type']=='audio' for s in q['streams'])
    rate=float(q['format']['size'])*8/float(q['format']['duration']);side=min(v['width'],v['height'])
    same=v['codec_name']=='h264' and v.get('pix_fmt')=='yuv420p' and rate<8e6 and side<=1080
    enc=['-c:v','copy'] if same else ['-c:v','libx264','-preset','slow','-crf','19','-maxrate','8M','-bufsize','16M','-pix_fmt','yuv420p','-vf',"scale='if(gt(iw,ih),-2,min(1080,iw))':'if(gt(iw,ih),min(1080,ih),-2)':flags=lanczos"]
    snd=['-map','0:a:0','-c:a','aac','-b:a','192k'] if a.sound and au else ['-an']
    out=root/f'{a.name}.mp4'
    subprocess.run(['ffmpeg','-v','error','-n','-i',a.file,'-map','0:v:0',*snd,*enc,'-map_metadata','-1','-movflags','+faststart',out],check=True)
    png=subprocess.check_output(['ffmpeg','-v','error','-ss',str(a.cover),'-i',out,'-frames:v','1','-f','image2pipe','-c:v','png','-'])
    im=Image.open(io.BytesIO(png));im.thumbnail((1280,1280));im.convert('RGB').save(root/f'{a.name}.jpg',quality=88,optimize=True)
    n=len(re.findall(r'^\{v:',t,re.M));c=['ice','deep',''][n%3];mark='}\n];';assert t.count(mark)==1
    new="},\n{v:'%s',t:'%s',c:'%s',%sd:'%s',k:'%s'"%(a.name,clean(a.title),c,'s:1,' if a.sound and au else '',clean(a.text),clean(a.note))
    t=t.replace(mark,new+mark);print('відео:','без перекодування' if same else 'стиснуто для вебу',round(out.stat().st_size/1e6,1),'МБ')
page.write_text(t);print('Додано локально:',a.name)
