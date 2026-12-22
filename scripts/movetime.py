# %%
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
from scipy.ndimage import distance_transform_edt, map_coordinates

data_folder = Path(__file__).resolve().parent.parent / "data"
npz_path = data_folder / "piv_blanked_stacks.npz"
assert npz_path.exists(), "no npz, run davis_shadowmask.py first"

saved = np.load(npz_path)
Vx = saved["Vx"]
Vy = saved["Vy"]
X = saved["X"]
Y = saved["Y"]
# clip DaVis padding
Vx = Vx[:, 1:129:, 1:129:]
Vy = Vy[:, 1:129:, 1:129:] 
X = X[1:129:, 1:129:]
Y = Y[1:129:, 1:129:]
# check the crop
print("X", X[0, 0], "to", X[0, -1], "mm")
print("Y", Y[0, 0], "to", Y[-1, 0], "mm")
print("NaNs frame 30:", np.isnan(Vx[30]).sum(), " frame 100:", np.isnan(Vx[100]).sum())
t = saved["t"]


def fill_frame(n):
    hole = np.isnan(Vx[n])
    near_row, near_col = distance_transform_edt(hole, return_distances = False, return_indices = True)
    Vx_fill = Vx[n][near_row, near_col]
    Vy_fill = Vy[n][near_row, near_col]
    Vx_intp = map_coordinates(Vx_fill, [row_fine, col_fine], order = 1, mode = "nearest")
    Vy_intp = map_coordinates(Vy_fill, [row_fine, col_fine], order = 1, mode = "nearest")
    speed_fine = np.hypot(Vx_intp, Vy_intp)     # m/s
    hole_fine = map_coordinates(hole.astype(float), [row_fine, col_fine], order = 1, mode = "nearest") # 0 = flow, 1 = hole
    speed_fine[hole_fine >= 0.5] = np.nan       # blank the bubble again
    return speed_fine


#interpolate
nx = X.shape[1]
ny = X.shape[0]
refine = 4  #refinement factor
Y_refined = np.linspace(0, ny - 1, num = (ny-1) * refine + 1, endpoint=True, retstep=False, dtype=None, axis=0)
X_refined = np.linspace(0, nx - 1, num = (nx-1) * refine + 1, endpoint=True, retstep=False, dtype=None, axis=0)
assert Y_refined.size == X_refined.size, "Somethings wrong with the Refined Grids"

row_fine, col_fine = np.meshgrid(Y_refined, X_refined, indexing="ij")
X_fine = map_coordinates(X, [row_fine, col_fine], order=1, mode="nearest")   # mm
Y_fine = map_coordinates(Y, [row_fine, col_fine], order=1, mode="nearest")   # mm

speed =np.hypot(Vx, Vy)
spacing = X[0 , 1] - X[0,0] #grid spacing in mm
print("speed stack", speed.shape)
print("spacing", spacing, "mm")
print("time", t[0] * 1000, "to", t[-1] * 1000, "ms")
print("dt", np.mean(np.diff(t)) * 1000, "ms")

#%% set color grad params
vmax = np.nanpercentile(speed, 99)
vmin = 0
print(vmax)

#%%
k = 30

cmap = plt.colormaps["viridis"].with_extremes(bad=".8")
fig, ax = plt.subplots()
mesh = ax.pcolormesh(X_fine, Y_fine, fill_frame(k), cmap = cmap, vmin= vmin, vmax = vmax, shading="nearest")
skip = 4
quiv = ax.quiver(X[::skip, ::skip], Y[::skip, ::skip], Vx[k, ::skip, ::skip], Vy[k, ::skip, ::skip],scale_units="xy", scale=vmax / (skip * spacing))
ax.set_aspect("equal")
ax.set_xlabel("x (mm)")
ax.set_ylabel("y (mm)")
fig.colorbar(mesh, ax=ax, label = "speed (m/s)")
ax.set_title(f"t = {t[k]*1000: .1f}ms")
#plt.show() # for testing only

#%% update one frame of the movie
def update(n):
    mesh.set_array(fill_frame(n))                                   # new speed colors
    quiv.set_UVC(Vx[n, ::skip, ::skip], Vy[n, ::skip, ::skip]) # new arrows
    ax.set_title(f"t = {t[n]*1000:.1f} ms")                    # new frame time
    return mesh, quiv

#%% build and save
from matplotlib.animation import FuncAnimation

anim = FuncAnimation(fig, update, frames = len(t), interval = 50)

movie_path = npz_path.parent/"piv_blanked_speed_fine.mp4"
anim.save(movie_path, writer= "ffmpeg", fps = 20, dpi = 150)
print("saved", movie_path)