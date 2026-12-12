# bubble-data-analysis

MATLAB scripts for time-resolved PIV of a rising bubble, using shadowgraph
masks to blank the bubble so the wake can be analysed.

Tracked data (what `scripts/davis_shadowmask.py` reads):
- `data/TR_PIV_MPd(4x32x32_75%ov_ImgCorr)/`: 318 DaVis TR-PIV `.dat` fields
- `data/PIV_Bubble_Masked_20261204_141744_601/Applied_Masks/`: 319 bubble masks
- `data/PIV_Bubble_Masked_20261204_141744_601/PIV_Mask_Overlay_Index.csv`: frame-to-mask index

Raw shadowgraph TIFFs, bubble-tracking output, masked PIV images and movies
stay local (~1.7 GB); see `.gitignore`.

- `make_davis_movies.m`: velocity and correlation movies from DaVis `.dat` exports
- `wake_mask.m`: (in progress) masks the bubble out of each velocity field
