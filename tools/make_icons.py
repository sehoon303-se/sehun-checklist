"""실행체크리스트 체크 PWA 아이콘 생성 (192/512).

버건디(#782E34) 둥근 사각형 배지 위에 크림(#FAF7F2) 체크마크.
maskable 용도로도 쓸 수 있도록 배지와 체크 모두 중앙 80% 안전 영역에 둔다.
"""
from PIL import Image, ImageDraw

CREAM = (250, 247, 242, 255)
BURGUNDY = (120, 46, 52, 255)


def make(size: int) -> Image.Image:
    ss = 4  # 슈퍼샘플링 배율
    S = size * ss
    img = Image.new("RGBA", (S, S), CREAM)
    d = ImageDraw.Draw(img)

    # 바깥 배지: 중앙 84% 크기의 둥근 사각형 (maskable 안전 영역 80%보다 살짝 안쪽 모서리)
    margin = S * 0.08
    badge = [margin, margin, S - margin, S - margin]
    radius = S * 0.20
    d.rounded_rectangle(badge, radius=radius, fill=BURGUNDY)

    # 체크마크 좌표 (배지 기준 상대값)
    def px(fx, fy):
        return (badge[0] + (badge[2] - badge[0]) * fx,
                badge[1] + (badge[3] - badge[1]) * fy)

    p1 = px(0.255, 0.520)
    p2 = px(0.435, 0.690)
    p3 = px(0.755, 0.355)
    w = int(S * 0.085)
    d.line([p1, p2, p3], fill=CREAM, width=w, joint="curve")
    # 둥근 끝/모서리 마감
    for (cx, cy) in (p1, p2, p3):
        r = w / 2 - 1
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=CREAM)

    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.dirname(here)
    for s in (192, 512):
        icon = make(s)
        # 안드로이드 런처가 둥글게 잘라도 여백이 남도록 PNG는 그대로 저장(모서리 크림)
        path = os.path.join(out, f"icon-{s}.png")
        icon.save(path, "PNG", optimize=True)
        print("saved", path, icon.size)
