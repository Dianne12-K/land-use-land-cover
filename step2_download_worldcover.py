import geopandas as gpd
import rasterio
from rasterio.mask import mask
import numpy as np
import os
import glob
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors

# ==== WorldCover Class Colors ====
WORLDCOVER_CLASSES = {
    10: {"name": "Tree cover", "color": "#006400"},
    20: {"name": "Shrubland", "color": "#ffbb22"},
    30: {"name": "Grassland", "color": "#ffff4c"},
    40: {"name": "Cropland", "color": "#f096ff"},
    50: {"name": "Built-up", "color": "#fa0000"},
    60: {"name": "Bare / sparse vegetation", "color": "#b4b4b4"},
    70: {"name": "Snow and ice", "color": "#f0f0f0"},
    80: {"name": "Permanent water bodies", "color": "#0064c8"},
    90: {"name": "Herbaceous wetland", "color": "#0096a0"},
    95: {"name": "Mangroves", "color": "#00cf75"},
    100: {"name": "Moss and lichen", "color": "#fae6a0"}
}

def create_worldcover_colormap():
    """Create colormap for WorldCover classes"""
    # Create colormap
    colors = []
    values = []
    
    for value, info in WORLDCOVER_CLASSES.items():
        values.append(value)
        colors.append(info["color"])
    
    # Create matplotlib colormap
    cmap = mcolors.ListedColormap(colors)
    norm = mcolors.BoundaryNorm(values + [max(values)+1], cmap.N)
    
    return cmap, norm, values

def analyze_raster_values(raster_path):
    """Analyze the unique values in the raster"""
    with rasterio.open(raster_path) as src:
        # Read first band
        data = src.read(1)
        unique_values = np.unique(data[data != src.nodata])
        
        print(f"\n📊 Raster Analysis: {os.path.basename(raster_path)}")
        print(f"   Data type: {data.dtype}")
        print(f"   Shape: {data.shape}")
        print(f"   NoData value: {src.nodata}")
        print(f"   Min/Max: {data.min()} / {data.max()}")
        print(f"   Unique values: {sorted(unique_values)}")
        
        # Check if values match WorldCover classes
        worldcover_values = set(WORLDCOVER_CLASSES.keys())
        found_classes = set(unique_values) & worldcover_values
        
        if found_classes:
            print(f"   ✅ WorldCover classes found: {sorted(found_classes)}")
            for val in sorted(found_classes):
                print(f"      {val}: {WORLDCOVER_CLASSES[val]['name']}")
        else:
            print(f"   ⚠️  No standard WorldCover classes detected")
            print(f"      This might be a different dataset or processed differently")
        
        return unique_values, data.dtype

def clip_with_colormap_preservation(tif_path, aoi_geom, output_dir):
    """Clip raster and preserve/create colormap"""
    filename = os.path.basename(tif_path)
    name_without_ext = os.path.splitext(filename)[0]
    output_path = os.path.join(output_dir, f"{name_without_ext}_clipped.tif")
    
    with rasterio.open(tif_path) as src:
        # Analyze original data
        print(f"\n🔍 Analyzing: {filename}")
        original_colormap = src.colormap(1)  # Try to get existing colormap
        
        if original_colormap:
            print("   ✅ Found existing colormap")
        else:
            print("   ⚠️  No colormap found - will create WorldCover colormap")
        
        # Perform clipping
        out_image, out_transform = mask(src, aoi_geom, crop=True)
        out_meta = src.meta.copy()
        
        # Update metadata
        out_meta.update({
            "driver": "GTiff",
            "height": out_image.shape[1],
            "width": out_image.shape[2],
            "transform": out_transform,
            "compress": "lzw"
        })
        
        # Write clipped raster
        with rasterio.open(output_path, "w", **out_meta) as dest:
            dest.write(out_image)
            
            # Try to preserve original colormap or create WorldCover one
            if original_colormap:
                dest.write_colormap(1, original_colormap)
                print("   ✅ Preserved original colormap")
            else:
                # Create WorldCover colormap
                worldcover_colormap = {}
                for value, info in WORLDCOVER_CLASSES.items():
                    # Convert hex to RGB tuple
                    hex_color = info["color"].lstrip('#')
                    rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
                    worldcover_colormap[value] = rgb + (255,)  # Add alpha
                
                dest.write_colormap(1, worldcover_colormap)
                print("   ✅ Added WorldCover colormap")
    
    return output_path

def create_class_visualization(raster_path, output_dir):
    """Create a visualization showing the classes"""
    with rasterio.open(raster_path) as src:
        data = src.read(1)
        
        # Get colormap and create visualization
        cmap, norm, values = create_worldcover_colormap()
        
        plt.figure(figsize=(12, 8))
        
        # Plot the raster
        plt.subplot(1, 2, 1)
        im = plt.imshow(data, cmap=cmap, norm=norm)
        plt.title('Land Cover Classes')
        plt.axis('off')
        
        # Create legend
        plt.subplot(1, 2, 2)
        plt.axis('off')
        
        # Get unique values in the data
        unique_vals = np.unique(data[data != src.nodata])
        
        legend_elements = []
        for val in sorted(unique_vals):
            if val in WORLDCOVER_CLASSES:
                color = WORLDCOVER_CLASSES[val]["color"]
                name = WORLDCOVER_CLASSES[val]["name"]
                legend_elements.append(plt.Rectangle((0,0),1,1, facecolor=color, label=f'{val}: {name}'))
        
        plt.legend(handles=legend_elements, loc='center', bbox_to_anchor=(0.5, 0.5))
        plt.title('Legend')
        
        # Save visualization
        viz_path = os.path.join(output_dir, f"{os.path.splitext(os.path.basename(raster_path))[0]}_visualization.png")
        plt.savefig(viz_path, dpi=300, bbox_inches='tight')
        plt.close()
        
        print(f"   📊 Saved visualization: {viz_path}")
        
        return viz_path

# ==== MAIN PROCESSING ====
data_dir = r"C:\Users\Diana.Khayenzeli\GEE\rwanda\maava\data"
shapefile_path = os.path.join(data_dir, "DISTRICTSS.shp")
output_dir = os.path.join(data_dir, "clipped_outputs")
os.makedirs(output_dir, exist_ok=True)

# Load AOI
aoi_gdf = gpd.read_file(shapefile_path)
if aoi_gdf.crs is None:
    aoi_gdf = aoi_gdf.set_crs(epsg=4326)
else:
    aoi_gdf = aoi_gdf.to_crs(epsg=4326)
aoi_geom = [aoi_gdf.unary_union.__geo_interface__]

# Find TIF files
tif_files = glob.glob(os.path.join(data_dir, "*.tif"))

print(f"🚀 Processing {len(tif_files)} TIF files...")

for tif_path in tif_files:
    try:
        # Analyze the raster first
        unique_values, dtype = analyze_raster_values(tif_path)
        
        # Clip with colormap preservation
        output_path = clip_with_colormap_preservation(tif_path, aoi_geom, output_dir)
        
        # Create visualization
        create_class_visualization(output_path, output_dir)
        
        print(f"✅ Completed: {os.path.basename(tif_path)}")
        
    except Exception as e:
        print(f"❌ Error processing {os.path.basename(tif_path)}: {e}")

print("\n🎉 Processing complete! Check the output directory for:")
print("   - Clipped TIF files with colormaps")
print("   - PNG visualizations showing classes")