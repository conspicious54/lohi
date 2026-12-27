"""Build a private Cuernavaca HALL study from public reference files."""
import argparse
from pathlib import Path

import numpy as np

from banks import banks, fascia, guards, planting
from grove import candidates
from mesh import paving_mesh, read_top, write_top
from reach import Elevation, Reach, fetch_dem


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('north', type=Path)
    parser.add_argument('dem', type=Path, help='Path to a cached 3DEP TIFF, fetched if absent')
    parser.add_argument('out', type=Path, help='New directory outside the source tree')
    args = parser.parse_args()
    reach = Reach(args.survey, args.north)
    if not args.dem.exists():
        fetch_dem(args.dem)
    dem = Elevation(args.dem)
    args.out.mkdir()
    rng = np.random.default_rng(4333)
    walk = paving_mesh(reach, dem)
    colors = np.array([162, 152, 132]) + rng.integers(-4, 5, (len(walk.xyz), 1))
    write_top(args.out / 'Walk.hall', walk, colors)
    walk = read_top(args.out / 'Walk.hall')
    bank = banks(reach, dem, walk, args.out, rng)
    fascia(walk, args.out)
    guards(reach, bank, walk, args.out)
    planting(reach, bank, walk, args.out, rng)
    candidates(reach, read_top(args.out / 'Bank.hall'), walk, args.out)


if __name__ == '__main__':
    main()
