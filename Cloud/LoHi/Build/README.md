# Independent cloud checks

Each matrix job gets its own standard Linux runner and a pinned public source revision. The six jobs cover the bridge, Casa Bonita, Shotgun Willie's, Platte Street, the river routes and pedestrian traffic. They read no private game assets, use no repository secrets and have no write permission. Only the check results leave the runner. A green result covers the offline study and its named checks. Unreal requires separate testing.

The workflow runs when a change to its configuration or driver is pushed to the dedicated cloud/parallel-builds branch. It does not trigger on game branches, pull requests or a timer. To test a newer reviewed revision, replace its full commit ID in the corresponding matrix entry. Keep each revision pinned to a checked version of the public source.

Run a single job on a disposable checkout using the corresponding source revision and an unused output directory.

```sh
bash Cloud/LoHi/Build/check.sh /path/to/checkout bridge /path/to/new-output
```

The driver creates its own output folder. The three Node scene jobs install the locked dependency in Bridge/Source. The Platte job uses a copy of its generator inputs. The GitHub runtime uses Debian 13, Blender 4.3, Python with NumPy, Shapely and Pillow, and a C++17 compiler for the simulation checks.
