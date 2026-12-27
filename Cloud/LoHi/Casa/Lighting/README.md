# Casa Bonita | Evening lighting study

Open the generated LightStudy.html offline. Choose Fountain or Entrance, then switch the left image between the dusk control and original daylight. Both cameras are part of the existing Arrival scene. All lighting changes are confined to a separate Blender scene. No venue geometry was replaced or exported to the game.

## Design and evidence

The tower entrance uses the existing curved signs, clock, chandeliers and wall lanterns. Amber spill follows the modeled fixtures. A broader wash reaches the clock and lettering. Cool fill and two low sources separate the fountain streams from the dark background. The nine accent lights are grouped in **Study only • evening practicals** in Dusk.blend. Hide the collection in renders to reproduce the dusk control.

The project generator in Cloud/LoHi/Casa/Arrival.mjs defines the lanterns at lines 126–137 and the three decreasing fountain bowls with 96 rivulets at lines 281–315. The [archival fountain photograph](https://commons.wikimedia.org/wiki/File:Casa_Bonita_(Lakewood,_Colorado)_entrance_and_fountain.jpg) and [architectural history](https://sah-archipedia.org/buildings/CO-01-JF27) are the project’s cited references for the site. The project offsets the fountain to protect sidewalk clearance. Its modeled center remains at (8.56, −0.51) m in local Blender space.

The main sign and clock read clearly in the proposed entrance frame. The smaller FAMILY DINING line has weak contrast against the warm arch and still needs review. The light placement, colors, intensity, sky and sun are artistic choices. The comparison makes no claims about real fixture performance or current site lighting. The dark backing inside the doorway, side returns and paving are existing studio scenery. Evaluate the accents with the real doors, exposure, navigation and lighting budget in a separate review before any in-game use.

## Matched controls

- Day.blend is an unchanged copy of the pipeline’s Arrival review scene. The daylight frames reuse its lighting.
- Ambient frames change only the sky and sun from the daylight setup. Existing lights remain on.
- Dusk adds the nine accent lights to that same evening environment. The two dusk frames for each view use the same camera, exposure and sampling settings.
- All six Cycles frames use a 740 × 851 raster, seed 7 and ten samples. The interactive viewer uses the venue pipeline’s CPU Open Image Denoise RT pass. Fine drops can soften. Raw frames are available beside the denoised RT images.
- verify.json records the independent scene reload checks. geometry.json records mesh digests, section counts and camera transforms. The scene comparison includes the three model meshes and six pieces of studio scenery.
- readings.json records pixel bounds, average luma and fully white pixel percentage in six fixed rectangles. Luma is 0.2126 R + 0.7152 G + 0.0722 B on raw 8-bit display values before denoising. It describes rendered image brightness. It cannot predict lux, legibility or perceived contrast on its own.

## Reproduce in a fresh directory

Use Blender 4.3.2 and Python 3 with NumPy and Pillow. For the denoised viewer, use the venue pipeline’s existing finish.py with oidn 0.2.1. Follow the Cloud/LoHi/Pipeline/README.md prerequisites. Run below from the study source folder with LOHI set to the absolute Cloud/LoHi directory and ARRIVAL set to the absolute path of a freshly generated ArrivalAligned.hall. The --views none argument skips extra renders while saving Review.blend before the camera loop. All derived files go to a temporary directory. The raw checks finish before the optional denoiser runs.

```sh
PIPELINE="$LOHI/Pipeline"
output=$(mktemp -d)
cp lighting.py verify.py measure.py pack.py study.html "$output/"
cd "$output" || exit 1
blender -b --factory-startup -t 2 --disable-autoexec --python-exit-code 1 -P "$PIPELINE/render.py" -- "$ARRIVAL" --out "$output/base" --casa --blend --width 1080 --samples 14 --views none
cp base/Review.blend Day.blend
blender -b --factory-startup -t 2 --disable-autoexec Day.blend --python-exit-code 1 -P lighting.py
blender -b --factory-startup -t 1 --disable-autoexec --python-exit-code 1 -P verify.py
python3 measure.py
for view in Entrance Fountain
do
  for state in Day Ambient Dusk
  do
    python3 "$PIPELINE/finish.py" "${view}${state}.png" "${view}${state}RT.png"
  done
done
python3 pack.py
```
