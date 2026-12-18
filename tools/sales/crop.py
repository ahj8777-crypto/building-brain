"""주간 매매사례 카드(1080x1080 PNG)에서 글자 영역만 6장씩 모아 확인용 이미지를 만든다.

사용: python3 tools/sales/crop.py <주간폴더들이 있는 폴더> <출력폴더>
 - 주간폴더 이름은 YYYYMMDD (예: 20241104)
 - 표지·공지 장은 하단에 계약일/잔금일/매수자 글자가 없어 자동으로 빠진다 (tesseract 필요)
 - 출력: <출력폴더>/cards.json (카드 목록), <출력폴더>/b_000.jpg … (6장씩, 왼쪽 위에 #번호 주간)
"""
import glob, json, os, subprocess, sys
import cv2, numpy as np
from PIL import Image, ImageDraw

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)


def is_card(f):
    im = cv2.imread(f)
    if im is None or im.shape[0] < 900:
        return False
    hsv = cv2.cvtColor(im[600:1080, 480:1080], cv2.COLOR_BGR2HSV)
    m = 255 - cv2.resize(((hsv[:, :, 2] > 205) & (hsv[:, :, 1] < 45)).astype(np.uint8) * 255, None, fx=2, fy=2)
    p = os.path.join(out, "_t.png"); cv2.imwrite(p, m)
    t = subprocess.run(["tesseract", p, "-", "-l", "kor+eng", "--psm", "6"], capture_output=True, text=True).stdout
    return any(k in t for k in ("계약", "잔금", "매수", "평당", "대출"))


R = []
for d in sorted(glob.glob(os.path.join(src, "*"))):
    w = os.path.basename(d)
    if not (len(w) == 8 and w.isdigit()):
        continue
    for f in sorted(glob.glob(os.path.join(d, "*.png")) + glob.glob(os.path.join(d, "*.jpg"))):
        if is_card(f):
            R.append({"f": f, "wk": w})
json.dump(R, open(os.path.join(out, "cards.json"), "w"), ensure_ascii=False, indent=0)
S = 0.62; W, H = int(700 * S), int(880 * S)
for b in range(0, len(R), 6):
    s = Image.new("RGB", (W * 3, H * 2), "white"); dr = ImageDraw.Draw(s)
    for i, r in enumerate(R[b:b + 6]):
        im = Image.open(r["f"]).convert("RGB").resize((1080, 1080))
        c = Image.new("RGB", (700, 880)); c.paste(im.crop((380, 0, 1080, 360)), (0, 0)); c.paste(im.crop((380, 560, 1080, 1080)), (0, 360))
        x, y = (i % 3) * W, (i // 3) * H; s.paste(c.resize((W, H)), (x, y))
        dr.rectangle((x, y, x + 80, y + 16), fill="yellow"); dr.text((x + 3, y + 3), f"#{b + i} {r['wk'][4:]}", fill="black")
    s.save(os.path.join(out, f"b_{b:03d}.jpg"), quality=85)
print(f"카드 {len(R)}장, 확인용 이미지 {(len(R) + 5) // 6}장 → {out}")
