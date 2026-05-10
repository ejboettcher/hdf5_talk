from herbie import Herbie
import numpy as np

# ── 1. Fetch U and V wind components ──────────────────────────────────────
H = Herbie(
    "2026-05-10 00:00",
    model="gfs",
    product="pgrb2.0p25",
    fxx=0,
)

# Wind is stored as U (east-west) and V (north-south) components
ds_u = H.xarray("UGRD:700 mb")   # U component at 700 mb
ds_v = H.xarray("VGRD:700 mb")   # V component at 700 mb

print(ds_u)
print(ds_v)

# ── 2. Calculate wind speed ────────────────────────────────────────────────
u = ds_u["u"] if "u" in ds_u else ds_u["unknown"]   # m/s
v = ds_v["v"] if "v" in ds_v else ds_v["unknown"]   # m/s

# Wind speed from components — Pythagoras
wind_speed_ms  = np.sqrt(u**2 + v**2)          # m/s
wind_speed_kts = wind_speed_ms * 1.94384        # knots (aviation standard)
wind_speed_kph = wind_speed_ms * 3.6            # km/h

print(f"Max wind speed: {float(wind_speed_ms.max()):.1f} m/s  "
      f"/ {float(wind_speed_kts.max()):.1f} kts  "
      f"/ {float(wind_speed_kph.max()):.1f} km/h")

print(f"Mean wind speed: {float(wind_speed_ms.mean()):.1f} m/s")
# ── 3. Plot wind speed + barbs ─────────────────────────────────────────────
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import cartopy.crs as ccrs
import cartopy.feature as cfeature

proj = ccrs.PlateCarree()

fig, ax = plt.subplots(figsize=(14, 7), subplot_kw={"projection": proj})
ax.set_global()

lats = ds_u["latitude"].values
lons = ds_u["longitude"].values

# Shift 0–360 → -180–180
shift         = lons.shape[-1] // 2
u_plot        = np.roll(u.values,              shift, axis=-1)
v_plot        = np.roll(v.values,              shift, axis=-1)
spd_plot      = np.roll(wind_speed_ms.values,  shift, axis=-1)
lons_plot     = np.roll(lons,                  shift, axis=-1)
lons_plot[lons_plot > 180] -= 360

# Wind speed fill
cf = ax.contourf(
    lons_plot, lats, spd_plot,
    levels=np.linspace(0, 60, 25),
    cmap="YlOrRd",
    transform=proj,
    extend="max",
    alpha=0.85,
)

# Contour lines at jet-stream thresholds
cs = ax.contour(
    lons_plot, lats, spd_plot,
    levels=[20, 40, 60],
    colors="darkred",
    linewidths=0.7,
    transform=proj,
)
ax.clabel(cs, fmt="%d m/s", fontsize=8, inline=True)

# Wind barbs — subsample to avoid overcrowding
step = 8
ax.barbs(
    lons_plot[::step, ::step],
    lats[::step],
    u_plot[::step, ::step],
    v_plot[::step, ::step],
    length=5,
    linewidth=0.5,
    color="black",
    transform=proj,
    sizes=dict(emptybarb=0.1),
)

# Map features
ax.add_feature(cfeature.COASTLINE, linewidth=0.6, color="black")
ax.add_feature(cfeature.BORDERS,   linewidth=0.4, color="gray")
ax.add_feature(cfeature.LAND,      facecolor="wheat",   zorder=0)
ax.add_feature(cfeature.OCEAN,     facecolor="#d0e8f0", zorder=0)

# Gridlines
gl = ax.gridlines(draw_labels=True, linewidth=0.4,
                   color="gray", alpha=0.5, linestyle="--")
gl.top_labels   = False
gl.right_labels = False
gl.xlocator = mticker.MultipleLocator(30)
gl.ylocator = mticker.MultipleLocator(30)

# Colorbar
cbar = fig.colorbar(cf, ax=ax, orientation="horizontal",
                    pad=0.04, fraction=0.03, aspect=40)
cbar.set_label("Wind Speed (m/s)", fontsize=11)
cbar.ax.tick_params(labelsize=9)

valid_time = str(ds_u.valid_time.values)[:16].replace("T", " ")
ax.set_title(
    f"GFS Wind Speed at 700 mb (~3000m)\nValid: {valid_time} UTC",
    fontsize=13, loc="left", pad=10
)

plt.tight_layout()
plt.savefig("wind_speed_700mb.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved → wind_speed_700mb.png")