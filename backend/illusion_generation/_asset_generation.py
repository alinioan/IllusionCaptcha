"""Seeded procedural generation for perceptual-illusion CAPTCHA assets."""

from __future__ import annotations

import hashlib
import hmac
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Iterator

import numpy as np
from PIL import Image, ImageDraw, ImageFont

if __package__:
    from ._chromatic_swatches import build_swatches, draw_swatches
else:
    from _chromatic_swatches import build_swatches, draw_swatches


CATEGORIES = (
    "Blackhole", "CafeWall", "Chromatic", "DakinPexc", "Dotill",
    "Enigma", "Footsteps", "Grids2", "Whiteill", "CCOB", "KineticCamouflage",
)
SOURCE_RENDERED = ("CCOB", "KineticCamouflage")
DELEGATED_CATEGORIES = (*SOURCE_RENDERED, "Blackhole", "CafeWall", "DakinPexc", "Enigma", "Footsteps")


def derive_seed(secret: bytes, session_id: str, index: int, category: str) -> int:
    message = f"{session_id}|{index}|{category}".encode("utf-8")
    return int.from_bytes(hmac.new(secret, message, hashlib.sha256).digest()[:8], "big")


def _save_png(image: Image.Image, path: Path) -> None:
    image.save(path, "PNG", optimize=False, compress_level=9)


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


def _chromatic(rng: np.random.Generator, size: tuple[int, int]) -> tuple[Image.Image, dict]:
    w,h=size; canvas=Image.new("RGB",size,(180,180,180)); draw=ImageDraw.Draw(canvas)
    colors=[(220,60,80),(60,180,220),(240,190,60),(100,160,90),(180,90,220),(60,120,190)]
    for i,c in enumerate(colors):
        x=i%(3)*w//3; y=(i//3)*h//2; draw.rectangle((x,y,x+w//3-1,y+h//2-1),fill=c)
    draw.rectangle((w // 2, h // 2, w // 2 + 40, h // 2 + 40), fill=(210, 90, 70))
    swatches = build_swatches(canvas, rng)
    params = {
        "swatch_roles": swatches,
        "adapted_swatch": next(letter for letter, swatch in swatches.items() if swatch["role"] == "adapted"),
        "raw_swatch": next(letter for letter, swatch in swatches.items() if swatch["role"] == "raw"),
    }
    return draw_swatches(canvas, swatches), params


def _source_generator():
    if __package__:
        from . import _sorceress_asset_generation
    else:
        import _sorceress_asset_generation
    return _sorceress_asset_generation


@dataclass(frozen=True)
class GeneratedAsset:
    category: str
    assets: dict
    generation: dict
    evaluation: dict
    presentation: dict = field(default_factory=dict)


def generate_asset(category: str, secret: bytes, session_id: str, index: int, out_dir: Path,
                   source_dir: str | Path | None = None, *,
                   source_choices: Iterator[tuple[Path, dict]] | None = None) -> GeneratedAsset:
    if category not in CATEGORIES:
        raise ValueError(f"unknown category: {category}")
    out_dir.mkdir(parents=True, exist_ok=True)
    seed = derive_seed(secret, session_id, index, category)
    if category in DELEGATED_CATEGORIES:
        generated = _source_generator().generate_asset(category, secret, session_id, index, out_dir,
                                                        source_dir, source_choices=source_choices)
        renderer = generated.generation.get("renderer") or generated.generation["sorceress"]
        metadata = {**generated.generation, "seed": seed, "params": renderer["args"]}
        return GeneratedAsset(category, list(generated.assets), metadata, generated.evaluation, generated.presentation)
    rng = np.random.default_rng(seed)
    asset_id = hashlib.sha256(f"{seed}|{session_id}|{index}".encode()).hexdigest()[:20]

    if category == "Dotill":
        image,params=_dotill(rng,(640,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"empty_click_count_gte":2},"fail_rules":{"option_in":["none"]}}
    elif category == "Grids2":
        image,params=_grids2(rng,(340,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"option_in":["some_disappear"],"slider_gte":10},"fail_rules":{"option_in":["all_stay_visible"],"slider_lte":0}}
    elif category == "Whiteill":
        image,params=_whiteill(rng,(720,640)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        evaluation={"pass_rules":{"slider_side":params["illusion_predicted_side"],"slider_abs_gte":1},"fail_rules":{"slider_abs_lte":0}}
    else:
        image,params=_chromatic(rng,(640,480)); path=out_dir/f"{asset_id}.png"; _save_png(image,path)
        adapted = params["adapted_swatch"]
        incorrect = [letter for letter in params["swatch_roles"] if letter != adapted]
        evaluation = {"pass_rules": {"option_in": [adapted]}, "fail_rules": {"option_in": incorrect}}

    assets={"id":"img_1","url":f"/assets/{path.name}","label":None}
    generation={"template_id":category.lower()+".v1","seed":seed,"params":params,"renderer":{"type":"custom","version":"1.0.0"},"validation":{"passed":True,"attempts":1}}
    return GeneratedAsset(category,[assets],generation,evaluation)


def build_manifest(category_count: dict[str,int] | None, secret: bytes, session_id: str, out_dir: Path,
                   source_dir: str | Path | None = None) -> dict:
    """Generate challenge entries and a server-only manifest."""
    category_count=category_count or {category:1 for category in CATEGORIES}
    entries=[]; index=0
    for category,count in category_count.items():
        source_choices = None
        if category in SOURCE_RENDERED and count > 1:
            seed = derive_seed(secret, session_id, 0, f"{category}:sources")
            source_choices = _source_generator()._cycle_sources(category, np.random.default_rng(seed), source_dir)
        for _ in range(count):
            generated=generate_asset(category,secret,session_id,index,out_dir,source_dir,
                                     source_choices=source_choices)
            challenge_id=hashlib.sha256(f"{session_id}|{index}|{category}|{generated.generation['seed']}".encode()).hexdigest()[:24]
            media_type = "animated" if category in ("Footsteps", "KineticCamouflage") else "single_image"
            entries.append({"challenge_id": challenge_id, "category": category, "media_type": media_type,
                            "assets": generated.assets, "generation": generated.generation,
                            "evaluation": generated.evaluation, **generated.presentation})
            index+=1
    return {"session_id":session_id,"challenges":entries}
