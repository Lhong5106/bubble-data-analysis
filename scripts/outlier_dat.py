import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path

data_folder = Path(__file__).resolve().parent.parent / "data"
npz_path = data_folder / "piv_blanked_stacks.npz"
assert npz_path.exists(), "no npz, run davis_shadowmask.py first"

saved = np.load(npz_path)
Vx = saved["Vx"]
Vy = saved["Vy"]
X = saved["X"]
Y = saved["Y"]
step_px = saved["step_px"]

allowance = ((.1* (X[0,1] - X[0,0]))/step_px)/1000 / .0002

def find_outliers(n):
    # pad vectors
    Vx_padded = np.pad(Vx[n], pad_width = 2, mode = 'constant', constant_values = np.nan)
    Vy_padded = np.pad(Vy[n], pad_width = 2, mode = 'constant', constant_values = np.nan)

    #create search widnow
    Vx_window = np.lib.stride_tricks.sliding_window_view(Vx_padded, (5,5))
    Vy_window = np.lib.stride_tricks.sliding_window_view(Vy_padded, (5,5))

    Vx_window = Vx_window.reshape(131,131,25)
    Vy_window = Vy_window.reshape(131,131,25)
    #delete target vector
    Vx_neighbors = np.delete(Vx_window, 12, axis = -1)
    Vy_neighbors = np.delete(Vy_window, 12, axis = -1)
    #find median of neighbor vectors
    Vx_med = np.nanmedian(Vx_neighbors, axis = -1)
    Vy_med = np.nanmedian(Vy_neighbors, axis = -1)
    #how far neighbors are from the median
    Vx_diff = np.abs(Vx_neighbors - Vx_med[..., None])   
    Vy_diff = np.abs(Vy_neighbors - Vy_med[..., None])
    #spread of the difference
    Vx_spread = np.nanmedian(Vx_diff, axis = -1)
    Vy_spread = np.nanmedian(Vy_diff, axis = -1)

    Vx_ratio = np.abs((Vx[n] - Vx_med)/ (Vx_spread + allowance))
    Vy_ratio = np.abs((Vy[n] - Vy_med)/ (Vy_spread + allowance))
    bad = np.hypot(Vx_ratio, Vy_ratio) > 2
    return bad

def find_time_outliers(n):
    neighbors = []
    #set which neighbors to look at
    for offset in [-2,-1,1,2]:
        k = n + offset
        if k >= 0 and k< len(Vx):
            neighbors.append(k)
    # what the arrow should look like based on neighbors
    Vx_med = np.nanmedian(Vx[neighbors], axis = 0)
    Vy_med = np.nanmedian(Vy[neighbors], axis = 0)
    #how far this field is from that median
    diff = np.hypot(Vx[n] - Vx_med, Vy[n] - Vy_med)     # m/s
    #how many neighbor fields have a real vector here
    count = np.isfinite(Vx[neighbors]).sum(axis = 0)
    #is ts ass
    bad = (diff > 0.05) & (count >= 2)
    return bad, Vx_med, Vy_med




    
in_folder = npz_path.parent / "TR_PIV_blanked"
out_folder = npz_path.parent / "TR_PIV_outlier"

out_folder.mkdir(exist_ok = True)
dat_files = sorted(in_folder.glob("B*.dat"))
print("amount of files", len(dat_files))

#write new .dat files with the outliers blanked
total = 0
for n, src in enumerate(dat_files):
    with open(src, newline="") as f:
        header = [f.readline() for _ in range(4)]
    data = np.loadtxt(src, skiprows = 4)

    time_bad, Vx_med, Vy_med = find_time_outliers(n)
    blank_rows = (find_outliers(n) & time_bad).ravel()
    assert len(blank_rows) == len(data), "blank flags do not match count"
    total += blank_rows.sum()

     #swap bad vectors for the median of the fields around them
    data[blank_rows, 2] = Vx_med.ravel()[blank_rows]     # Vx (m/s)
    data[blank_rows, 3] = Vy_med.ravel()[blank_rows]     # Vy (m/s)
    data[blank_rows, 4] = 0      # correlation 0 but isValid 1 = filled in
    out = out_folder/src.name

    with open(out, "w", newline = "") as f:
        f.writelines(header)
        np.savetxt(f, data, fmt="%g", delimiter=" ", newline = "\r\n")
print("outliers replaced", total)
