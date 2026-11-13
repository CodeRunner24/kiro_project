import copy
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from route_contract import preview, RouteError
from server import create_app


def route():
    return dict(points_px=[[222,311],[380,375],[619,375],[719,438.5]],image_size_px=[1000,750],
                world_size_m=[100,75],scene='off',controller='both',original_prompt='Keep my original note.')


class ContractTests(unittest.TestCase):
    def test_scale_order_and_note(self):
        raw=route(); result=preview(raw)
        self.assertEqual(result['points_m'][0],[22.2,31.1])
        self.assertEqual(result['points_m'][-1],[71.9,43.85])
        self.assertEqual(result['input']['original_prompt'],raw['original_prompt'])
        reverse=copy.deepcopy(raw); reverse['points_px'].reverse()
        self.assertEqual(preview(reverse)['points_m'][0],result['points_m'][-1])
        self.assertNotEqual(preview(reverse)['preview_hash'],result['preview_hash'])
    def test_bad_points_bounds_and_start(self):
        for points in [[],[[1,2]],[[True,2],[3,4]],[[math.nan,2],[3,4]],[[1001,2],[3,4]],[[500,500],[600,500]]]:
            raw=route(); raw['points_px']=points
            with self.assertRaises(RouteError): preview(raw)
        raw=route(); raw['scene']={}
        with self.assertRaises(RouteError): preview(raw)
    def test_loop_and_backtracking_keep_order(self):
        raw=route(); raw['points_px']=[[200,200],[300,200],[300,280],[200,280],[200,200]]
        result=preview(raw)
        self.assertEqual(result['points_m'][0],result['points_m'][-1])
        self.assertGreater(len(result['waypoints_m']),8)
    def test_obstacle_warned_without_route_rewriting(self):
        raw=route(); raw['scene']='wide'
        p=preview(raw)
        self.assertTrue(p['warnings'])
        self.assertEqual(p['input']['points_px'],raw['points_px'])
        self.assertEqual(p['points_m'],preview(route())['points_m'])


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory(); self.addCleanup(self.folder.cleanup)
        self.app=create_app(self.folder.name); self.app.testing=True
        self.client=self.app.test_client(); self.jobs=self.app.extensions['route_jobs']
    def test_preview_runs_no_worker(self):
        self.jobs.create=Mock()
        response=self.client.post('/api/preview',json=route())
        self.assertEqual(response.status_code,200); self.jobs.create.assert_not_called()
    def test_stale_preview_rejected(self):
        self.jobs.create=Mock(); raw=route(); token=preview(raw)['preview_hash']; raw['points_px'][-1]=[740,440]
        response=self.client.post('/api/jobs',json=dict(input=raw,preview_hash=token))
        self.assertEqual(response.status_code,409); self.jobs.create.assert_not_called()
    def test_valid_preview_and_busy(self):
        self.jobs.create=Mock(return_value='a'*32); raw=route()
        response=self.client.post('/api/jobs',json=dict(input=raw,preview_hash=preview(raw)['preview_hash']))
        self.assertEqual(response.status_code,202); self.jobs.create.assert_called_once()
        self.jobs.create=Mock(side_effect=RuntimeError('busy'))
        self.assertEqual(self.client.post('/api/jobs',json=dict(input=raw,preview_hash=preview(raw)['preview_hash'])).status_code,409)
    def test_origin_types_and_paths(self):
        self.assertEqual(self.client.post('/api/preview',json=route(),headers={'Origin':'https://elsewhere.invalid'}).status_code,403)
        self.assertEqual(self.client.post('/api/preview',data='{}',content_type='text/plain').status_code,415)
        self.assertEqual(self.client.get('/api/jobs/bad-id').status_code,400)
        self.assertEqual(self.client.get('/api/jobs/'+'a'*32).status_code,404)


if __name__=='__main__': unittest.main(verbosity=2)
