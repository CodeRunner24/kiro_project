import unittest
import numpy as np
from train import SensorEnv, TRAIN_DESIGN, TEST_CASES, ReactiveSensor
from pilot import RouteEnv


class SensorTests(unittest.TestCase):
    def env(self):
        env=SensorEnv(None,np.array([[22.,31.],[38.,37.5],[62.,37.5],[72.,44.]]))
        env.waypoints=np.array([[22.,31.],[26.,33.],[30.,35.]])
        env.index=1
        return env

    def state(self):
        return dict(position=[22.,31.,.9015],velocity=[1.,2.,0.],grounded=True,
                    supports=[1]*8,wall_distances_m=[3.]+[6.]*15)

    def test_wall_observations_preserve_old_inputs(self):
        env=self.env(); state=self.state(); obs=env.obs(state)
        self.assertEqual(obs.shape,(31,))
        np.testing.assert_array_equal(obs[:15],RouteEnv.obs(env,state))
        self.assertEqual(obs.dtype,np.float32)
        self.assertAlmostEqual(obs[15],.5)
        np.testing.assert_array_equal(obs[16:],np.ones(15))

    def test_bad_ray_contract_rejected(self):
        env=self.env()
        for walls in [[1.]*15,[float('nan')]+[6.]*15,[-.1]+[6.]*15,[6.1]+[6.]*15]:
            state=self.state(); state['wall_distances_m']=walls
            with self.assertRaisesRegex(RuntimeError,'sensor contract'): env.obs(state)

    def test_training_sampler_stays_inside_locked_domain(self):
        env=self.env()
        for _ in range(500):
            spec=env.sample_spec()
            self.assertTrue(any(abs(spec['x']-x)<=TRAIN_DESIGN['x_jitter'] for x in TRAIN_DESIGN['x_centers']))
            self.assertTrue(1.2<=spec['width']<=3.4)
            self.assertTrue(.8<=spec['depth']<=1.2)
            self.assertNotIn(spec,TEST_CASES.values())
        self.assertGreater(TEST_CASES['unseen_width']['width'],TRAIN_DESIGN['width_range'][1])
        self.assertTrue(all(abs(TEST_CASES['unseen_position']['x']-x)>TRAIN_DESIGN['x_jitter'] for x in TRAIN_DESIGN['x_centers']))

    def test_reactive_controller_responds_to_rays(self):
        obs=self.env().obs(self.state()); obs[:2]=[.5,0]
        clear=ReactiveSensor().action(obs)
        blocked=obs.copy(); blocked[15:18]=.1; blocked[-1]=.1
        avoiding=ReactiveSensor().action(blocked)
        self.assertGreater(clear[0],.9)
        self.assertGreater(abs(avoiding[1]),.9)
        self.assertLess(avoiding[0],.2)


if __name__=='__main__': unittest.main(verbosity=2)
