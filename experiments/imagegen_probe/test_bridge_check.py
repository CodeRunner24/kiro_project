import copy
import unittest
from bridge_check import check_bridge


def scene(bridge,river=None,model=True):
    return {'bridge_spans_river':model,'objects':[
        {'type':'terrain','bbox':[0,0,1000,1000]},
        {'type':'river','bbox':river or [400,0,600,1000]},
        {'type':'bridge','bbox':bridge}]}


class Contacts(unittest.TestCase):
    def test_both_ends(self):
        self.assertTrue(check_bridge(scene([300,450,700,550]))['true_bridge_spans_river'])

    def test_one_end_is_not_enough(self):
        for bridge in [[300,450,550,550],[450,450,700,550]]:
            self.assertFalse(check_bridge(scene(bridge))['true_bridge_spans_river'])

    def test_neither_end(self):
        self.assertFalse(check_bridge(scene([450,450,550,550]))['true_bridge_spans_river'])

    def test_model_false_is_respected(self):
        result=check_bridge(scene([300,450,700,550],model=False))
        self.assertTrue(result['geometry_bridge_spans_river'])
        self.assertFalse(result['true_bridge_spans_river'])

    def test_vertical(self):
        result=check_bridge(scene([450,300,550,700],[0,400,1000,600]))
        self.assertTrue(result['true_bridge_spans_river']);self.assertEqual(result['axis'],'y')

    def test_edge_only_not_positive_area(self):
        self.assertFalse(check_bridge(scene([400,450,600,550]))['true_bridge_spans_river'])

    def test_not_crossing_river(self):
        self.assertFalse(check_bridge(scene([10,20,200,100]))['true_bridge_spans_river'])

    def test_bad_or_ambiguous_input(self):
        original=scene([300,450,700,550]);bad=copy.deepcopy(original)
        bad['objects'].append({'type':'bridge','bbox':[300,450,700,550]})
        self.assertFalse(check_bridge(bad)['true_bridge_spans_river'])
        original['objects'][2]['bbox']=[0,0,float('nan'),20]
        self.assertEqual(check_bridge(original)['status'],'needs_review')


if __name__=='__main__':unittest.main(verbosity=2)
