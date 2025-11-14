from PIL import Image
import os


def png_to_ico(png_path: str, ico_path: str | None = None, sizes: list[tuple[int, int]] | None = None) -> str:
    """แปลงไฟล์ PNG (หรือรูปอื่นที่ Pillow เปิดได้) เป็น ICO

    :param png_path: path ของไฟล์ภาพต้นทาง เช่น 'database.png'
    :param ico_path: path ของไฟล์ .ico ปลายทาง (ถ้าไม่ระบุ จะใช้ชื่อเดียวกับ png)
    :param sizes: list ของขนาดไอคอน เช่น [(16, 16), (32, 32), (48, 48)]
    :return: path ของไฟล์ .ico ที่สร้าง
    """
    if ico_path is None:
        base, _ = os.path.splitext(png_path)
        ico_path = base + ".ico"

    if sizes is None:
        # ขนาดมาตรฐานที่ Windows รองรับบ่อย
        sizes = [(16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]

    img = Image.open(png_path).convert("RGBA")
    img.save(ico_path, format="ICO", sizes=sizes)
    return ico_path


if __name__ == "__main__":
    # ปรับชื่อไฟล์ตรงนี้ถ้าต้องการใช้รูปอื่น
    src = "database.png"
    dst = "database.ico"

    if not os.path.exists(src):
        raise FileNotFoundError(f"ไม่พบไฟล์ภาพต้นทาง: {src}")

    result = png_to_ico(src, dst)
    print(f"สร้างไฟล์ ICO แล้ว: {result}")
