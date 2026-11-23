import io
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from photo_path import decode,detect_frame,extract
from route_contract import RouteError,preview
from server import create_app,write_json


def fixture():
    image=Image.new('RGB',(1120,870),'#fffaf2'); d=ImageDraw.Draw(image)
    d.rectangle((60,70,1059,819),outline='black',width=3)
    d.line([(280,380),(440,445),(680,445),(780,510)],fill='#d02b38',width=7)
    b=io.BytesIO();image.save(b,format='PNG');return b.getvalue()


class PhotoTests(unittest.TestCase):
    def test_windows_status_replace_retry(self):
        import os,json
        original=os.replace; calls=[]
        def sharing(source,destination):
            calls.append(1)
            if len(calls)<3: raise PermissionError('simulated Windows sharing violation')
            return original(source,destination)
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'status.json';path.write_text('{}')
            with patch('server.os.replace',side_effect=sharing),patch('server.time.sleep'):
                write_json(path,dict(phase='completed'))
            self.assertEqual(json.loads(path.read_text())['phase'],'completed')
            self.assertEqual(len(list(Path(folder).glob('*.tmp'))),0)
    def test_decode_and_exif_orientation(self):
        image=Image.new('RGB',(400,300),'white'); exif=Image.Exif(); exif[274]=6
        b=io.BytesIO();image.save(b,format='JPEG',exif=exif)
        self.assertEqual(decode(b.getvalue()).shape[:2],(400,300))
        with self.assertRaises(RouteError):decode(b'not an image')
    def test_missing_frame_requires_manual_corners(self):
        image=Image.new('RGB',(1000,750),'white');ImageDraw.Draw(image).line([(200,250),(700,400)],fill='red',width=6)
        array=np.array(image);self.assertIsNone(detect_frame(array))
        result=extract(array,[[0,0],[999,0],[999,749],[0,749]])
        self.assertGreater(len(result['points_px']),1)
    def test_closed_and_branch_reject(self):
        image=Image.new('RGB',(1000,750),'white');d=ImageDraw.Draw(image)
        d.rectangle((200,200,700,550),outline='red',width=6)
        with self.assertRaises(RouteError):extract(np.array(image),[[0,0],[999,0],[999,749],[0,749]])
    def test_upload_extract_preview_provenance_and_immutability(self):
        with tempfile.TemporaryDirectory() as folder:
            app=create_app(Path(folder)/'jobs',Path(folder)/'photos');client=app.test_client()
            upload=client.post('/api/photos',data={'image':(io.BytesIO(fixture()),'paper.png')},content_type='multipart/form-data')
            self.assertEqual(upload.status_code,201); meta=upload.json
            response=client.post('/api/photos/'+meta['photo_id']+'/extract',json={'corners_px':meta['auto_corners_px']})
            self.assertEqual(response.status_code,200); data=response.json
            raw=dict(points_px=data['points_px'],image_size_px=[1000,750],world_size_m=[100,75],
                     scene='off',controller='ppo',original_prompt='Kâğıttaki yol',photo_source=data['photo_source'])
            p=preview(raw);self.assertEqual(p['source'],'photo_red_line')
            plain=dict(raw);plain.pop('photo_source')
            self.assertEqual(p['length_m'],preview(plain)['length_m'])
            raw['points_px']=raw['points_px'][::-1];preview(raw)
            raw['points_px'][0]=[700,500]
            with self.assertRaises(RouteError): preview(raw)
            again=client.post('/api/photos/'+meta['photo_id']+'/extract',json={'corners_px':meta['auto_corners_px']}).json
            self.assertNotEqual(data['photo_source']['photo_id'],again['photo_source']['photo_id'])
            downloaded=client.get('/api/photos/'+data['photo_source']['photo_id']+'/rectified')
            self.assertEqual(downloaded.status_code,200); downloaded.close()
    def test_bad_upload_and_corner_order(self):
        with tempfile.TemporaryDirectory() as folder:
            client=create_app(folder).test_client()
            self.assertEqual(client.post('/api/photos',data={'image':(io.BytesIO(b'bad'),'bad.jpg')},content_type='multipart/form-data').status_code,400)
        image=decode(fixture())
        with self.assertRaises(RouteError):extract(image,[[60,70],[60,819],[1059,819],[1059,70]])


if __name__=='__main__':unittest.main(verbosity=2)
