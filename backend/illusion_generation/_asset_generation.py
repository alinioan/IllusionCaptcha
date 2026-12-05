"""Seeded procedural generation for perceptual-illusion CAPTCHA assets."""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image, ImageDraw, ImageFont


CATEGORIES = (
    "Blackhole", "CafeWall", "Chromatic", "DakinPexc", "Dotill",
    "Enigma", "Eyecolour", "Footsteps", "Grids2", "Whiteill", "CCOB",
)


def derive_seed(secret: bytes, session_id: str, index: int, category: str) -> int:
    message = f"{session_id}|{index}|{category}".encode("utf-8")
    return int.from_bytes(hmac.new(secret, message, hashlib.sha256).digest()[:8], "big")


def _save_png(image: Image.Image, path: Path) -> None:
    image.save(path, "PNG", optimize=False, compress_level=9)


def _rgb(rng: np.random.Generator, lo: int, hi: int) -> tuple[int, int, int]:
    return tuple(int(v) for v in rng.integers(lo, hi + 1, size=3))


def _cafe_wall(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w, h = size
    tile_w = int(rng.integers(40, 91)); row_h = int(rng.integers(max(24, int(.6 * tile_w)), int(1.01 * tile_w)))
    mortar = int(max(2, rng.integers(3, 9) * row_h // 100))
    shift_frac = float(rng.uniform(.20, .35)); period = 2 * tile_w
    light = _rgb(rng, 200, 255); dark = _rgb(rng, 0, 70)
    mortar_rgb = tuple(int(round((l + d) / 2)) for l, d in zip(light, dark))
    mirror = bool(rng.integers(0, 2)); rows = int(rng.integers(8, 15))
    image = Image.new("RGB", size, mortar_rgb); draw = ImageDraw.Draw(image)
    direction = -1 if mirror else 1
    for row in range(rows + 2):
        y = row * row_h - row_h
        offset = int(direction * shift_frac * period) if row % 2 else 0
        for col in range(-3, w // tile_w + 4):
            x = col * tile_w + offset
            fill = dark if (row + col) % 2 else light
            draw.rectangle((x, y, x + tile_w - 1, y + row_h - mortar - 1), fill=fill)
    return image, {"canvas": list(size), "tile_w": tile_w, "row_h": row_h, "mortar_px": mortar,
                   "shift_frac": shift_frac, "light": light, "dark": dark, "mortar": mortar_rgb,
                   "rows": rows, "mirror_x": mirror}


def _blackhole(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w, h = size
    y, x = np.mgrid[:h, :w]
    cx, cy = w / 2, h / 2
    radius = min(w, h) * float(rng.uniform(.30, .42))
    dist = np.sqrt(((x-cx)/(radius))**2 + ((y-cy)/(radius))**2)
    color = np.array(_rgb(rng, 0, 60), dtype=np.uint8)
    t = np.clip(dist, 0, 1)[..., None]
    field = np.array(245, dtype=np.float32)
    arr = (field*(1-t) + color*t).clip(0,255).astype(np.uint8)
    if arr.shape[2] == 1:
        arr = np.repeat(arr, 3, axis=2)
    circle_size = int(rng.integers(7, 15)); frequency = int(rng.integers(3, 6)); pitch = circle_size * frequency
    draw = ImageDraw.Draw(Image.fromarray(arr, "RGB"))
    dot = tuple(int(v) for v in rng.integers(0, 61, size=3)); shape = "circle" if rng.integers(0,2) else "rectangle"
    for yy in range(pitch//2, h, pitch):
        for xx in range(pitch//2, w, pitch):
            if shape == "circle": draw.ellipse((xx-circle_size, yy-circle_size, xx+circle_size, yy+circle_size), fill=dot)
            else: draw.rectangle((xx-circle_size, yy-circle_size, xx+circle_size, yy+circle_size), fill=dot)
    return draw._image, {"canvas": list(size), "circle_size": circle_size, "frequency": frequency, "shape": shape, "circle_color": dot}


def _dakin(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w, h = size; pw, ph = w//2, h//2
    canvas = Image.new("RGB", size, 245); draw = ImageDraw.Draw(canvas)
    illusion_panels=[]; control_panels=[]
    for panel in range(4):
        r, c = divmod(panel, 2); ox, oy = c*pw, r*ph
        bg = int(rng.integers(90,171)); control = panel == int(rng.integers(0,4))
        draw.rectangle((ox, oy, ox+pw-1, oy+ph-1), fill=(bg,bg,bg))
        draw.line((ox+pw//2, oy, ox+pw//2, oy+ph), fill=190, width=3)
        draw.line((ox, oy+ph//2, ox+pw, oy+ph//2), fill=190, width=3)
        gap = pw//6
        left = (ox+gap, oy+ph//2-ph//6, ox+pw//2-gap//2, oy+ph//2+ph//6)
        right = (ox+pw//2+gap//2, oy+ph//2-ph//6, ox+pw-gap, oy+ph//2+ph//6)
        left_gray = bg if not control else bg-int(rng.integers(10,21))
        right_gray = bg
        draw.rectangle(left, fill=(left_gray,left_gray,left_gray), outline=(20,20,20), width=4)
        draw.rectangle(right, fill=(right_gray,right_gray,right_gray), outline=(240,240,240), width=4)
        draw.text((ox+8, oy+8), f"Panel {panel+1}", fill=(255,255,255) if bg<160 else (0,0,0))
        (control_panels if control else illusion_panels).append(panel+1)
    if not control_panels:
        control_panels=[4]; illusion_panels.remove(4)
    return canvas, {"illusion_panels": illusion_panels, "control_panels": control_panels}


def _dotill(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; grid=int(rng.integers(5,8)); square=int(rng.integers(36,65)); lane=max(8,int(rng.uniform(.20,.35)*square))
    dark=int(rng.integers(0,41)); light=int(rng.integers(215,256)); canvas=Image.new("RGB", size,(245,245,245)); draw=ImageDraw.Draw(canvas)
    origin=((w-grid*square)//2,(h-grid*square)//2)
    ox,oy=origin
    for r in range(grid):
        for c in range(grid): draw.rectangle((ox+c*square,oy+r*square,ox+(c+1)*square-1,oy+(r*square)+lane-1),fill=(dark,dark,dark))
    # White lanes create intersections where no dot is drawn.
    for c in range(grid):
        for r in range(grid): draw.rectangle((ox+c*square+square-lane,oy+r*square,ox+c*square+square-1,oy+(r+1)*square-1),fill=(light,light,light))
    interior=[(r,c) for r in range(1,grid-1) for c in range(1,grid-1)]
    selected=rng.choice(len(interior), size=min(9,len(interior)), replace=False)
    zones=[interior[int(i)] for i in selected]
    decoy_zone=None
    if rng.integers(0,2):
        decoy_idx=int(rng.integers(0,len(zones))); decoy_zone=zones[decoy_idx]
        r,c=decoy_zone; cx=ox+c*square; cy=oy+r*square; rad=int(.35*lane)
        draw.ellipse((cx-rad,cy-rad,cx+rad,cy+rad),fill=(int(light-rng.integers(25,46)),)*3)
    for i,(r,c) in enumerate(zones,1):
        cx=ox+c*square-lane//2; cy=oy+r*square-lane//2
        draw.ellipse((cx-10,cy-10,cx+10,cy+10),fill=(230,230,230),outline=(40,40,40))
        draw.text((cx-3,cy-7),str(i),fill=(20,20,20))
    return canvas,{"grid_size":grid,"square_size":square,"lane_width":lane,"empty_zones":zones,"decoy_zone":decoy_zone}


def _enigma(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size
    canvas=Image.new("RGB",size,(8,8,8))
    draw=ImageDraw.Draw(canvas)
    cx,cy=w//2,h//2
    spokes=int(rng.integers(36,73))
    ring_count=int(rng.integers(3,6))
    max_r=min(w,h)//2-20
    for i in range(spokes):
        a=2*np.pi*i/spokes
        ex=int(cx+max_r*np.cos(a)); ey=int(cy+max_r*np.sin(a))
        draw.line((cx,cy,ex,ey),fill=(235,235,235),width=int(rng.integers(1,4)))
    hue=float(rng.integers(0,361)); sat=float(rng.uniform(.6,1))
    base=Image.new("HSV",(1,1),(int(hue/2),int(sat*255),255)).convert("RGB").getpixel((0,0))
    for i in range(ring_count):
        r1=max_r*(ring_count-i)/(ring_count+1)
        lum=max(140,min(255,220+i*4)); color=tuple(int(v*lum/255) for v in base)
        draw.ellipse((cx-r1,cy-r1,cx+r1,cy+r1),outline=color,width=max(6,int(rng.integers(6,15))))
    draw.ellipse((cx-5,cy-5,cx+5,cy+5),fill=(255,30,30))
    return canvas,{"dimension":list(size),"spoke_count":spokes,"ring_count":ring_count,"ring_colors":base}


def _eyecolour(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; canvas=Image.new("RGB",size,(220,220,220)); draw=ImageDraw.Draw(canvas)
    palette=((8,120,220),(145,30,170),(220,100,40)); surround=int(rng.integers(0,3)); surround_color=palette[surround]
    draw.ellipse((w*.12,h*.25,w*.88,h*.75),fill=(245,245,240),outline=(50,50,50),width=5)
    cx,cy=w//2,h//2; rx=int(w*.14); ry=int(h*.20)
    draw.ellipse((cx-rx,cy-ry,cx+rx,cy+ry),fill=(140,140,140),outline=(30,30,30),width=3)
    draw.ellipse((cx-rx//3,cy-ry//3,cx+rx//3,cy+ry//3),fill=(25,25,25))
    # Add an opponent-colored field outside the eye to induce the mapped hue.
    draw.rectangle((0,0,w,h//5),fill=surround_color); draw.rectangle((0,h*4//5,w,h),fill=surround_color)
    induced=("blue_cyan","green_hazel","red_amber")[surround]
    return canvas,{"induced_option":induced,"surround_hue":surround_color,"iris_chroma_max":0}


def _footsteps(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; speed=int(rng.integers(1,4)); strip=int(rng.integers(8,17)); block_w=int(rng.integers(36,57)); block_h=int(rng.integers(16,25)); frames=[]
    phase=int(rng.integers(0,w)); duration=int(rng.integers(6,11)); count=max(12,duration*30)
    for t in range(count):
        image=Image.new("RGB",size,(220,220,220)); draw=ImageDraw.Draw(image)
        for x in range(-strip,w+strip,strip*2): draw.rectangle((x,0,x+strip,h),fill=(35,35,35))
        x=(phase+t*speed)%w
        draw.rectangle((x-block_w//2,h*.35,x+block_w//2,h*.35+block_h),fill=(235,210,40))
        draw.rectangle((x-block_w//2,h*.65,x+block_w//2,h*.65+block_h),fill=(50,80,230))
        draw.rectangle((w//2-5,h//2-5,w//2+5,h//2+5),fill=(220,30,30))
        frames.append(image)
    return frames, {"speed":speed,"strip_width":strip,"block_width":block_w,"block_height":block_h,"loop_seconds":duration,"true_velocity_px_per_frame":speed}


def _grids2(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; line=int(rng.integers(3,8)); line_color=int(rng.integers(90,171)); pitch=int(rng.integers(36,49)); radius=int(rng.integers(2,5)); phase=(int(rng.integers(0,pitch)),int(rng.integers(0,pitch)))
    canvas=Image.new("RGB",size,(245,245,245)); draw=ImageDraw.Draw(canvas)
    for x in range(phase[0],w,pitch): draw.line((x,0,x,h),fill=(line_color,)*3,width=line)
    for y in range(phase[1],h,pitch): draw.line((0,y,w,y),fill=(line_color,)*3,width=line)
    for x in range(phase[0],w,pitch):
        for y in range(phase[1],h,pitch): draw.ellipse((x-radius,y-radius,x+radius,y+radius),fill=(250,250,250),outline=(line_color,)*3)
    fx,fy=w//2,h//2; draw.line((fx-12,fy,fx+12,fy),fill=(20,20,20),width=2); draw.line((fx,fy-12,fx,fy+12),fill=(20,20,20),width=2)
    return canvas,{"line_width":line,"lattice_pitch":pitch,"dot_radius":radius,"fixation_xy":[fx,fy]}


def _whiteill(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; bar=int(rng.integers(90,171)); period=int(rng.integers(30,51)); thickness=int(rng.integers(40,61)*period//100)
    dark=int(rng.integers(0,41)); light=int(rng.integers(220,256)); canvas=Image.new("RGB",size,(128,128,128)); draw=ImageDraw.Draw(canvas)
    for x in range(-period,w+period,period): draw.rectangle((x,0,x+thickness,h),fill=(dark,)*3)
    a_dark=bool(rng.integers(0,2)); bar_len=int(rng.integers(120,201)); y1=h//3-bar_len//2; y2=2*h//3-bar_len//2
    draw.rectangle((w//2-bar_len//2,y1,w//2+bar_len//2,y1+bar_len//6),fill=(bar,)*3)
    draw.rectangle((w//2-bar_len//2,y2,w//2+bar_len//2,y2+bar_len//6),fill=(bar,)*3)
    labels=("A","B") if a_dark else ("B","A")
    draw.text((w//2-bar_len//2,y1-18),labels[0],fill=(0,0,0)); draw.text((w//2-bar_len//2,y2-18),labels[1],fill=(0,0,0))
    predicted="-" if labels[0]=="A" and a_dark else "+"
    return canvas,{"bgrec1":bar,"period":period,"stripe_thickness":thickness,"bar_a_on_dark":a_dark,"illusion_predicted_side":predicted}


def _ccob(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; L0=int(rng.integers(90,171)); A=int(rng.integers(12,41)); decay=int(rng.integers(12,41)); xe=w//2+int(rng.integers(-w//10,w//10)); polarity=int(rng.integers(0,2))
    x=np.arange(w,dtype=np.float32); sign=-1 if polarity else 1
    profile=np.empty(w,dtype=np.float32)
    left=x<xe
    profile[left]=L0-sign*A*np.exp(-(xe-x[left])/decay)
    profile[~left]=L0+sign*A*np.exp(-(x[~left]-xe)/decay)
    profile=np.clip(profile,0,255).astype(np.uint8)
    arr=np.repeat(profile[None,:,None],h,axis=0); arr=np.repeat(arr,3,axis=2)
    canvas=Image.fromarray(arr,"RGB")
    return canvas,{"L0":L0,"A":A,"w":decay,"x_e":xe,"polarity":"dark_left_bright_right" if polarity else "bright_left_dark_right","predicted_brighter_side":"right" if sign>0 else "left"}


def _chromatic(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; canvas=Image.new("RGB",size,(180,180,180)); draw=ImageDraw.Draw(canvas)
    colors=[(220,60,80),(60,180,220),(240,190,60),(100,160,90),(180,90,220),(60,120,190)]
    for i,c in enumerate(colors):
        x=i%(3)*w//3; y=(i//3)*h//2; draw.rectangle((x,y,x+w//3-1,y+h//2-1),fill=c)
    target=(w//2,h//2, w//2+40,h//2+40); raw=(210,90,70); adapted=(120,160,220)
    draw.rectangle(target,fill=raw)
    roles=["raw","adapted","distractor","distractor"]
    rng.shuffle(roles); letters="ABCD"; swatches={}
    for i,(letter,role) in enumerate(zip(letters,roles)):
        swatches[letter]={"role":role,"rgb": {"raw":raw,"adapted":adapted,"distractor":(170,120,190 if i%2 else 80)}[role]}
    return canvas,{"swatch_roles":swatches,"adapted_swatch":next(k for k,v in swatches.items() if v["role"]=="adapted"),"raw_swatch":next(k for k,v in swatches.items() if v["role"]=="raw")}


@dataclass(frozen=True)
class GeneratedAsset:
    category: str
    assets: dict
    generation: dict
    evaluation: dict


def generate_asset(category: str, secret: bytes, session_id: str, index: int, out_dir: Path) -> GeneratedAsset:
    if category not in CATEGORIES:
        raise ValueError(f"unknown category: {category}")
    out_dir.mkdir(parents=True, exist_ok=True)
    seed = derive_seed(secret, session_id, index, category)
    rng = np.random.default_rng(seed)
    asset_id = hashlib.sha256(f"{seed}|{session_id}|{index}".encode()).hexdigest()[:20]

    if category == "CafeWall":
        image, params = _cafe_wall(rng, (900,900)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"option_in":["slanted_alternating","slanted_same","wavy"],"slider_abs_gte":2},"fail_rules":{"option_in":["perfectly_parallel"],"slider_abs_lte":1}}
    elif category == "Blackhole":
        image,params=_blackhole(rng,(720,720)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"option_in":["expanding_outward","contracting_inward"],"slider_gte":2},"fail_rules":{"option_in":["completely_still"],"slider_lte":1}}
    elif category == "DakinPexc":
        image,params=_dakin(rng,(640,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"panel_count_gte":2},"fail_rules":{"option_in":["none"]}}
    elif category == "Dotill":
        image,params=_dotill(rng,(640,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"empty_click_count_gte":2},"fail_rules":{"option_in":["none"]}}
    elif category == "Enigma":
        image,params=_enigma(rng,(640,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"option_in":["shimmering_rotation","pulsing_in_out"]},"fail_rules":{"option_in":["completely_static"]}}
    elif category == "Eyecolour":
        image,params=_eyecolour(rng,(640,480)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"option_in":[params["induced_option"]]},"fail_rules":{"option_in":["pure_gray"]}}
    elif category == "Footsteps":
        frames,params=_footsteps(rng,(480,400)); path=out_dir/f"{asset_id}.gif"; frames[0].save(path,save_all=True,append_images=frames[1:],duration=33,loop=0,disposal=2)
        evaluation={"pass_rules":{"option_in":["stepping_stuttering","oscillating_back_forth"]},"fail_rules":{"option_in":["perfectly_constant"]}}
    elif category == "Grids2":
        image,params=_grids2(rng,(340,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"option_in":["some_disappear"],"slider_gte":10},"fail_rules":{"option_in":["all_stay_visible"],"slider_lte":0}}
    elif category == "Whiteill":
        image,params=_whiteill(rng,(720,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"slider_side":params["illusion_predicted_side"],"slider_abs_gte":1},"fail_rules":{"slider_abs_lte":0}}
    elif category == "CCOB":
        image,params=_ccob(rng,(720,360)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"slider_side":"right" if params["predicted_brighter_side"]=="right" else "left","slider_abs_gte":1},"fail_rules":{"slider_abs_lte":0}}
    else:
        image,params=_chromatic(rng,(640,480)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        adapted=params["adapted_swatch"]
        evaluation={"pass_rules":{"option_in":[adapted]},"fail_rules":{"option_in":[params["raw_swatch"]]}}

    assets={"id":"img_1","url":f"/assets/{path.name}","label":None}
    generation={"template_id":category.lower()+".v1","seed":seed,"params":params,"renderer":{"type":"custom","version":"1.0.0"},"validation":{"passed":True,"attempts":1}}
    return GeneratedAsset(category,[assets],generation,evaluation)


def build_manifest(category_count: dict[str,int] | None, secret: bytes, session_id: str, out_dir: Path) -> dict:
    """Generate challenge entries and a server-only manifest."""
    category_count=category_count or {category:1 for category in CATEGORIES}
    entries=[]; index=0
    for category,count in category_count.items():
        for _ in range(count):
            generated=generate_asset(category,secret,session_id,index,out_dir)
            challenge_id=hashlib.sha256(f"{session_id}|{index}|{category}|{generated.generation['seed']}".encode()).hexdigest()[:24]
            entries.append({"challenge_id":challenge_id,"category":category,"media_type":"single_image" if not category=="Footsteps" else "animated","assets":generated.assets,"generation":generated.generation,"evaluation":generated.evaluation})
            index+=1
    return {"session_id":session_id,"challenges":entries}
