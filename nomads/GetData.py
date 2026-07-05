# Get NOMADS data and inspect it.
import xarray as xr

# Example: latest GFS 0.25deg run
import requests
import xarray as xr

date = "20260705"
run = "00"
fhr = "000"  # forecast hour, e.g. 000, 003, 006...

url = "https://nomads.ncep.noaa.gov/cgi-bin/filter_gfs_0p25.pl"
params = {
    "dir": f"/gfs.{date}/{run}/atmos",
    "file": f"gfs.t{run}z.pgrb2.0p25.f{fhr}",
    "var_TMP": "on",
    "lev_2_m_above_ground": "on",
    "subregion": "",
    "leftlon": -100,
    "rightlon": -70,
    "toplat": 50,
    "bottomlat": 30,
}

r = requests.get(url, params=params)
with open("gfs_subset.grib2", "wb") as f:
    f.write(r.content)

ds = xr.open_dataset("gfs_subset.grib2", engine="cfgrib")
print(ds)

# Server-side subset — only these coords are transferred
temp = ds["t2m"].sel(
    latitude=slice(30, 50),
    longitude=slice(260, 290)
)
temp.values
temperature = ds.t2m.sel(longitude=-105.0, latitude=40.0, method='nearest')
print(f"Temperature: {temperature.values} Kelvin")


