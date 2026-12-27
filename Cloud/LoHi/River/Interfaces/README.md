# South Platte model interfaces

These comparisons use independently exported models. File compatibility alone cannot show whether two paths meet, how many water surfaces occupy the same space or which route passes above the other.

| Location | Finding | Keep open for review |
| --- | --- | --- |
| [16th Street](At16/README.md) | A 124 × 82 m terrain crop fits the two landings and both lower trails beneath the pedestrian span. | West headroom is sensitive to grade. Confirm structure levels and sweep both approaches before enabling movement. |
| [19th to Cuernavaca](North/README.md) | The two compared exports leave 234.054 m east and 193.938 m west without pavement, plus a 0.144 m west survey break. Cuernavaca already contains all 79.239 m of 4417. | Match the oblique north edge of Commons and the three-way junction at 4417. Recheck outfall 422. |
| [Confluence to the stadium and Gulch](South/README.md) | The stadium pavement meets but shoulder heights differ. Two crossing axes need 63.882 and 44.844 m of walking surface in these exports. | Fit both shoulders, resolve the overlapping water references and check both missing deck transitions. |

These lengths describe the compared exports only. Preserve installed work. Inventory actual game surfaces and their transforms first. Use a separate review copy to test walking, cycling, camera and swimming both ways. Do not use the display water or trees as collision.

## Reproducible inputs

The source base supplies [Central](../Central/README.md), [North](../North/README.md), [South](../South/README.md) and [Commons](../Commons/README.md). The additional studies are independent revisions. Follow the instructions in each pinned folder and pass the resulting files to the checks in this directory. No automatic fetch or merge is performed.

| Study | Input |
| --- | --- |
| [16th Street bridge](https://github.com/conspicious54/lohi/tree/a9c4b06eb8b9c6944d40e7882ca0cd4c13b304e9/Cloud/LoHi/TeamB/river16) | river16.glb |
| [Banks](https://github.com/conspicious54/lohi/tree/7e38c1fbc3555ed9036f0ea358e9255d0654dc61/Cloud/LoHi/River/Banks) | Kit.json shoreline sections |
| [Terrain](https://github.com/conspicious54/lohi/tree/99777b852a9553e65e4f187a5c528f43b2522bd7/Cloud/LoHi/River/Terrain) | denver.npz, Ground.csv |
| [Canopy](https://github.com/conspicious54/lohi/tree/0ff7826b47e3255c72ade28e5de38e0bcf98e22a/Cloud/LoHi/River/Canopy) | Canopy.glb at full detail |
| [Cuernavaca](https://github.com/conspicious54/lohi/tree/8aa3c3fc09d18a11fed6f1a17841e8affcbc07e5/Cloud/LoHi/TeamC/cuernavaca) | Walk.hall, terrain tile |
| [Fishback](https://github.com/conspicious54/lohi/tree/a54456e20cae60d8d61fce7e6872b91c801ea579/Cloud/LoHi/TeamC/fishback) | West |
| [Centennial](https://github.com/conspicious54/lohi/tree/a9ec522a7b9dee6f6dd884f964f9096487fdfaad/Cloud/LoHi/TeamC/centennial) | East |
| [Lakewood Gulch](https://github.com/conspicious54/lohi/tree/1247598814bab31c8ce5f7d22bd1dadf9236ca80/Cloud/LoHi/TeamC/gulch) | Gulch, default shoulders |
