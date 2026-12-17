from PIL import Image
import colorsys
import sys
import os
import argparse
import pkg_builder

def hue_shift(image_path, hue_shift=50):
    with Image.open(image_path) as img:
        # Convert image to RGB if it's not already
        img = img.convert('RGBA')
        
        # Get image data as a list of RGB tuples
        data = img.getdata()
        
        # Convert RGB to HSV, shift the hue, and convert back to RGB
        new_data = []
        for item in data:
            r, g, b, a = item
            h, s, v = colorsys.rgb_to_hsv(r/255., g/255., b/255.)
            h = (h + hue_shift/360) % 1
            r, g, b = colorsys.hsv_to_rgb(h, s, v)
            new_data.append((int(r*255), int(g*255), int(b*255), a))
        
        # Create a new image with the shifted colors
        new_img = Image.new(img.mode, img.size)
        new_img.putdata(new_data)
        
        # new_img.show()
        return new_img

def create_gradient(points):
    gmap = []
    points = sorted(points,key = lambda x:x[0])
    if points[0][0] != 0:
        points = [(0, 0, 0, 0)] + list(points) 
    if points[-1][0] != 255:
        points = list(points) + [(255,255,255,255)]
    last_pos, last_r, last_g, last_b = points[0]
    for pos, r, g, b in points[1:]:
        size = pos-last_pos
        rd = r-last_r
        gd = g-last_g
        bd = b-last_b
        for i in range(size):
            rn = int(last_r + i/size*rd)
            gn = int(last_g + i/size*gd)
            bn = int(last_b + i/size*bd)
            gmap.append((rn,gn,bn))
        last_pos, last_r, last_g, last_b = pos, r, g, b
    gmap.append((points[-1][1],points[-1][2],points[-1][3],))
    return gmap

def apply_gradient(image_path, gradient):
    with Image.open(image_path) as img:
        img = img.convert("RGBA")
        data = img.getdata()

        new_data = []
        for item in data:
            r, g, b, a = item
            grey = int((r+g+b)/3)
            r, g, b = gradient[grey]
            # print(gmap[grey])
            new_data.append((r,g,b,a))
        
        new_img = Image.new(img.mode, img.size)
        new_img.putdata(new_data)
        # new_img.show()
        return new_img

def gradient_map(image_path, gradient):
    gmap = create_gradient([gradient])
    return apply_gradient(image_path, gmap)

def apply_mask(image, mask_path):
    image = image.copy()
    mask = Image.open(mask_path).convert("L")
    image.putalpha(mask)
    return image

def rgb(string):
    return tuple([int(i.strip()) for i in string.split(",")])

def hue(hue_raw):
    return (int(hue_raw) + 360) % 360

def create_texture_array(source_folder, prefix):
    pkg_textures = []
    tex_list = os.listdir(source_folder)

    for tex in tex_list:
        if tex[-4:] == ".png":
            pkg_textures.append({
                'name':  prefix + tex[:-4],
                'png_path': os.path.abspath(source_folder + "/" + tex),
                'width': 512,
                'height': 512,
                'fmt': 0x1C,
                'mip_count': 6,
            })
    return pkg_textures

parser = argparse.ArgumentParser()
parser.add_argument("--path", type=str, required=True)
parser.add_argument("--target_folder", type=str, required=True, help="Relative to --path")
parser.add_argument("--target_image", type=str, required=True)
parser.add_argument("--pkg_name", type=str, required=True)

parser.add_argument("--gradient", nargs=5, action="append", default=[], metavar=("PATH", "MID_POINT", "R", "G", "B"))
parser.add_argument("--hue", nargs=2, action="append", default=[], metavar=("PATH", "HUE"))
parser.add_argument("--hue_with_mask", nargs=3, action="append", default=[], metavar=("PATH", "HUE", "MASK_PATH"))
parser.add_argument("--base", type=str)

args, _ = parser.parse_known_args()
input_folder = args.path
atlas_path = os.path.join(input_folder, "None.png")
if args.base != None:
    atlas_path = os.path.join(input_folder,f"{args.base}.png")
custom_path = os.path.join(input_folder, args.target_folder, args.target_image)

gradients = [(p, (int(mp), int(r), int(g), int(b))) for p, mp, r, g, b in args.gradient]
hue_shifts = [(p, hue(h)) for p, h in args.hue]
hue_shift_with_masks = [(p, hue(h), mask_path) for p, h, mask_path in args.hue_with_mask]

modified_layers = []

for path, gradient in gradients:
    modified_layers.append(gradient_map(path, gradient))

for path, hue in hue_shifts:
    modified_layers.append(hue_shift(path, hue))

for path, hue, mask_path in hue_shift_with_masks:
    modified_layers.append(apply_mask(hue_shift(path, hue), mask_path))

img = Image.open(atlas_path)

for layer in modified_layers:
    img = Image.alpha_composite(img, layer)

img.save(custom_path)

source_folder = os.path.join(input_folder, args.target_folder)
target_folder = os.path.join(input_folder, args.pkg_name)

pkg_builder.build_standalone_pkg(create_texture_array(source_folder, f"{args.pkg_name}\\"), target_folder + ".pkg")