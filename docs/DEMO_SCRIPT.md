# Sketch World demo video

The draft is a silent cut with English captions. The optional voice-over below follows the recorded footage. The [clip manifest](../experiments/demo_clips/artifacts/clips.json) gives the exact timing, source and job IDs. Keep the final cut under three minutes.

| Shot | Voice-over draft | Footage |
|---|---|---|
| Opening · fall and crossing | “I drew a river and a bridge. The tester fell. One bridge revision changed the crossing.” | Two Unreal chase-camera clips of the same route, before and after the bridge fix |
| Drawing 2 | “Every level starts as a sketch. Here is a test drawing with a route, river and bridge.” | Code-drawn map |
| Build the world | “Bring it to life.” | Live Studio lightning when the world is built |
| Drawing 2 in Unreal | “Computer vision measures the map, then Unreal builds a level in meters.” | Revision 1 render from the paper-to-world run |
| Drawing 2-B and the placed tree | “I widen the river in the drawing. The tree added to the first world stays in the revised one.” | Revision 2 render from the same paired experiment |
| The placed tree on the map | “Here is the placement on the revised map.” | Drawing 2-B overlay |
| Day, moonlit and haunted | “A moon drawn on the map turns on the night lighting. The haunted look adds crooked pines and graveyard props.” | Three recorded Unreal renders |
| Ghost runners before and after | “These are replays of two playtests. On this short bridge, the learned tester crossed six out of ten runs. With the longer bridge it crossed ten out of ten, using the same seed.” | Drawing 2-B PPO replays, jobs `db7f9b5d` and `bc13ea0a`, seed 0 |
| Training checkpoint time-lapse | “On a separate gap-bridge fixture, we evaluate earlier walking checkpoints and later policies that learned to jump from demonstrations.” | Recorded checkpoint time-lapse |
| Race | “A recorded run can also become a ghost for the player to race. The player slot in this smoke run is scripted.” | Engine race capture with finish times from `bc13ea0a` run 0 |
| Studio fall, fix and re-test | “Studio uses computer vision for this drawing. After we widen the river, the testers fall. We review the bridge extension and playtest the fixed level with the same settings.” | Studio Fast CV loop and its recorded timeline |
| Hold on the preview and retest | “The preview shows the proposed bridge length. After the change, both controllers cross ten out of ten runs on this route.” | Studio screenshots from the same live run |
| Codex MCP before and after | “Codex previews a bridge extension through MCP, applies it after user approval, and asks Unreal to retest the same route. The placed tree stays.” | Recorded route plots for the approved Codex MCP patch |
| Developer replay | “Export a Studio playtest, run it again in Unreal from the terminal, and compare it against the recorded baseline.” | Terminal results for the Studio downloads |

## Final recordings

- U1 replaces the test drawing and paired renders with a real paper photo and verified revision. If the replacement uses Fast CV, keep the Fast CV narration. Mention SAM 3.1 and Gemma only in a separate shot that actually runs the hybrid path.
- U2 adds the Kiro IDE shot. Show Level Doctor inspecting and playtesting Drawing 2-B, then the patch preview, user approval and matching retest. Read the two job IDs and results from that session. [Kiro recording steps](LEVEL_DOCTOR_SESSION.md)
- U3 replaces the scripted race footage with a human race capture.
- U4 chooses the final voice-over and music and publishes the edited video. The draft contains neither track.
