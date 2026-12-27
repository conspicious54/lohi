# LoHiAvanti

Cloud development tools and studies for the LoHiAvanti Unreal project in Denver. This public repository contains the reviewed source for three 3D studies, a South Platte map and a pedestrian route experiment. The playable project and its assets remain in the local development workspace.

## Project handoff

Start with the [Mac integration guide](Cloud/LoHi/GitHub/MAC-HANDOFF.md). Clone this repository alongside the game. Changes here do not update the Unreal project automatically. Use a branch for each change and compare the current game generators with the study versions before applying a patch.

| Area | What to check |
| --- | --- |
| [15th Street bridge](Cloud/LoHi/Bridge/) | Compare the 105 m game crossing with Denver’s 61.57 m span and check both trail clearances. |
| [West 34th Avenue](Cloud/LoHi/Neighborhood/) | Review three replacement buildings and the boundary at 2214 on the current terrain. |
| [Casa Bonita](Cloud/LoHi/Casa/) | Check the lettering patch against the current entrance generator. |
| [South Platte](Cloud/LoHi/Survey/) | Rebuild the map from public records and compare vegetation and trails against the game. |
| [Umatilla](Cloud/LoHi/Traffic/) | Replay the repeated walking routes and test the proposed destination selector in the engine. |

## Run the cloud checks

Use Python 3.10 or later in a virtual environment, Node.js 22 or later, npm, Git and a C++17 compiler. Run these commands from the repository root.

```sh
cd Cloud/LoHi
python3 -m pip install -r requirements.txt
npm ci --ignore-scripts --prefix Bridge/Source
python3 -B verify.py
```

[Verification details](Cloud/LoHi/README.md) · [Headless Blender rendering](Cloud/LoHi/Pipeline/README.md)

The checks rebuild geometry in a temporary folder. The Blender renders, full GIS downloads, Unreal binaries and saved games are excluded. Gameplay and terrain changes still require testing in the complete game.
