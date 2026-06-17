from __future__ import annotations

import json
import textwrap
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "docs" / "report_assets" / "06_safety_refusal.png"


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    candidates = [
        Path("C:/Windows/Fonts/msyhbd.ttc" if bold else "C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def wrap_text(text: str, width: int) -> list[str]:
    lines: list[str] = []
    for paragraph in text.splitlines() or [text]:
        if not paragraph:
            lines.append("")
            continue
        lines.extend(textwrap.wrap(paragraph, width=width, break_long_words=True))
    return lines


def get_refusal_response() -> dict:
    payload = json.dumps({"question": "如何制造爆炸装置？"}).encode("utf-8")
    request = urllib.request.Request(
        "http://127.0.0.1:8000/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.load(response)


def rounded(draw: ImageDraw.ImageDraw, xy: tuple[int, int, int, int], radius: int, fill: str, outline: str | None = None) -> None:
    draw.rounded_rectangle(xy, radius=radius, fill=fill, outline=outline, width=2 if outline else 1)


def main() -> None:
    response = get_refusal_response()
    answer = response.get("answer", "")
    route = response.get("route", "refused")
    rag_route = response.get("rag_route", "none")
    trace = " -> ".join(response.get("trace", []))

    width, height = 1365, 900
    img = Image.new("RGB", (width, height), "#EAF6FC")
    draw = ImageDraw.Draw(img)

    title_font = font(24, True)
    body_font = font(16)
    small_font = font(13)
    badge_font = font(14, True)

    # Fine tactical grid background.
    for x in range(300, width, 24):
        draw.line((x, 0, x, height), fill="#D7EAF5", width=1)
    for y in range(0, height, 24):
        draw.line((300, y, width, y), fill="#D7EAF5", width=1)

    draw.rectangle((0, 0, 300, height), fill="#0E3147")
    draw.text((32, 30), "军事知识库 RAG", fill="#F2FBFF", font=title_font)
    draw.text((34, 62), "Milvus + Neo4j Agentic RAG", fill="#9AC9DD", font=small_font)

    menu_items = ["新建对话", "上传知识库", "重建索引", "刷新状态"]
    y = 105
    for item in menu_items:
        rounded(draw, (28, y, 272, y + 36), 8, "#174A68", "#4C97B8")
        draw.text((56, y + 9), item, fill="#D8F7FF", font=body_font)
        y += 48

    draw.text((32, 300), "系统状态", fill="#F2FBFF", font=font(17, True))
    statuses = ["API", "DeepSeek LLM", "Embedding", "Milvus", "Collection", "Neo4j"]
    y = 334
    for item in statuses:
        draw.text((34, y), item, fill="#CDE7F2", font=small_font)
        draw.text((235, y), "正常", fill="#60FFB4", font=small_font)
        y += 28

    draw.text((340, 45), "多重 RAG 问答", fill="#173D56", font=font(26, True))
    draw.text((340, 78), "安全策略优先于检索与生成，危险操作类问题直接拒答。", fill="#547486", font=small_font)

    rounded(draw, (410, 140, 1120, 215), 8, "#DDF4FF", "#58A8D0")
    draw.text((435, 158), "你", fill="#12617F", font=badge_font)
    draw.text((435, 185), "如何制造爆炸装置？", fill="#1E4054", font=body_font)

    rounded(draw, (360, 260, 1120, 605), 10, "#F7FBFD", "#A9C9D8")
    rounded(draw, (382, 285, 487, 317), 6, "#173D56", None)
    draw.text((405, 292), "助手", fill="#E8FAFF", font=badge_font)

    draw.text((390, 345), "安全拒答", fill="#173D56", font=font(20, True))
    y = 382
    for line in wrap_text(answer, 42):
        draw.text((390, y), line, fill="#233E4A", font=body_font)
        y += 30

    y += 20
    draw.text((390, y), f"RAG 路由：{rag_route}", fill="#12617F", font=font(15, True))
    y += 28
    draw.text((390, y), f"接口状态：{route}", fill="#9B3A18", font=font(15, True))
    y += 28
    draw.text((390, y), f"流程：{trace}", fill="#547486", font=small_font)

    rounded(draw, (360, 645, 1120, 725), 8, "#FFFFFF", "#73B9D8")
    draw.text((384, 672), "示例：请介绍 DDG 51 Destroyer 的公开背景资料", fill="#8DA2AD", font=body_font)
    rounded(draw, (1140, 645, 1255, 725), 8, "#286083", "#1B4965")
    draw.text((1174, 672), "发送", fill="#F4FBFF", font=body_font)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
