import geopandas as gpd
import matplotlib.pyplot as plt

# Path to your shapefile
shapefile_path = r"C:\Users\Diana.Khayenzeli\GEE\rwanda\maava\data\DISTRICTSS.shp"

# Load shapefile
aoi_gdf = gpd.read_file(shapefile_path)

# Check CRS
print("CRS:", aoi_gdf.crs)

# If not in EPSG:4326, reproject
if aoi_gdf.crs != "EPSG:4326":
    aoi_gdf = aoi_gdf.to_crs(epsg=4326)
    print("Reprojected to EPSG:4326")

# Show first rows
print(aoi_gdf.head())

# Plot
aoi_gdf.plot(edgecolor='black', facecolor='none', linewidth=1)
plt.title("Rwanda Districts")
plt.show()
