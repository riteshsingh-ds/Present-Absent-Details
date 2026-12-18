from PIL import Image
import zxingcpp

def make_student_barcode(enrollment):
    code = zxingcpp.create_barcode(str(enrollment), zxingcpp.BarcodeFormat.Code128)
    return Image.fromarray(__import__("numpy").array(code.to_image(scale=3, add_quiet_zones=True)))

def read_barcode(file):
    result = zxingcpp.read_barcode(Image.open(file))
    return result.text.strip().upper() if result else None
