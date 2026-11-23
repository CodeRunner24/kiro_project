# R-34 · Record the Level Doctor session

## Award recording · blocked dry route

The award checkout includes a prepared case owned by the local workspace. Recreate a fresh copy with `python experiments/kiro_level_doctor/prepare_obstacle_world.py --world award_kiro_take_2`. The setup refuses to replace an existing world.

Use the `level-doctor` custom agent in the Kiro IDE and this English first prompt:

> Inspect `award_kiro_recording`. Run both_jump on the saved route, 10 starts each at seed 0, and show me what physically stalled the character. Use `preview_route_obstacle_repairs` with the completed job ID. Stop at the patch preview so I can review it.

Capture the first test, the exact proposed operation, the person’s approval, and the retest with the same seed and controllers. Earlier direct MCP automation measured 0/10 and 0/10 before, then 10/10 and 10/10, and verified a separate undo. The direct MCP automation and the live Kiro recording carry separate provenance.

## Bridge recording alternative

Use `doctor_2b_user` if it already exists at revision 2 with the drawn bridge. To prepare it from a fresh checkout, run this from the repository root:

```powershell
python experiments/kiro_level_doctor/prepare_world.py
```

The command creates `doctor_2b_user` from the Drawing 2 fixture, applies the recorded Drawing 2-B revision and places the R-30 tree. The bridge is still at its drawn length. An existing world is protected from overwrite. For a new take, use `--world YOUR_NEW_NAME` and substitute that name below.

1. In Kiro IDE, open this repository and select the `level-doctor` custom agent. Start the screen recording.
2. Enter `My character can't cross the river in world doctor_2b_user. Can you check it? Use the saved route_m, both_jump, 10 runs per controller, seed 0. Show me the patch preview before applying it.`
3. Review the playtest and `bridge_checks_after` preview. If you approve the exact proposed patch, enter `Yes, apply it`. If there is an override conflict, choose whether to keep the override or use the proposed patch.
4. Enter `Test it again` if the agent has not already started the matching retest. Capture the before/after results, job IDs and the placed tree. If the Unreal Editor is open, ask for an engine viewport capture after the retest.

Each result should include successes out of ten, seed, median successful simulation time, fall points and bridge crossings for `ppo_jump` and `reactive_jump`. Keep the approval and MCP results visible in the recording.
