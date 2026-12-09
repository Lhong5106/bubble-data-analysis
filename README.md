# bubble-data-analysis

MATLAB scripts for time-resolved PIV of a rising bubble, using shadowgraph
masks to blank the bubble so the wake can be analysed.

Data (DaVis `.dat` exports, shadowgraph TIFFs, masks, movies) is kept local
and not tracked; see `.gitignore`.

- `make_davis_movies.m`: velocity and correlation movies from DaVis `.dat` exports
- `wake_mask.m`: (in progress) masks the bubble out of each velocity field
