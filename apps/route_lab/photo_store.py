import hashlib
import json
import re
import shutil
import uuid
from pathlib import Path
from PIL import Image
from route_contract import RouteError
from photo_path import decode,detect_frame,extract


class Photos:
    def __init__(self,root): self.root=Path(root); self.root.mkdir(parents=True,exist_ok=True)
    def folder(self,key):
        if not re.fullmatch('[a-f0-9]{32}',key): raise RouteError('Fotoğraf kimliği geçersiz.')
        p=self.root/key
        if not p.is_dir(): raise FileNotFoundError('Kaynak fotoğraf bu cihazda bulunamadı.')
        return p
    def add(self,data):
        image=decode(data); key=uuid.uuid4().hex; folder=self.root/key; folder.mkdir()
        (folder/'original.bin').write_bytes(data)
        Image.fromarray(image).save(folder/'image.png')
        meta=dict(photo_id=key,width=image.shape[1],height=image.shape[0],image_sha256=hashlib.sha256(data).hexdigest(),
            auto_corners_px=detect_frame(image),exif_orientation_applied=True)
        (folder/'meta.json').write_text(json.dumps(meta),encoding='utf-8')
        return meta
    def meta(self,key): return json.loads((self.folder(key)/'meta.json').read_text(encoding='utf-8'))
    def run(self,key,corners):
        original=self.folder(key); image=decode((original/'original.bin').read_bytes())
        # Every extraction is immutable: changing the crop cannot alter a
        # photograph referenced by an earlier test or exported route.
        new_key=uuid.uuid4().hex; folder=self.root/new_key; folder.mkdir()
        result=extract(image,corners,folder); meta=self.meta(key)
        for name in ['original.bin','image.png']: shutil.copy2(original/name,folder/name)
        meta.update(photo_id=new_key,selected_corners_px=result['corners_px'])
        (folder/'meta.json').write_text(json.dumps(meta),encoding='utf-8')
        result['photo_source']=dict(photo_id=new_key,image_sha256=meta['image_sha256'],extracted_points_sha256=result['extracted_points_sha256'])
        (folder/'extraction.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        return result
