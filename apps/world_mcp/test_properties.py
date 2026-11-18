"""Property-based tests for the world store (R-03, R-04): invariants must hold for ANY generated patch sequence.

Properties
  P1 idempotency: applying the same valid patch twice never changes the world the second time.
  P2 manual edits survive: a recorded manual edit is never silently overwritten by patches that do not touch it.
  P3 failed patches are atomic: a rejected patch leaves revision, entities and overrides unchanged.
  P4 undo: revert_world to revision 1 restores revision 1's entities exactly (as a new revision).
"""
import copy
import json
import tempfile
import unittest

from hypothesis import given, settings, strategies as st, HealthCheck

from world_store import WorldStore, ToolError


def patch(s, rev, ops, mode="apply"):
    """A structured ToolError is a rejection; for these properties it must behave like an unapplied patch."""
    try:
        return s.patch("w", rev, ops, mode)
    except ToolError as e:
        return dict(applied=False, no_change=False, contract_error=str(e), conflicts=[])

MOVABLE = ["house_1", "bridge_1", "river_1"]
op_strategy = st.one_of(
    st.builds(lambda i, dx, dy: dict(op="update", id=i, set=dict(center_m=[dx, dy, 0.0])),
              st.sampled_from(["house_1"]), st.floats(10, 90), st.floats(10, 65)),
    st.builds(lambda L: dict(op="update", id="bridge_1", set=dict(size_m=[L, 4.0, 0.4])), st.floats(4, 60)),
    st.builds(lambda w: dict(op="update", id="river_1", set=dict(size_m=[w, 75.0, 0.2])), st.floats(2, 40)),
    st.builds(lambda m: dict(op="update", id="bridge_1", set=dict(material_type=m)), st.sampled_from(["wood", "stone", "mud", "lava"])),
    st.builds(lambda x, y: dict(op="add", entity=dict(id=f"house_x{int(x)}_{int(y)}", type="house", center_m=[x, y, 0.0], size_m=[4.0, 4.0, 3.0],
                                                     material_type="brick")), st.floats(5, 95), st.floats(5, 70)),
)
SETTINGS = dict(max_examples=60, deadline=None, suppress_health_check=[HealthCheck.too_slow])


def fresh():
    tmp = tempfile.TemporaryDirectory(); s = WorldStore(tmp.name); s.create("w", "baseline"); return tmp, s


def snapshot(s):
    return json.dumps(dict(rev=s.revision("w"), base=s.base("w"), ov=s.overrides("w")), sort_keys=True)


class StoreProperties(unittest.TestCase):
    @settings(**SETTINGS)
    @given(st.lists(op_strategy, min_size=1, max_size=3))
    def test_p1_idempotent(self, ops):
        tmp, s = fresh()
        with tmp:
            first = patch(s, 1, ops)
            if not first["applied"]:
                return
            before = snapshot(s)
            second = patch(s, s.revision("w"), copy.deepcopy(ops))
            self.assertFalse(second["applied"]); self.assertTrue(second["no_change"] or second["contract_error"] or second["conflicts"])
            self.assertEqual(snapshot(s), before)

    @settings(**SETTINGS)
    @given(st.lists(st.lists(op_strategy, min_size=1, max_size=2), min_size=1, max_size=4))
    def test_p2_manual_edit_survives(self, batches):
        tmp, s = fresh()
        with tmp:
            s.record_manual_edit("w", "house_1", "material_type", "stone")
            for ops in batches:
                patch(s, s.revision("w"), ops)  # default on_conflict=fail
            house = next(e for e in s.effective("w")["entities"] if e["id"] == "house_1")
            self.assertEqual(house["material_type"], "stone")

    @settings(**SETTINGS)
    @given(st.lists(op_strategy, min_size=1, max_size=3))
    def test_p3_rejected_patch_is_atomic(self, ops):
        tmp, s = fresh()
        with tmp:
            s.record_manual_edit("w", "bridge_1", "material_type", "stone")
            before = snapshot(s)
            r = patch(s, 1, ops)
            if not r["applied"]:
                self.assertEqual(snapshot(s), before)

    @settings(**SETTINGS)
    @given(st.lists(st.lists(op_strategy, min_size=1, max_size=2), min_size=1, max_size=3))
    def test_p4_revert_restores(self, batches):
        tmp, s = fresh()
        with tmp:
            r1 = s.base("w", 1)["entities"]
            for ops in batches:
                patch(s, s.revision("w"), ops)
            if s.revision("w") == 1:
                return
            s.revert("w", 1, s.revision("w"))
            self.assertEqual(s.base("w")["entities"], r1)


if __name__ == "__main__":
    unittest.main()
