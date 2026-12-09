# %% import paths 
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

assert len(T) == 319
assert (mask_folder / T["MaskFile"][0]).exists(), "mask folder path is wrong"
print("Section 1 OK:", len(T), "masks")


# %%
