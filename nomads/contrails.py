from herbie import Herbie
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import cartopy.crs as ccrs
import cartopy.feature as cfeature

# ── 1. Configuration ───────────────────────────────────────────────────────
DATE      = "2026-05-10 00:00"
LEVEL     = "250 mb"          # typical cruise altitude ~10,500m (FL340)
                               # also try: "300 mb" (FL300), "200 mb" (FL390)

LAT_MIN, LAT_MAX =  35.0,  50.0
LON_MIN, LON_MAX = -100.0, -80.0

# ── 2. Fetch required fields ───────────────────────────────────────────────
# SAC needs: temperature, relative humidity, pressure level
H = Herbie(DATE, model="gfs", product="pgrb2.0p25", fxx=0)

ds_tmp = H.xarray(f"TMP:{LEVEL}")    # temperature (K)
ds_rh  = H.xarray(f"RH:{LEVEL}")     # relative humidity (%)

# ── 3. Subset to bounding box ──────────────────────────────────────────────
lon_min_360 = LON_MIN % 360
lon_max_360 = LON_MAX % 360

def subset(ds, var, lat_min, lat_max, lon_min_360, lon_max_360):
    lats     = ds["latitude"]
    lons     = ds["longitude"]
    lat_mask = (lats >= lat_min) & (lats <= lat_max)
    lon_mask = (lons >= lon_min_360) & (lons <= lon_max_360)
    data     = ds[var].isel(latitude=lat_mask, longitude=lon_mask)
    lat_vals = lats.values[lat_mask.values]
    lon_vals = lons.values[lon_mask.values] - 360
    return data.values, lat_vals, lon_vals

tmp_vals, lats, lons = subset(ds_tmp, "t",  LAT_MIN, LAT_MAX, lon_min_360, lon_max_360)
rh_vals,  _,    _    = subset(ds_rh,  "r",  LAT_MIN, LAT_MAX, lon_min_360, lon_max_360)

# ── 4. Schmidt-Appleman Criterion ──────────────────────────────────────────
# Contrails form when exhaust heat/moisture tips air past ice saturation.
# Three diagnostic outputs:
#   contrail_possible  — SAC met: temperature cold enough
#   contrail_persist   — air is ice-supersaturated: contrail will linger
#   contrail_index     — continuous 0–1 likelihood score

pressure_hpa = float(LEVEL.split()[0])    # e.g. 250

def sat_vapor_pressure_ice(T_K):
    """Buck equation — saturation vapor pressure over ice (hPa)."""
    T_C = T_K - 273.15
    return 6.1115 * np.exp((23.036 - T_C / 333.7) * (T_C / (279.82 + T_C)))

def sat_vapor_pressure_water(T_K):
    """Buck equation — saturation vapor pressure over liquid water (hPa)."""
    T_C = T_K - 273.15
    return 6.1121 * np.exp((18.678 - T_C / 234.5) * (T_C / (257.14 + T_C)))

def schmidt_appleman_threshold(pressure_hpa):
    """
    SAC critical temperature (K) below which contrails can form.
    Derived from engine efficiency G factor for modern turbofans.
    G ≈ 2.0 g/kg/K (typical for EI_H2O=1.25, eta=0.30)
    """
    EI_H2O = 1.25       # emission index water vapor (kg/kg fuel)
    eta    = 0.30        # propulsion efficiency
    Q      = 43.2e6      # fuel heat of combustion (J/kg)
    cp     = 1004.0      # specific heat of air (J/kg/K)
    eps    = 0.622       # ratio of molar masses

    G = (EI_H2O * cp * pressure_hpa) / (eps * Q * (1 - eta))  # Pa/K → hPa/K

    # Critical temperature: where the mixing line is tangent to
    # the saturation curve over liquid water
    # Iterate numerically over a temperature range
    T_range = np.linspace(200, 260, 1000)
    e_sat   = sat_vapor_pressure_water(T_range)
    de_dT   = np.gradient(e_sat, T_range)
    idx     = np.argmin(np.abs(de_dT - G))
    return T_range[idx]

T_crit = schmidt_appleman_threshold(pressure_hpa)
print(f"SAC critical temperature at {LEVEL}: {T_crit:.1f} K  ({T_crit-273.15:.1f} °C)")

# Saturation vapor pressure fields
e_sat_ice   = sat_vapor_pressure_ice(tmp_vals)
e_sat_water = sat_vapor_pressure_water(tmp_vals)

# Actual vapor pressure from RH (RH is wrt liquid water in GFS)
e_actual    = (rh_vals / 100.0) * e_sat_water

# Relative humidity over ice (>100% = ice supersaturated = persistent contrails)
rhi         = (e_actual / e_sat_ice) * 100.0

# ── Diagnostic flags ───────────────────────────────────────────────────────
contrail_possible = tmp_vals < T_crit             # SAC met
contrail_persist  = rhi > 100.0                   # ice supersaturated
contrail_likely   = contrail_possible & contrail_persist

# Continuous index: 0 = no chance, 1 = definite persistent contrail
contrail_index = np.clip(
    (T_crit - tmp_vals) / 15.0, 0, 1              # temp margin, scaled
) * np.clip(rhi / 100.0, 0, 1.5)                  # weight by RHi

print(f"\nGrid points where contrails possible:   "
      f"{contrail_possible.sum()} / {contrail_possible.size} "
      f"({100*contrail_possible.mean():.1f}%)")
print(f"Grid points where contrails persistent: "
      f"{contrail_persist.sum()} / {contrail_persist.size} "
      f"({100*contrail_persist.mean():.1f}%)")

# ── 5. Plot ────────────────────────────────────────────────────────────────
from matplotlib.colors import ListedColormap, BoundaryNorm
from matplotlib.patches import Patch

proj = ccrs.PlateCarree()
fig, axes = plt.subplots(
    1, 2, figsize=(16, 6),
    subplot_kw={"projection": proj}
)

lons_2d, lats_2d = np.meshgrid(lons, lats)
pad = 1.0
extent = [LON_MIN-pad, LON_MAX+pad, LAT_MIN-pad, LAT_MAX+pad]

def add_map_features(ax):
    ax.set_extent(extent, crs=proj)
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"), linewidth=0.8)
    ax.add_feature(cfeature.BORDERS.with_scale("50m"),   linewidth=0.5, color="gray")
    ax.add_feature(cfeature.STATES.with_scale("50m"),    linewidth=0.4, color="gray")
    ax.add_feature(cfeature.LAND,  facecolor="wheat",   zorder=0)
    ax.add_feature(cfeature.OCEAN, facecolor="#d0e8f0", zorder=0)
    gl = ax.gridlines(draw_labels=True, linewidth=0.4,
                       color="gray", alpha=0.5, linestyle="--")
    gl.top_labels   = False
    gl.right_labels = False
    gl.xlocator = mticker.MultipleLocator(5)
    gl.ylocator = mticker.MultipleLocator(5)

# ── Left: categorical (possible / persistent / none) ──────────────────────
ax = axes[0]
add_map_features(ax)

cat = np.zeros_like(tmp_vals)          # 0 = no contrail
cat[contrail_possible]  = 1            # SAC met, may not persist
cat[contrail_likely]    = 2            # persistent contrail

cmap_cat = ListedColormap(["#e8e8e8", "#f0c060", "#d04040"])
norm_cat = BoundaryNorm([0, 1, 2, 3], cmap_cat.N)

ax.pcolormesh(lons_2d, lats_2d, cat,
              cmap=cmap_cat, norm=norm_cat, transform=proj, alpha=0.85)

legend_patches = [
    Patch(color="#e8e8e8", label="No contrail"),
    Patch(color="#f0c060", label="Short-lived (SAC met)"),
    Patch(color="#d04040", label="Persistent (ice supersaturated)"),
]
ax.legend(handles=legend_patches, loc="lower left", fontsize=8,
          framealpha=0.9)
ax.set_title(f"Contrail Forecast — {LEVEL}\nCategorical", fontsize=11, loc="left")

# ── Right: continuous index ────────────────────────────────────────────────
ax = axes[1]
add_map_features(ax)

cf = ax.contourf(
    lons_2d, lats_2d, contrail_index,
    levels=np.linspace(0, 1.2, 25),
    cmap="RdYlGn_r",
    transform=proj,
    extend="max",
    alpha=0.85,
)
ax.contour(lons_2d, lats_2d, contrail_index,
           levels=[0.5, 1.0],
           colors="black", linewidths=0.6, transform=proj)

cbar = fig.colorbar(cf, ax=ax, orientation="vertical",
                    pad=0.02, fraction=0.04)
cbar.set_label("Contrail Index (0–1)", fontsize=10)

valid_time = str(ds_tmp.valid_time.values)[:16].replace("T", " ")
ax.set_title(f"Contrail Forecast — {LEVEL}\nContinuous index  |  Valid: {valid_time} UTC",
             fontsize=11, loc="left")

plt.tight_layout()
plt.savefig("contrail_forecast.png", dpi=150, bbox_inches="tight")
plt.show()
print("Saved → contrail_forecast.png")