# Expansion checks

This independent eight-job workflow runs only on changes to its driver or lohi-expansion.yml on the cloud/parallel-builds branch. Jobs use pinned public source commits and pinned reference data from the same repository. They never fetch Mac files or install anything into a game. Results appear on GitHub Actions. Outputs are temporary.

| Job | Source branch | Reference | Check |
| --- | --- | --- | --- |
| fishback | cloud/river-sections | cloud/riverfront | West-bank stationing and stadium handoff |
| centennial | cloud/river-sections | cloud/riverfront | East-bank forks, transfers and direction |
| cuernavaca | cloud/river-sections | cloud/riverfront | Park loop and north-bend stations |
| gulch | cloud/river-sections | cloud/riverfront | Shared southern path, Colfax and Gulch spur |
| north | cloud/platte-north | cloud/platte-street | Rockmont and Little Raven meshes, render and reload |
| west34 | cloud/west34-north | Same checkout | Nine additional building shells and export |
| sidewalks | cloud/sidewalks | cloud/platte-street | Rebuilds the station table and eight-site plan |
| evening | cloud/casa-lighting | Same checkout | Casa lighting controls, six raw renders, model and camera checks |

Use Bash on Linux with the versions installed by the workflow. Work from disposable checkouts. The evening job uses the locked Node dependency and a fresh npm cache. The reference folder can equal the source for west34 and evening. The output path must be new.

```sh
bash Cloud/LoHi/Expansion/check.sh /path/to/source /path/to/reference fishback /path/to/output
```

The walking checks compare horizontal survey positions. They cannot determine whether a deck and a trail occupy the same elevation. The building and lighting checks cover offline references only. None is a substitute for Unreal validation.
