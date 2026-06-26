import math
from PIL import Image

def generate():
    # Create 500x500 RGB image with dark grey lunar background
    img = Image.new("RGB", (500, 500), (20, 20, 20))
    pixels = img.load()
    
    # Center (250, 250) represents the South Pole.
    # Let's draw three key remote sensing features:
    # 1. Shackleton Crater (Volume scattering interior = Green, double bounce rim = Red)
    # 2. Shoemaker Crater (Volume scattering interior = Green, double bounce rim = Red)
    # 3. A large smooth plains region (Surface/odd scattering = Blue)
    
    for y in range(500):
        for x in range(500):
            # Shackleton Crater at (250, 260)
            d_shackleton = math.sqrt((x - 250)**2 + (y - 260)**2)
            if d_shackleton < 10:
                pixels[x, y] = (15, 235, 25)      # Dominant Green (Ice)
            elif d_shackleton < 16:
                pixels[x, y] = (220, 25, 20)      # Dominant Red (Double-Bounce Rim)
                
            # Shoemaker Crater at (190, 210)
            d_shoemaker = math.sqrt((x - 190)**2 + (y - 210)**2)
            if d_shoemaker < 15:
                pixels[x, y] = (25, 220, 35)      # Dominant Green (Ice)
            elif d_shoemaker < 22:
                pixels[x, y] = (210, 30, 25)      # Dominant Red (Rim)
                
            # Smooth Plains (Maria Floor) at (320, 310)
            d_plains = math.sqrt((x - 320)**2 + (y - 310)**2)
            if d_plains < 30:
                pixels[x, y] = (30, 25, 240)      # Dominant Blue (Surface/Odd Scattering)
                
    img.save("mock_polar_heatmap.png")
    print("Generated mock polar heatmap image: mock_polar_heatmap.png")

if __name__ == "__main__":
    generate()
