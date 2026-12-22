# %% import / file paths / valid paths check
from pathlib import Path
from PIL import Image
import numpy as np
import pandas as pd
from scipy.ndimage import maximum_filter
import matplotlib.pyplot as plt
#import section
data_folder = Path(__file__).resolve().parent.parent / "data"
dat_folder = data_folder / "TR_PIV_MPd(4x32x32_75%ov_ImgCorr)"
csv_file = data_folder / "PIV_Bubble_Masked_20261204_141744_601" / "PIV_Mask_Overlay_Index.csv"
mask_folder = csv_file.parent

#interrogation window settings
int_window = 32
overlap_percent = 75

#px offset math
#pixel position of vector column 0; DaVis padding puts it half a step before the image edge
scalepx = int_window*(1 - overlap_percent/100)
grid_offset_px = -scalepx/2
stamp = 2 * (int_window//2) + 1

T = pd.read_csv(csv_file)
T = T[T["ExportStatus"] == "exported"]
T = T.reset_index(drop=True)

assert len(T) > 0, "file is empty"
assert (mask_folder / T["AppliedMaskFile"][0]).exists(), "mask folder path is wrong"
print("Section 1 OK:", len(T), "masks")

# %% list dat files and sort 
dat_glob = dat_folder.glob("B*.dat")
dat_sorted = sorted(dat_glob) #okay because numbers are padded by DaVis

assert len(dat_sorted) == (len(T) - 1), "number of shadowgraphs to PIV images mismatch"
print("\n First Dat File", dat_sorted[0].name)
print("Last Dat File", dat_sorted[-1].name)

#  check and read solution time to see if its on line 4
def read_solution_time(path):
    with open(path) as f:
        for _x in range(3):
            f.readline()
        sol_time = f.readline()
        read_sol_time = sol_time.split("SOLUTIONTIME=")
        _read = float(read_sol_time[1])
    return _read
print("\n First File Solution Time", read_solution_time(dat_sorted[0]))
print("Last File Solution Time", read_solution_time(dat_sorted[-1]))


rst_time = np.full(len(dat_sorted), np.nan)
# parse files in dat_sorted and make sure we have all of them
for i, dat_file in enumerate(dat_sorted):
    solution_time = read_solution_time(dat_file)
    rst_time[i] = solution_time
    expected_csv_time = T["PIVTime_s"][i + 1] - T["PIVTime_s"][0] 
    assert np.isclose(solution_time, expected_csv_time), f"Time in DAT files and CSV files mismatch at .dat file {dat_file.name}, dat says {solution_time}, csv says {expected_csv_time}" 
print("All .dat files paired with shadowmasks")
assert len(rst_time) == len(dat_sorted)
assert sum(np.isnan(rst_time)) == 0
assert np.all(np.diff(rst_time) > 0)
print(np.mean(np.diff(rst_time)))

# %% read a velocity field
def read_field(path):
    data = np.loadtxt(path, skiprows = 4)
    #builds velocity field in an array
    nx = len(np.unique(data[:, 0])) # of columns
    ny = len(np.unique(data[:, 1])) # rows 
    assert nx * ny == len(data), f"Missing Row or Column, x {nx}, y {ny}" 
    X = data[:, 0].reshape(ny, nx)
    Y = data[:, 1].reshape(ny, nx)
    Vx = data[:, 2].reshape(ny, nx)
    Vy = data[:, 3].reshape(ny, nx)
    correlation = data[:, 4].reshape(ny, nx)
    isvalid = data[:, 5].reshape(ny,nx)
    isvalid = isvalid.astype(bool)
    return X,Y,Vx,Vy,correlation,isvalid

# %% Building Bubble mask + padding it
def load_field_mask(i):
    path_a = mask_folder / T["AppliedMaskFile"][i]
    path_b = mask_folder / T["AppliedMaskFile"][i+1]
    img_a = Image.open(path_a)
    img_b = Image.open(path_b)
    mask_a = np.array(img_a) > 0
    mask_b = np.array(img_b) > 0
    mask = mask_a|mask_b
    #square max filter = dilation with a stamp x stamp block, ~60x faster
    padded_mask = maximum_filter(mask, size=stamp)
    return padded_mask


def map_field(path, i):
    X, Y, Vx, Vy, correlation, isvalid = read_field(path)
    spacing = (X[0,1] - X[0,0])
    scale = spacing/scalepx
    mask = load_field_mask(i)
    mask_height, mask_width = mask.shape

    col = (X-X.min()) / scale + (grid_offset_px)
    row = (Y.max()-Y)/ scale + (grid_offset_px)

    col = np.rint(col).astype(int)
    row = np.rint(row).astype(int)

    overshootmmX = col.max() - (mask_width - 1)
    overshootmmY = row.max() - (mask_height- 1)

    col = np.clip(col, 0 ,mask_width - 1)
    row = np.clip(row, 0 ,mask_height - 1)
    vec_mask = mask[row,col]

    return vec_mask, row, col, X, Y, Vx, Vy, correlation, isvalid, overshootmmY, overshootmmX


# %% test one frame
k = 30 #frame to be tested
vec_mask, row, col, X, Y, Vx, Vy, correlation, isvalid, overshootmmY, overshootmmX= map_field(dat_sorted[k],k)
spacing = X[0,1] - X[0,0]
print("\nX spacing", spacing, 
      "\n last Y value", row.max(), 
      "\n Overshoot in Y values", overshootmmY, 
      "\n Last X value", col.max(), 
      "\n Overshoot in X values", overshootmmX, 
      "\n Mask size", load_field_mask(k).shape, 
      "\n amount of vectors in bubble area", vec_mask.sum(),
      "\n total number of vectors", vec_mask.size)

# %% build blank / NaN mask
def blank_field(path, i):
    vec_mask, row, col, X, Y, Vx, Vy, correlation, isvalid, overshootmmY, overshootmmX= map_field(path,i)
    real = correlation > 0
    blank = (vec_mask | ~real | ~isvalid) > 0 
    #blank vectors with Nan mask
    Vx_b, Vy_b = Vx.copy(), Vy.copy()
    Vx_b[blank]= np.nan
    Vy_b[blank] = np.nan
    assert np.isnan(Vx_b).sum() == blank.sum(), "Blank X Vectors =/= Blank"
    assert np.isnan(Vy_b).sum() == blank.sum(), "Blank Y Vectors =/= Blank"
    speed_b = np.hypot(Vx_b, Vy_b)
    return speed_b, Vx_b, Vy_b, blank, X, Y
# %% plot test
speed = np.hypot(Vx, Vy)
real = correlation > 0
#all red points are masked vectors
plt.imshow(load_field_mask(k), extent=[X.min(), X.max(), Y.min(), Y.max()], cmap = 'gray', origin = 'upper')
plt.scatter(X[vec_mask], Y[vec_mask], s=3, c='red')
#plt.show()

#vector field
plt.figure()
plt.imshow(load_field_mask(k), cmap = 'gray')
plt.scatter(col[real], row[real], c=speed[real], cmap='viridis', s=4, alpha=0.6, vmax=0.4) 
plt.colorbar(label = 'speed')
plt.title(f'frame {k}')
#plt.show()

#plot blanked vectors TEST
speed_b, Vx_b, Vy_b, blank, X, Y = blank_field(dat_sorted[k], k)
plt.figure()
plt.imshow(load_field_mask(k), cmap = 'gray')
plt.scatter(col, row, c=speed_b, cmap='viridis', s=4, alpha=0.6, vmax=np.nanmax(speed_b)) 
plt.colorbar(label = 'speed')
plt.title(f'frame {k}')
#plt.show()


#%% movie building build stacks
shape = (len(dat_sorted), *X.shape)

Vx_stack = np.full(shape, np.nan)
Vy_stack = np.full(shape, np.nan)
speed_stack = np.full(shape, np.nan)

print(speed_stack.shape)

#%% loop making each frame
pct = np.full(len(dat_sorted), np.nan)
for n, path in enumerate(dat_sorted):
        speed_b, Vx_b, Vy_b, blank, X, Y = blank_field(path,n)
        speed_stack[n] = speed_b
        Vx_stack[n] = Vx_b
        Vy_stack[n] = Vy_b
        pct[n] = 100*(blank.sum()/blank.size)
print(" percent of Vectors NaNed", "Min", pct.min(),"%", "\nMax", pct.max(),"%", "\nMean", pct.mean(),"%", "\nFrame Index at max %", pct.argmax())

# %% Check if NaN counts match aka if NaN mask is applied properly
assert np.isnan(speed_stack).sum() == np.isnan(Vx_stack).sum(), "Mask is not applied properly"
assert np.isnan(speed_stack).all(axis=(1,2)).sum() == 0, "Mask is not applied properly, rogue vector in NAN or some frames never filled"
speed_k, Vx_k, Vy_k, blankk, Xk, Yk = blank_field(dat_sorted[k], k)
assert np.array_equal(speed_stack[k], speed_k, equal_nan = True), "does not match test frame"

# %% save all the processed files7
out_path = Path(dat_folder.parent/"piv_blanked_stacks.npz")

np.savez_compressed( out_path, Vx= Vx_stack.astype(np.float32), Vy = Vy_stack.astype(np.float32), X = X, Y = Y, t = rst_time, pct = pct, step_px = scalepx, offset_px = grid_offset_px)
print("saved", out_path, round(out_path.stat().st_size / 1e6, 1), "MB")

# %% check if everything is saved properly
saved = np.load(out_path)
print("keys", saved.files)
Vx_re = saved["Vx"]
Vy_re = saved["Vy"]
speed_re = np.hypot(Vx_re, Vy_re)

assert Vx_re.shape == Vx_stack.shape, "reloaded shape does not match"
assert len(saved["t"]) == len(dat_sorted), "time count does not match frame count"
assert np.allclose(speed_re, speed_stack, equal_nan=True), "rebuilt speed does not match memory"
assert np.isnan(Vx_re).sum() == np.isnan(Vx_stack).sum(), "NaN count changed after save"
assert np.array_equal(saved["t"], rst_time), "times changed after save"
print("reload OK")

#%% make the blanked.dat
blank_dat_folder = dat_folder.parent / "TR_PIV_blanked"
blank_dat_folder.mkdir(exist_ok = True)
print("writing to", blank_dat_folder)
for n, src in enumerate(dat_sorted):
    with open(src, newline="") as f:
        header = [f.readline() for _ in range(4)]
    data = np.loadtxt(src, skiprows = 4)

    blank_rows = np.isnan(Vx_stack[n]).ravel()
    assert len(blank_rows) == len(data), "blank flags do not match count"

    data[blank_rows, 2:6] = 0
    out = blank_dat_folder/src.name

    with open(out, "w", newline = "") as f:
        f.writelines(header)
        np.savetxt(f, data, fmt="%g", delimiter=" ", newline = "\r\n")
written = list(blank_dat_folder.glob("B*.dat"))                # every file now in the folder
size_mb = sum(p.stat().st_size for p in written) / 1e6         # total size (MB)
print("wrote", len(written), "files to", blank_dat_folder, round(size_mb, 1), "MB")
#readback check on the last frame
X_r, Y_r, Vx_r, Vy_r, corr_r, isvalid_r = read_field(blank_dat_folder / dat_sorted[-1].name)
assert (~isvalid_r).sum() == np.isnan(Vx_stack[-1]).sum(), "last blanked .dat does not match the NaN stack"
print("readback OK, last frame invalid vectors:", (~isvalid_r).sum())
assert len(list(blank_dat_folder.glob("B*.dat"))) == len(dat_sorted), "lost files somewhere"
