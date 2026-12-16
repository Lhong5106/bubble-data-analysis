# %%
import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

npz_path = Path(r"C:\repos\bubble\data\piv_blanked_stacks.npz")
assert npz_path.exists(), "no npz, run davis_shadowmask.py first"

saved = np.load(npz_path)
Vx = saved["Vx"]
Vy = saved["Vy"]
X = saved["X"]
Y = saved["Y"]
t = saved["t"]
speed = np.hypot(Vx, Vy)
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
k=30
cmap = plt.colormaps["viridis"].with_extremes(bad=".8")
fig, ax = plt.subplots()
mesh = ax.pcolormesh(X, Y, speed[k], cmap = cmap, vmin= vmin, vmax = vmax, shading="nearest")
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
    mesh.set_array(speed[n])                                   # new speed colors
    quiv.set_UVC(Vx[n, ::skip, ::skip], Vy[n, ::skip, ::skip]) # new arrows
    ax.set_title(f"t = {t[n]*1000:.1f} ms")                    # new frame time
    return mesh, quiv

#%% build and save
from matplotlib.animation import FuncAnimation

anim = FuncAnimation(fig, update, frames = len(t), interval = 50)

movie_path = npz_path.parent/"piv_blanked_speed.mp4"
anim.save(movie_path, writer= "ffmpeg", fps = 20, dpi = 150)
print("saved", movie_path)