"""Team E skyline controls, in LoHi district metres. One asset per footprint set."""
CAMERAS = {
    'Avanti': (287, -223.9, 15.3),
    'Highland': (42.184, 245.886, 10.45),
    'Commons': (321, 417, 8.05),
}
# Name -> (Denver BUILDING_I, roof OBJECTIDs to substitute in the study, height in m)
SITES = {
    'wells': (8034, [2365203], 212.8),
    'fifteenth': (1318288, [2086857, 2086858, 2086859], 183.6),
    'seventeen': (12203, [2072876, 2072877], 159.1),
    'republic': (6659, [2349072], 217.6),
    'california': (13496, [2095841, 2095842, 2095843, 2095845], 216.1),
    'coors': (33132, list(range(2302913, 2302949)), 55.5),
    'arena': (16099, list(range(2126213, 2126235)), 137 * .3048),
}
EAST = ('wells', 'fifteenth', 'seventeen')


def grade(feet):
    return (feet - 5180) * .3048
