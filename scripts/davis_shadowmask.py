# %% import / file paths / valid paths check
from pathlib import Path
from PIL import Image
import numpy as np
import pandas as pd
from scipy.ndimage import binary_dilation

#import section
dat_folder = Path(r"C:\repos\bubble\data\TR_PIV_MPd(4x32x32_75%ov_ImgCorr)")
csv_file = Path(r"C:\repos\bubble\data\PIV_Bubble_Masked_20261204_141744_601\PIV_Mask_Overlay_Index.csv")
mask_folder = csv_file.parent
int_window = 32
stamp = 2 * (int_window//2) + 1
padpx = (int_window//2)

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
print("First Dat File", dat_sorted[0].name)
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
print("First File Solution Time", read_solution_time(dat_sorted[0]))
print("Last File Solution Time", read_solution_time(dat_sorted[-1]))

# parse files in dat_sorted and make sure we have all of them
for i, dat_file in enumerate(dat_sorted):
    solution_time = read_solution_time(dat_file)
    expected_csv_time = T["PIVTime_s"][i + 1] - T["PIVTime_s"][0] 
    assert np.isclose(solution_time, expected_csv_time), f"Time in DAT files and CSV files mismatch at .dat file {dat_file.name}, dat says {solution_time}, csv says {expected_csv_time}" 
print("All .dat files paired with shadowmasks")

# %% read a velocity field
def readfield(path):
    data = np.loadtxt(path, skiprows = 4)
    #builds velocity field in an array
    nx = len(np.unique(data[:, 0])) # of columns
    ny = len(np.unique(data[:, 1])) # rows 
    assert nx * ny == len(data), f"Missing Row or Column, x {nx}, y {ny}" 
    X = data[:, 0].reshape(ny, nx)
    Y = data[:, 1].reshape(ny, nx)
    Vx = data[:, 2].reshape(ny, nx)
    Vy = data[:, 3].reshape(ny, nx)
    return X,Y,Vx,Vy

# %% Building Bubble mask + padding it
def load_field_mask(i):
    path_a = mask_folder / T["AppliedMaskFile"][i]
    path_b = mask_folder / T["AppliedMaskFile"][i+1]
    img_a = Image.open(path_a)
    img_b = Image.open(path_b)
    mask_a = np.array(img_a) > 0
    mask_b = np.array(img_b) > 0
    mask = mask_a|mask_b
    padded_mask = binary_dilation(mask, structure=np.ones((stamp, stamp),bool))
    return padded_mask

