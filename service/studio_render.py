"""Renderer determinístico: mesma composição para prévia, PNG e sobreposição MP4."""
import math,subprocess
from concurrent.futures import ThreadPoolExecutor
from media_render import team_badge
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont,ImageOps,ImageFilter
from media_render import FORMATS,FONT_DIR,color
FONTS={'sans':FONT_DIR/'DejaVuSans.ttf','bold':FONT_DIR/'DejaVuSans-Bold.ttf','serif':Path(__file__).with_name('studio_fonts')/'DejaVuSerif.ttf','mono':Path(__file__).with_name('studio_fonts')/'DejaVuSansMono.ttf'}
def resource(assets,id):return assets[id] if isinstance(assets,dict) else assets/id
def compose(document,index,assets,preview=False,transparent=False):
 scene=document.scenes[index];W,H=FORMATS[document.format];scale=.45 if preview else 1;W=int(W*scale);H=int(H*scale)
 badge_ids={l.team_id for l in scene.layers if l.kind=='badge' and l.team_id}
 cache=assets.get('__cache__') if isinstance(assets,dict) else None
 badges={}
 if cache and badge_ids:
  with ThreadPoolExecutor(max_workers=4) as pool:badges=dict(zip(badge_ids,pool.map(lambda id:team_badge(id,cache),badge_ids)))
 im=Image.new('RGBA',(W,H),(0,0,0,0) if transparent else scene.background)
 if not transparent:
  d=ImageDraw.Draw(im);base=color(scene.background);accent=color(scene.accent)
  for y in range(H):
   t=y/H;d.line((0,y,W,y),fill=tuple(int(b*.85+a*.15*(1-t)) for b,a in zip(base,accent))+(255,))
  if scene.style=='arena':
   glow=Image.new('RGBA',(W,H));g=ImageDraw.Draw(glow)
   for x in (-W*.1,W*.9):g.ellipse((x-70,-H*.1,x+W*.3,H*.7),fill=(*accent,100))
   im=Image.alpha_composite(im,glow.filter(ImageFilter.GaussianBlur(55*scale)))
   d=ImageDraw.Draw(im)
   for x in range(-W,W*2,max(1,int(140*scale))):d.line((x,H,x+W,H*.3),fill=(*accent,25),width=max(1,int(2*scale)))
  elif scene.style=='fight':
   d.polygon([(0,0),(W*.65,0),(W*.1,H),(0,H)],fill=(*accent,85))
   for y in range(0,H,max(1,int(80*scale))):d.line((0,y,W,y+W*.4),fill=(*accent,30),width=2)
  elif scene.style=='cinema':
   d.rectangle((W*.05,H*.05,W*.95,H*.95),outline=(*accent,140),width=max(1,int(3*scale)))
  if scene.background_asset:
   with Image.open(resource(assets,scene.background_asset)) as source:im=Image.alpha_composite(im,ImageOps.fit(source.convert('RGBA'),(W,H)))
 for layer in scene.layers:
  x=int(layer.x*W/100);y=int(layer.y*H/100);w=max(1,int(layer.w*W/100));h=max(1,int(layer.h*H/100))
  tile=Image.new('RGBA',(w,h));draw=ImageDraw.Draw(tile)
  if layer.kind=='box':draw.rounded_rectangle((0,0,w-1,h-1),radius=int(18*scale),fill=layer.color)
  elif layer.kind=='badge':
   badge=badges.get(layer.team_id)
   if badge is not None:
    badge=badge.copy();badge.thumbnail((w,h));tile.alpha_composite(badge,((w-badge.width)//2,(h-badge.height)//2))
   else:
    draw.rounded_rectangle((1,1,w-2,h-2),radius=max(1,min(w,h)//5),outline='#9aabc2',width=max(1,int(2*scale)))
    font=ImageFont.truetype(str(FONTS['sans']),max(8,int(17*scale)));draw.text((w//2,h//2),'Escudo',font=font,fill='#62748e',anchor='mm')
  elif layer.kind=='image' and layer.asset:
   with Image.open(resource(assets,layer.asset)) as source:
    image=source.convert('RGBA')
    if layer.fit=='cover':image=ImageOps.fit(image,(w,h))
    else:image.thumbnail((w,h))
    tile.alpha_composite(image,((w-image.width)//2,(h-image.height)//2))
  elif layer.kind=='text':
   size=max(8,int(layer.size*scale));font=ImageFont.truetype(str(FONTS[layer.font]),size)
   # Ajuste e quebra de texto preservam os limites escolhidos no editor.
   lines=[]
   for paragraph in layer.text.split('\n'):
    line=''
    for word in paragraph.split(' '):
     candidate=(line+' '+word).strip()
     if draw.textlength(candidate,font=font)>w and line:lines.append(line);line=word
     else:line=candidate
    lines.append(line)
   line_h=int(size*1.2)
   for n,line in enumerate(lines):
    if n*line_h+size>h:break
    while draw.textlength(line,font=font)>w and len(line)>1:line=line[:-2]+'…'
    tx=0 if layer.align=='left' else w/2 if layer.align=='center' else w
    draw.text((tx,n*line_h),line,font=font,fill=layer.color,anchor={'left':'lt','center':'mt','right':'rt'}[layer.align])
  if layer.opacity<1:tile.putalpha(tile.getchannel('A').point(lambda a:int(a*layer.opacity)))
  im.alpha_composite(tile,(x,y))
 if document.logo:
  with Image.open(resource(assets,document.logo)) as logo:
   logo=logo.convert('RGBA');logo.thumbnail((int(W*.18),int(H*.08)));im.alpha_composite(logo,(int(W*.77),int(H*.035)))
 return im

def render(document,out,assets,progress=lambda n:None):
 from studio import Document
 import imageio_ffmpeg
 doc=Document.model_validate(document)
 if doc.intro and doc.video:
  from studio import Scene
  doc.scenes.insert(0,Scene(clip=doc.intro,duration=doc.intro_duration,style='minimal',layers=[]))
 out.mkdir(parents=True,exist_ok=True);exe=imageio_ffmpeg.get_ffmpeg_exe();W,H=FORMATS[doc.format];files=[];segments=[]
 def run(args):subprocess.run([exe,'-nostdin','-y','-v','error','-threads','2','-filter_threads','1','-filter_complex_threads','1']+args,check=True,timeout=240,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 for i,scene in enumerate(doc.scenes):
  name=f'banner-{i+1:03d}.png';compose(doc,i,assets).convert('RGB').save(out/name,'PNG');files.append(name);progress(i+1)
  if not doc.video:continue
  segment=out/f'segment-{i:03d}.mp4';segments.append(segment)
  fade=f',fade=t=in:st=0:d=0.25,fade=t=out:st={scene.duration-.25}:d=0.25' if scene.transition=='fade' else ''
  if scene.clip:
   overlay=out/f'overlay-{i}.png';compose(doc,i,assets,transparent=True).save(overlay)
   graph=f'[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1,fps=25[bg];[bg][1:v]overlay=0:0:shortest=1{fade},format=yuv420p[v]'
   args=['-stream_loop','-1','-ss',str(scene.clip_start),'-i',str(resource(assets,scene.clip)),'-loop','1','-i',str(overlay),'-filter_complex',graph,'-map','[v]']
  else:
   args=['-loop','1','-i',str(out/name),'-vf',f'fps=25,setsar=1{fade},format=yuv420p']
  run(args+['-t',str(scene.duration),'-an','-c:v','libx264','-preset','veryfast','-crf','23','-threads','2',str(segment)])
  if scene.clip:overlay.unlink()
  progress(len(doc.scenes)+i+1)
 if doc.video:
  concat=out/'concat.txt';concat.write_text(''.join(f"file '{p.name}'\n" for p in segments));video=out/'video-01.mp4'
  if doc.audio:
   run(['-f','concat','-safe','1','-i',str(concat),'-stream_loop','-1','-i',str(resource(assets,doc.audio)),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-af',f'volume={doc.volume}','-t',str(sum(s.duration for s in doc.scenes)),'-movflags','+faststart',str(video)])
  else:run(['-f','concat','-safe','1','-i',str(concat),'-c','copy','-movflags','+faststart',str(video)])
  files.append(video.name);concat.unlink()
  for p in segments:p.unlink()
 return files
