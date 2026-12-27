"""Bake and check the west bank. Keep the output directory private."""
from pathlib import Path
import argparse

from bank import bank, planting, rails, water_reference
from check import check
from instances import candidates
from reference import Site, download
from surface import Grade, write


def main():
    if not __debug__:
        raise SystemExit('Run without -O to enable geometry checks.')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('survey', type=Path)
    parser.add_argument('south', type=Path)
    parser.add_argument('dem', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--download-dem', action='store_true',
                        help='Fetch the 3DEP TIFF to a new file before baking.')
    parser.add_argument('--check-only', action='store_true')
    args = parser.parse_args()
    if args.download_dem:
        download(args.dem)
    site = Site(args.survey, args.south, args.dem)
    print(f'3DEP {site.ground.digest}, datum {site.ground.datum:.4f} m')
    dest = args.output
    if not args.check_only:
        dest.mkdir(parents=True)
        grade = Grade(site)
        print(f'Area-weighted RMS fit to screened controls {grade.rms:.3f} m')
        write(dest/'Walk.hall', grade.vertices, grade.f, [146,136,116])
        dry, points, faces, colors = bank(site, grade)
        write(dest/'Ground.hall', points, faces, colors, per_vertex=True)
        rails(site, grade).save(dest/'Rails.hall')
        candidates(site, dest, dry)
        planting(site, grade, dry).save(dest/'Meadow.hall')
        water_reference(site, dest/'WaterReference.hall')
    check(site, dest)


if __name__ == '__main__':
    main()
