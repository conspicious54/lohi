# LoHiAvanti project handoff

The shared public repository is [conspicious54/lohi](https://github.com/conspicious54/lohi). It hosts the reviewed cloud studies. The full Unreal workspace, raw logs, saved games, third-party art and local settings stay outside this repository. Every branch and pull request here is public.

## Start on the Mac

Clone into a new folder alongside the game. If a clone already exists, check its remote and local changes before fetching updates. Keep the active game folder and its source control settings intact.

```sh
git clone https://github.com/conspicious54/lohi.git "$HOME/LoHi-cloud"
cd "$HOME/LoHi-cloud"
git rev-parse HEAD
git status --short --branch
```

Read [the cloud review](../README.md) and run its checks inside the clone. The local game is needed only for comparison and engine testing.

## Request for the project lead

> Compare the current generator versions with the cloud studies. Start with the Casa Bonita lettering and 15th Street trail clearances. For West 34th, check actual grades and the boundary with 2214. For Umatilla, test the selector on an isolated game copy with reservations enabled and preserve the long queue check. Return the cloud commit, pass or fail results and any minimal changes needed for the next cloud bake. Keep work in progress and saved games intact.

| Task | First check |
| --- | --- |
| [Casa Bonita](../Casa/README.md) | From the game root, run the read-only `git apply --check "$HOME/LoHi-cloud/Cloud/LoHi/Casa/lettering.patch"`. If it fails, compare the current triangle emitter before trying any edit. |
| [15th Street](../Bridge/README.md) | Compare current StreetData section counts and the sampled tie points. Verify both paths under the extended approaches. |
| [West 34th](../Neighborhood/README.md) | Measure the grade at the entry landings and check the shared 2214 edge before replacing the older shell. |
| [Umatilla](../Traffic/README.md) | Trace which stops are actually free and compare both 30 and 60 Hz runs. Watch for the increased last-stop fallback rate. |
| [South Platte](../Survey/README.md) | Compare mapped trees with the latest ground, water and path clearances before placing instances. |

## Exchange edits

Use a separate branch in the cloud clone for each reviewed change. Stage explicit paths, inspect the diff and push that branch for review. Neither a push nor a pull request installs anything in Unreal. A public branch is appropriate only for material cleared for publication.

For an inventory of missing dependencies, use the read-only [source scanner](STAGING.md) locally. Keep its output and any optional snapshot outside the public checkout. A private transfer of the full project requires a separately approved destination and a review of third-party rights. For large or unreviewed inputs, share only the smallest needed project files in the private working chat.
