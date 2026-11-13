"""Loopback-only route drawing lab. No ML is loaded by the web process."""
import argparse
import json
import os
import re
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path
from urllib.parse import urlsplit

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException
from route_contract import ROOT, SCENES, RouteError, preview
from photo_store import Photos

HERE=Path(__file__).resolve().parent
TERMINAL={'completed','cancelled','failed'}


def write_json(path,data):
    temp=path.with_name(path.name+'.'+uuid.uuid4().hex+'.tmp')
    try:
        temp.write_text(json.dumps(data,ensure_ascii=False,allow_nan=False),encoding='utf-8')
        for attempt in range(40):
            try:
                os.replace(temp,path)
                return
            except PermissionError:
                # Windows readers / scanners may briefly hold the destination.
                if attempt==39: raise
                time.sleep(.025)
    finally:
        temp.unlink(missing_ok=True)


class Jobs:
    def __init__(self,folder): self.folder=Path(folder); self.folder.mkdir(parents=True,exist_ok=True); self.lock=threading.Lock(); self.active=None
    def path(self,key):
        if not re.fullmatch('[a-f0-9]{32}',key): raise RouteError('Geçersiz test kimliği.')
        path=self.folder/key
        if not path.is_dir(): raise FileNotFoundError('Test bulunamadı.')
        return path
    def create(self,route):
        with self.lock:
            if self.active and self.active[1].poll() is None: raise RuntimeError('Bir test zaten çalışıyor. Bitmesini veya iptal edilmesini bekle.')
            key=uuid.uuid4().hex; folder=self.folder/key; folder.mkdir()
            write_json(folder/'route.json',route)
            write_json(folder/'status.json',dict(phase='queued',message='Test sıraya alındı',created_at=time.time(),progress=0))
            log=open(folder/'terminal.log','w',encoding='utf-8')
            try:
                process=subprocess.Popen([sys.executable,'-u',str(HERE/'worker.py'),str(folder)],cwd=ROOT,
                    stdout=log,stderr=subprocess.STDOUT,env=dict(os.environ,PYTHONIOENCODING='utf-8',PYTHONUTF8='1'),
                    creationflags=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0)
            finally: log.close()
            self.active=(key,process)
            print('ROUTE JOB',key,'worker PID',process.pid,flush=True)
            return key
    def status(self,key):
        folder=self.path(key)
        data=json.loads((folder/'status.json').read_text(encoding='utf-8'))
        if self.active and self.active[0]==key:
            process=self.active[1]
            if process.poll() is not None and data['phase'] not in TERMINAL:
                data.update(phase='failed',message='Test işlemi beklenmedik biçimde durdu. Terminal kaydını incele.')
                write_json(folder/'status.json',data)
        data['job_id']=key; data['elapsed_s']=round(max(0,time.time()-data['created_at']),2) if data['phase'] not in TERMINAL else data.get('elapsed_s',0)
        return data


def create_app(jobs_dir=None,photos_dir=None):
    app=Flask(__name__,static_folder='static'); app.config['MAX_CONTENT_LENGTH']=12*1024*1024
    jobs=Jobs(jobs_dir or HERE/'runs'); app.extensions['route_jobs']=jobs
    photos=Photos(photos_dir or (Path(jobs_dir)/'photos' if jobs_dir else HERE/'uploads'))
    app.extensions['route_photos']=photos
    @app.before_request
    def local_requests():
        if request.host.split(':')[0] not in ('127.0.0.1','localhost'): return jsonify(error='Yalnız yerel bağlantı desteklenir.'),403
        if request.method=='POST':
            origin=request.headers.get('Origin')
            if origin and urlsplit(origin).netloc!=request.host: return jsonify(error='Farklı kaynaktan istek kabul edilmiyor.'),403
            if request.path=='/api/photos':
                if not request.mimetype=='multipart/form-data': return jsonify(error='Fotoğraf dosyası gerekli.'),415
            elif not request.is_json: return jsonify(error='JSON verisi gerekli.'),415
            elif (request.content_length or 0)>256*1024: return jsonify(error='JSON verisi çok büyük.'),413
    @app.after_request
    def headers(response):
        response.headers['Cache-Control']='no-store'
        response.headers['X-Content-Type-Options']='nosniff'
        return response
    @app.errorhandler(RouteError)
    def bad_route(error): return jsonify(error=str(error)),400
    @app.errorhandler(FileNotFoundError)
    def not_found(error): return jsonify(error=str(error)),404
    @app.errorhandler(HTTPException)
    def http_error(error): return jsonify(error=error.description),error.code
    @app.get('/')
    def index(): return app.send_static_file('index.html')
    @app.get('/api/meta')
    def meta():
        return jsonify(world_size_m=[100,75],image_size_px=[1000,750],scenes=SCENES,
            model_available=(ROOT/'experiments/rl_sensor/artifacts/policy.zip').is_file(),
            example_points_px=[[222,311],[380,375],[619,375],[719,438.5]])
    @app.post('/api/preview')
    def route_preview(): return jsonify(preview(request.get_json()))
    @app.post('/api/photos')
    def add_photo():
        file=request.files.get('image')
        if file is None: raise RouteError('Fotoğraf dosyası seç.')
        return jsonify(photos.add(file.read(10*1024*1024+1))),201
    @app.get('/api/photos/<key>')
    def photo_meta(key): return jsonify(photos.meta(key))
    @app.post('/api/photos/<key>/extract')
    def extract_photo(key):
        payload=request.get_json()
        if not isinstance(payload,dict): raise RouteError('Harita köşeleri gerekli.')
        return jsonify(photos.run(key,payload.get('corners_px')))
    @app.get('/api/photos/<key>/<kind>')
    def photo_file(key,kind):
        names={'image':'image.png','rectified':'rectified.png','overlay':'overlay.png','mask':'mask.png','coordinates':'extraction.json'}
        folder=photos.folder(key)
        if kind not in names or not (folder/names[kind]).is_file(): raise FileNotFoundError('Fotoğraf çıktısı hazır değil.')
        return send_from_directory(folder,names[kind],as_attachment=kind=='coordinates')
    @app.post('/api/jobs')
    def start_job():
        payload=request.get_json()
        if not isinstance(payload,dict): raise RouteError('Geçersiz test isteği.')
        route=preview(payload.get('input'))
        if payload.get('preview_hash')!=route['preview_hash']: return jsonify(error='Rota değişti. Önizlemeyi yeniden oluştur.'),409
        if not (ROOT/'experiments/rl_sensor/artifacts/policy.zip').is_file(): return jsonify(error='Eğitilmiş politika dosyası bulunamadı.'),503
        try: key=jobs.create(route)
        except RuntimeError as error: return jsonify(error=str(error)),409
        return jsonify(job_id=key),202
    @app.get('/api/jobs/<key>')
    def job_status(key): return jsonify(jobs.status(key))
    @app.post('/api/jobs/<key>/cancel')
    def cancel_job(key):
        folder=jobs.path(key); data=jobs.status(key)
        if data['phase'] not in TERMINAL: (folder/'cancel').touch()
        return jsonify(message='İptal istendi. Motor açılıştaysa açılış tamamlanınca kapanır.',phase=data['phase'])
    @app.get('/api/jobs/<key>/<kind>')
    def file(key,kind):
        folder=jobs.path(key)
        names={'result':'result.json','route':'route.json','log':'terminal.log','plot':'result.png','report':'report.html'}
        if kind not in names or not (folder/names[kind]).is_file(): raise FileNotFoundError('Bu çıktı henüz hazır değil.')
        return send_from_directory(folder,names[kind],as_attachment=kind in ('route','log'))
    return app


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--port',type=int,default=17841); args=parser.parse_args()
    create_app().run(host='127.0.0.1',port=args.port,debug=False,use_reloader=False,load_dotenv=False)
