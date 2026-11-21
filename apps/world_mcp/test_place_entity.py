"""R-30 placed entities: a hand-placed tree survives drawing revisions and reverts (no Unreal)."""
import asyncio
import os
import tempfile
import unittest

from world_store import WorldStore, ToolError
from playtest import Playtests
from server import build_server

RIVER = dict(op="update", id="river_1", set=dict(size_m=[22.0, 75.0, 0.2]))  # baseline river 12 -> 22 m wide


class PlaceEntityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = WorldStore(self.tmp.name)
        self.store.create("demo", "baseline")

    def tearDown(self):
        self.tmp.cleanup()

    def test_tree_survives_river_widening_and_revert(self):
        tree = self.store.place_entity("demo", "forest", [20.0, 60.0], provenance=dict(by="test"))
        self.assertEqual(tree["tree_points_m"], [[20.0, 60.0]])
        self.assertEqual(tree["size_m"], [3.0, 3.0, 6.0])
        a = self.store.patch("demo", 1, [RIVER], "apply")
        self.assertTrue(a["applied"])
        self.assertNotIn(tree["id"], a["unchanged"] + a["deleted"] + a["created"])
        self.assertIn(tree["id"], {e["id"] for e in self.store.effective("demo")["entities"]})
        self.assertNotIn(tree["id"], {e["id"] for e in self.store.base("demo")["entities"]})
        self.store.revert("demo", 1, 2)
        eff = {e["id"]: e for e in self.store.effective("demo")["entities"]}
        self.assertEqual(eff[tree["id"]]["center_m"], [20.0, 60.0, 0.0])
        placed = self.store.inspect("demo")["placed_entities"]
        self.assertEqual([p["entity"]["id"] for p in placed], [tree["id"]])
        self.assertEqual(placed[0]["source"], "manual_add")
        self.assertEqual(placed[0]["provenance"]["by"], "test")

    def test_tree_on_water_or_in_house_rejected(self):
        with self.assertRaisesRegex(ToolError, "water"):
            self.store.place_entity("demo", "forest", [50.0, 10.0])
        with self.assertRaisesRegex(ToolError, "house"):
            self.store.place_entity("demo", "rock", [80.0, 15.0])
        with self.assertRaises(ToolError):
            self.store.place_entity("demo", "house", [20.0, 60.0])
        self.assertEqual(self.store.placed("demo"), [])

    def test_patch_on_placed_id_rejected(self):
        tree = self.store.place_entity("demo", "forest", [20.0, 60.0])
        for op in (dict(op="update", id=tree["id"], set=dict(center_m=[21.0, 60.0, 0.0])),
                   dict(op="delete", id=tree["id"]),
                   dict(op="add", entity=dict(tree))):
            with self.assertRaisesRegex(ToolError, "placed by the user"):
                self.store.patch("demo", 1, [op], "preview")

    def test_mcp_tool_listed_and_places(self):
        mcp = build_server(store=self.store, playtests=Playtests(os.path.join(self.tmp.name, "_runs")))

        async def run():
            tools = {t.name for t in await mcp.list_tools()}
            await mcp.call_tool("place_entity", dict(world="demo", type="forest", center_m=[20.0, 60.0], variant="pine"))
            return tools
        self.assertIn("place_entity", asyncio.run(run()))
        placed = self.store.placed("demo")
        self.assertEqual(placed[0]["entity"]["variant"], "pine")
        self.assertEqual(placed[0]["provenance"]["tool"], "mcp:place_entity")


if __name__ == "__main__":
    unittest.main(verbosity=2)
