# Get NOMADS data and inspect it.
import xarray as xr

ds = xr.open_dataset(
    "https://nomads.ncep.noaa.gov/pub/data/nccf/com/gens/prod/gefs.20260507/00/atmos/pgrb2ap5/",
    engine="netcdf4"
)

# Server-side subset — only these coords are transferred
temp = ds["tmp2m"].sel(
    lat=slice(20, 55),
    lon=slice(230, 300)
)

# Get size of variable 
import sys
sys.getsizeof(h)
sys.getsizeof(ds)

ds = h.xarray(':TMP:2 m above ground')
h = Herbie('2026-05-10 00:00', model='gfs', product='pgrb2.0p25')

temperature = ds.t2m.sel(longitude=-105.0, latitude=40.0, method='nearest')
print(f"Temperature: {temperature.values} Kelvin")

