from pathlib import Path
import numpy as np
import pandas as pd

#import section
dat_folder = Path(r"C:\repos\bubble\data\TR_PIV_MPd(4x32x32_75%ov_ImgCorr)")
mask_folder = Path(r"C:\repos\bubble\data\Shadowgraph_8bit_20261203_170133\Bubble_Tracking_20261203_170438\Bubble_Masks")
csv_file = Path(r"C:\repos\bubble\data\PIV_Bubble_Masked_20261204_141744_601\PIV_Mask_Overlay_Index.csv")

T = pd.read_csv(csv_file)
T = T[T["ExportStatus"] == "exported"]
T = T.reset_index(drop=True)

assert len(T) > 0, "file is empty"
assert (mask_folder / T["MaskFile"][0]).exists(), "mask folder path is wrong"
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

        




# %%
