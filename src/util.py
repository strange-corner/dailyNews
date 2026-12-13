from datetime import datetime, timedelta
import os
import sys
sys.path.append("src")
import myrequests
from pathlib import Path
import urllib.parse
from PIL import Image

def get_default_issue_date_time() -> datetime:
    return datetime.now() + timedelta(hours=12)


issue_date_time: datetime = get_default_issue_date_time()


def getCreateFolderFromDate(date_time = None):
    """ gibt den Ordner zum Datum zurück, erstellt ihn, falls nötig"""
    if date_time is None:
        date_time = issue_date_time
    folder = date_time.strftime("%y%m_%d")
    os.makedirs(folder, exist_ok=True)
    return folder


def download_image(url):
    image = myrequests.get(url)
    # extract filename from (path from) url:
    image_filenname = Path(urllib.parse.urlparse(url).path).name
    image_filename_unquoted = urllib.parse.unquote(image_filenname)
    image_path = os.path.join(getCreateFolderFromDate(), image_filename_unquoted)
    with open(image_path, 'wb') as f:
        for chunk in image.iter_content():
            f.write(chunk)
    return image_filename_unquoted


def shrink_image(folder: str, filename: str)-> str:
    """
    :param folder: Directory where the image is located
    :param filename: image to shrink
    :return: filename of shrinked image
    """
    MAXWIDTH = 500
    image_path = os.path.join(folder, filename)
    img = Image.open(image_path)
    if img.width > MAXWIDTH:
        if img.has_transparency_data:  # png with alpha cannot be saved as jpg; convert
            img = img.convert("RGB")
        scale = MAXWIDTH / img.width
        img = img.resize((MAXWIDTH, int(img.height * scale)))
        new_filename = _get_image_new_filename_with_suitable_ending(filename)
        img.save(os.path.join(folder, new_filename))
        return new_filename
    return filename

def _get_image_new_filename_with_suitable_ending(filename: str) -> str:
    filename_parts = filename.split('.')
    extension = filename_parts[-1]
    if len(extension) < 3 or len(extension) > 4:
        # bei speziellen Filenamen, z.B. von herisau.ch, wird einfach eine Endung angehängt
        return filename + ".jpg"
    else:
        return "".join(filename_parts[:-1]) + "k." + "jpg"

