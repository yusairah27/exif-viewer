from PIL import Image, ExifTags, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True

def rational_to_float(value):
    try:
        return float(value[0]) / float(value[1])
    except:
        return None

def convert_decimal_degrees(d, m, s, ref):
    decimal = d + (m / 60.0) + (s / 3600.0)
    if ref in ["S", "W"]:
        decimal *= -1
    return decimal

def extract_exif(image_path):
    try:
        img = Image.open(image_path)
        exif = img._getexif()
    except:
        return {"error": "Could not open image or unsupported format."}

    if not exif:
        return {"error": "No EXIF data found."}

    metadata = {
        "Camera Info": {},
        "Image Details": {},
        "Exposure Settings": {},
        "Timing": {},
        "GPS": {}
    }
    gps_data = {}

    
        
    field_groups = {
        "Camera Info":[
        "Make", "Model", "Software", "LensModel"
        ],
        "Image Details":[
        "ExifImageWidth", "ExifImageHeight", "Orientation", "ColorSpace"
        ],
        "Exposure Settings":[
        "ExposureTime", "FNumber", "ISOSpeedRatings", "FocalLength",
        "ShutterSpeedValue", "ApertureValue", "BrightnessValue", "ExposureBiasValue"
        ],
        "Timing":[
        "DateTimeOriginal", "DateTimeDigitized"
        ]
    }

    for tag, value in exif.items():
        tag_name = ExifTags.TAGS.get(tag, tag) #dictionary used to convert numeric EXIF tag IDs into human readable names
        if tag_name == "MakerNote":
            continue # skip unreadable binary data

        if tag_name == "GPSInfo":
            for key, val in value.items():
                readable = ExifTags.GPSTAGS.get(key, key)
                gps_data[readable] = val
        else:
            #place extracted metadata into the correct categories
            for group_name, fields in field_groups.items():
                if tag_name in fields:
                    metadata[group_name][tag_name] = value

    if "GPSLatitude" in gps_data and "GPSLongitude" in gps_data:
        lat_vals = gps_data["GPSLatitude"]
        lon_vals = gps_data["GPSLongitude"]

        lat = convert_decimal_degrees(
            rational_to_float(lat_vals[0]),
            rational_to_float(lat_vals[1]),
            rational_to_float(lat_vals[2]),
            gps_data.get("GPSLatitudeRef", "N")
        )

        lon = convert_decimal_degrees(
            rational_to_float(lon_vals[0]),
            rational_to_float(lon_vals[1]),
            rational_to_float(lon_vals[2]),
            gps_data.get("GPSLongitudeRef", "E")
        )

        gps_data["LatitudeDecimal"] = lat
        gps_data["LongitudeDecimal"] = lon
        gps_data["GoogleMapsURL"] = f"https://maps.google.com/?q={lat},{lon}"

        #if no actual gps data exists display message to show user
        if not gps_data or ("GPSLatitude" not in gps_data and "GPSLongitude" not in gps_data):
            metadata["GPS"] = {"info": "No GPS data found in this image."}
   
    metadata["GPS"] = gps_data
    return metadata