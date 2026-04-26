from PIL import Image, ExifTags, ImageFile

ImageFile.LOAD_TRUNCATED_IMAGES = True


def rational_to_float(value):
    try:
        return float(value[0]) / float(value[1])
    except Exception:
        try:
            return float(value)
        except Exception:
            return None


def convert_decimal_degrees(d, m, s, ref):
    decimal = d + (m / 60.0) + (s / 3600.0)
    if ref in ["S", "W"]:
        decimal *= -1
    return decimal


def make_json_safe(value):
    """
    Convert EXIF values into normal Python values that can be safely
    stored in Flask session / JSON.
    """
    if isinstance(value, bytes):
        return "[Binary data]"

    if isinstance(value, dict):
        return {str(k): make_json_safe(v) for k, v in value.items()}

    if isinstance(value, (list, tuple)):
        return [make_json_safe(v) for v in value]

    # IFDRational and other Pillow special values can usually be turned into float
    try:
        if hasattr(value, "numerator") and hasattr(value, "denominator"):
            return float(value)
    except Exception:
        pass

    if isinstance(value, (str, int, float, bool)) or value is None:
        return value

    return str(value)


def extract_exif(image_path):
    try:
        img = Image.open(image_path)
        exif = img._getexif()
    except Exception:
        return {"error": "Could not open image or unsupported image format."}

    if not exif:
        return {"error": "No EXIF data found in this image."}

    metadata = {
        "Camera Info": {},
        "Image Details": {},
        "Exposure Settings": {},
        "Timing": {},
        "GPS": {}
    }

    gps_raw = {}
    gps_data = {}

    field_groups = {
        "Camera Info": [
            "Make", "Model", "Software", "LensModel"
        ],
        "Image Details": [
            "ExifImageWidth", "ExifImageHeight", "Orientation", "ColorSpace"
        ],
        "Exposure Settings": [
            "ExposureTime", "FNumber", "ISOSpeedRatings", "FocalLength",
            "ShutterSpeedValue", "ApertureValue", "BrightnessValue", "ExposureBiasValue"
        ],
        "Timing": [
            "DateTimeOriginal", "DateTimeDigitized"
        ]
    }

    for tag, value in exif.items():
        tag_name = ExifTags.TAGS.get(tag, tag)

        if tag_name == "MakerNote":
            continue

        if tag_name == "GPSInfo":
            gps_raw = value
            for key, val in value.items():
                readable = ExifTags.GPSTAGS.get(key, key)
                gps_data[readable] = make_json_safe(val)
        else:
            for group_name, fields in field_groups.items():
                if tag_name in fields:
                    metadata[group_name][tag_name] = make_json_safe(value)

    # GPS decimal conversion
    if 2 in gps_raw and 4 in gps_raw:
        try:
            lat_vals = gps_raw[2]
            lon_vals = gps_raw[4]
            lat_ref = gps_raw.get(1, "N")
            lon_ref = gps_raw.get(3, "E")

            lat = convert_decimal_degrees(
                rational_to_float(lat_vals[0]),
                rational_to_float(lat_vals[1]),
                rational_to_float(lat_vals[2]),
                lat_ref
            )

            lon = convert_decimal_degrees(
                rational_to_float(lon_vals[0]),
                rational_to_float(lon_vals[1]),
                rational_to_float(lon_vals[2]),
                lon_ref
            )

            if lat is not None and lon is not None:
                gps_data["LatitudeDecimal"] = lat
                gps_data["LongitudeDecimal"] = lon
                gps_data["GoogleMapsURL"] = f"https://maps.google.com/?q={lat},{lon}"
        except Exception:
            pass

    if not gps_data:
        metadata["GPS"] = {"Info": "No GPS data found in this image."}
    else:
        metadata["GPS"] = make_json_safe(gps_data)

    return make_json_safe(metadata)


def get_key_metadata(metadata):
    if "error" in metadata:
        return {
            "camera_model": "N/A",
            "date_taken": "N/A",
            "exposure": "N/A",
            "iso": "N/A",
            "aperture": "N/A",
            "geolocation": "N/A"
        }

    camera_info = metadata.get("Camera Info", {})
    exposure_info = metadata.get("Exposure Settings", {})
    timing_info = metadata.get("Timing", {})
    gps_info = metadata.get("GPS", {})

    camera_model = camera_info.get("Model", "N/A")
    date_taken = timing_info.get("DateTimeOriginal", "N/A")
    exposure = exposure_info.get("ExposureTime", "N/A")
    iso = exposure_info.get("ISOSpeedRatings", "N/A")
    aperture = exposure_info.get("FNumber", "N/A")

    if "LatitudeDecimal" in gps_info and "LongitudeDecimal" in gps_info:
        geolocation = f"{gps_info['LatitudeDecimal']}, {gps_info['LongitudeDecimal']}"
    else:
        geolocation = "No GPS data"

    return {
        "camera_model": camera_model,
        "date_taken": date_taken,
        "exposure": exposure,
        "iso": iso,
        "aperture": aperture,
        "geolocation": geolocation
    }


def metadata_to_text(metadata):
    if "error" in metadata:
        return metadata["error"]

    lines = []

    for section, items in metadata.items():
        lines.append(section)
        lines.append("-" * len(section))

        for key, value in items.items():
            lines.append(f"{key}: {value}")

        lines.append("")

    return "\n".join(lines)