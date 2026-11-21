# Inbox for your paper photos (R-30, U1)

1. Draw on paper, seen from above: a blue river from top to bottom, a brown bridge over it, yellow houses, a green forest, and a red route the tester should walk (start on one side of the river, end on the other). Write the world size on the paper, for example "100 x 75 m".
2. Photograph the sheet straight from above, with the whole sheet visible and even light.
3. Change the same paper (for example draw the river wider) and photograph it again from the same place.
4. Put the photos here, one folder per map:

   ```
   experiments/paper_to_world/inbox/my_map/v1.jpg      first photo
   experiments/paper_to_world/inbox/my_map/v2.jpg      photo after the change
   experiments/paper_to_world/inbox/my_map/info.json
   ```

   `info.json`:

   ```json
   {"world_m": [100, 75], "hand_tree_m": [20, 60], "real_photo": true}
   ```

   - `world_m`: the size you wrote on the paper, in meters (required; it is never guessed).
   - `hand_tree_m`: where to place your hand-placed tree, in meters from the top-left corner (X right, Y down). Leave it out and the script places it next to the first house and records that it did so on your behalf.
   - `real_photo`: `true` only for a real photo of a real paper.
5. Run from the repository root:

   ```
   python -u experiments/paper_to_world/run.py --inbox
   python experiments/paper_to_world/make_report.py
   ```

   It takes a few minutes per map (two real Unreal playtests and two renders). Results go to `artifacts/<name>/run.json` and `RESULTS.html`.
6. Tell Kiro which maps to show in the demo.

Photos in this folder are not committed (see `.gitignore`); only this README is.
