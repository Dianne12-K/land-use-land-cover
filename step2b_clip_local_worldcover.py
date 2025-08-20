import geopandas as gpd
import rasterio
from rasterio.mask import mask
import os
import glob

# ==== CONFIG ====
data_dir = r"C:\Users\Diana.Khayenzeli\GEE\rwanda\maava\data"  # folder with shapefile & tif files
shapefile_path = os.path.join(data_dir, "DISTRICTSS.shp")

# ==== 1. Load AOI ====
aoi_gdf = gpd.read_file(shapefile_path)
if aoi_gdf.crs is None:
    aoi_gdf = aoi_gdf.set_crs(epsg=4326)
else:
    aoi_gdf = aoi_gdf.to_crs(epsg=4326)
aoi_geom = [aoi_gdf.unary_union.__geo_interface__]

# ==== 2. Find WorldCover TIFs ====
tif_files = glob.glob(os.path.join(data_dir, "*.tif"))

# ==== 3. Clip each raster ====
for tif_path in tif_files:
    filename = os.path.basename(tif_path)
    output_path = os.path.join(data_dir, f"clipped_{filename}")
    
    with rasterio.open(tif_path) as src:
        out_image, out_transform = mask(src, aoi_geom, crop=True)
        out_meta = src.meta.copy()

    out_meta.update({
        "driver": "GTiff",
        "height": out_image.shape[1],
        "width": out_image.shape[2],
        "transform": out_transform
    })

    with rasterio.open(output_path, "w", **out_meta) as dest:
        dest.write(out_image)

    print(f"✅ Clipped file saved: {output_path}")
