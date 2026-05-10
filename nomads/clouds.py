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

# ── 2. Extract fields ──────────────────────────────────────────────────────
# Variable is usually 'tcc' (total cloud cover, %) in cfgrib
tcc  = ds["tcc"]          # % cloud cover, 0–100
lats = ds["latitude"]
lons = ds["longitude"]    # 0–360 in GFS; shift to -180–180 below

# Shift longitudes from 0–360 → -180–180 for nicer global plot
tcc_np   = tcc.values
lons_np  = lons.values
lats_np  = lats.values

# Roll so prime meridian is in the center
shift    = lons_np.shape[-1] // 2
tcc_plot = np.roll(tcc_np,  shift, axis=-1)
lons_plot= np.roll(lons_np, shift, axis=-1)
lons_plot[lons_plot > 180] -= 360


# ── 3. Plot ────────────────────────────────────────────────────────────────
proj = ccrs.PlateCarree()

fig, ax = plt.subplots(
    figsize=(14, 7),
    subplot_kw={"projection": proj}
)

ax.set_global()

# Cloud cover fill
cf = ax.contourf(
    lons_plot, lats_np, tcc_plot,
    levels=np.linspace(0, 100, 21),
    cmap="Blues",
    transform=proj,
    extend="both",
    alpha=0.85,
)

# Contour lines at 25, 50, 75 %
cs = ax.contour(
    lons_plot, lats_np, tcc_plot,
    levels=[25, 50, 75],
    colors="steelblue",
    linewidths=0.6,
    transform=proj,
    alpha=0.6,
)
ax.clabel(cs, fmt="%d%%", fontsize=8, inline=True)

# Map features
ax.add_feature(cfeature.COASTLINE, linewidth=0.6, color="black")
ax.add_feature(cfeature.BORDERS,   linewidth=0.4, color="gray")
ax.add_feature(cfeature.LAND,      facecolor="wheat", zorder=0)
ax.add_feature(cfeature.OCEAN,     facecolor="#d0e8f0", zorder=0)

# Gridlines
gl = ax.gridlines(draw_labels=True, linewidth=0.4, color="gray",
                   alpha=0.5, linestyle="--")
gl.top_labels   = False
gl.right_labels = False
gl.xlocator = mticker.MultipleLocator(30)
gl.ylocator = mticker.MultipleLocator(30)

# Colorbar
cbar = fig.colorbar(cf, ax=ax, orientation="horizontal",
                    pad=0.04, fraction=0.03, aspect=40)
cbar.set_label("Cloud Cover (%)", fontsize=11)
cbar.ax.tick_params(labelsize=9)

# Title — pull valid time from dataset
valid_time = str(ds.valid_time.values)[:16].replace("T", " ")
ax.set_title(
    f"GFS Cloud Cover at 700 mb (~3000m)\nValid: {valid_time} UTC",
    fontsize=13, loc="left", pad=10
)

plt.tight_layout()
plt.savefig("cloud_cover_700mb.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved → cloud_cover_700mb.png")
