# bubble-data-analysis

Python and MATLAB scripts for time-resolved PIV of a rising bubble. Shadowgraph
masks are used to blank the vectors on the bubble, leaving the surrounding flow
and wake.

![Speed field around a rising bubble, with the bubble blanked in gray](docs/bubble_speed.gif)

Speed field and velocity vectors around the bubble (gray), slowed down about 125x.

The experimental data is not included in this repository.

## Scripts

Run the Python scripts in this order:

1. `scripts/davis_shadowmask.py`: pairs each DaVis `.dat` field with its bubble
   masks, blanks masked and invalid vectors, and saves the result as an `.npz`
   stack and as blanked `.dat` files.
2. `scripts/movetime.py`: makes a speed and vector movie from the `.npz` stack.
3. `scripts/outlier_dat.py`: flags outliers by comparing each vector with the
   median of its 5x5 neighborhood, and writes filtered `.dat` files.

`make_davis_movies.m` is standalone. It makes velocity and correlation movies
from DaVis `.dat` exports chosen in a file picker.

## Setup

```
pip install -r requirements.txt
```

`movetime.py` also needs ffmpeg on the PATH.

## Expected data layout

```
data/
  TR_PIV_MPd(4x32x32_75%ov_ImgCorr)/          DaVis fields, B*.dat
  PIV_Bubble_Masked_20261204_141744_601/
    PIV_Mask_Overlay_Index.csv                frame-to-mask index
    Applied_Masks/                            bubble masks, .tif
```

Each `.dat` file has four header lines, then six columns: x (mm), y (mm),
Vx (m/s), Vy (m/s), correlation, isValid.
