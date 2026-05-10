from herbie import Herbie
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np

# ── 1. Fetch data ──────────────────────────────────────────────────────────
H = Herbie(
    "2026-05-10 00:00",
    model="gfs",
    product="pgrb2.0p25",
    fxx=0,
)

ds = H.xarray("TCDC:700 mb")
print(ds)   # confirm variable name and dims