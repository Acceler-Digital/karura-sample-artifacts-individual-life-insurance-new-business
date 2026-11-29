"""C4モデル レベル2の図(.drawio.svg)で、線と箱がつながっていることを確かめる。

- すべての線の始点と終点が、図の中の要素か枠につながっている
- どの要素(人・コンテナ・データストア・外部システム)にも、自分か、自分を囲む枠に線がある

図のデータ(ルートの<svg>のcontent属性)は、圧縮されていても読む。標準ライブラリだけで動く。

使い方: python3 .claude/skills/d3-c4-level2-container/find-unconnected-lines-and-boxes.py [図のパス]
図のパスを省くと、docs/D3.system-design/c4-level2-container.drawio.svgを確かめる。
問題があれば一覧を出してexit 1で終わる。
"""
import base64
import html
import re
import sys
import zlib
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote

REPO = Path(__file__).resolve().parents[3]
DEFAULT = REPO / "docs" / "D3.system-design" / "c4-level2-container.drawio.svg"
ELEMENT_ID = re.compile(r"^(act|cnt|ext)\d+$")


def load_model(path):
    """ルートの<svg>のcontent属性から<mxGraphModel>を取り出す。圧縮されていれば展開する。"""
    content = ET.parse(path).getroot().get("content")
    if not content:
        sys.exit(f"{path}: content属性に図のデータがありません")
    diagram = ET.fromstring(content).find("diagram")
    model = diagram.find("mxGraphModel")
    if model is None:
        raw = zlib.decompress(base64.b64decode(diagram.text.strip()), -15)
        model = ET.fromstring(unquote(raw.decode("utf-8")))
    return model


def label(cell):
    if cell is None:
        return "?"
    value = re.sub(r"<br\s*/?>", " ", cell.get("value") or "")
    return html.unescape(re.sub(r"<[^>]+>", "", value)).strip()


def main():
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    cells = {c.get("id"): c for c in load_model(path).iter("mxCell")}
    edges = [c for c in cells.values() if c.get("edge") == "1"]
    # 線の子セル(線に載せたラベル)は箱として扱わない
    edge_ids = {e.get("id") for e in edges}
    boxes = {i: c for i, c in cells.items()
             if c.get("vertex") == "1" and c.get("parent") not in edge_ids}

    def rect(cell_id):
        """箱の絶対座標。draw.ioでグループにすると子の座標は親からの相対になるため、親をたどって足す。"""
        g = boxes[cell_id].find("mxGeometry")
        x, y = float(g.get("x", 0)), float(g.get("y", 0))
        parent = boxes[cell_id].get("parent")
        if parent in boxes:
            px, py, _, _ = rect(parent)
            x, y = x + px, y + py
        return x, y, x + float(g.get("width", 0)), y + float(g.get("height", 0))

    problems = []
    linked = set()
    for e in edges:
        source, target = e.get("source"), e.get("target")
        for end, ref in (("始点", source), ("終点", target)):
            if ref in boxes:
                linked.add(ref)
            else:
                problems.append(
                    f"線{e.get('id')}({label(cells.get(source))} → {label(cells.get(target))})"
                    f"「{label(e)}」の{end}が箱につながっていない")

    frames = [i for i in boxes if not ELEMENT_ID.match(i)]
    for i in boxes:
        if not ELEMENT_ID.match(i) or i in linked:
            continue
        x1, y1, x2, y2 = rect(i)
        enclosing = [f for f in frames
                     if f in linked and rect(f)[0] <= x1 and rect(f)[1] <= y1
                     and x2 <= rect(f)[2] and y2 <= rect(f)[3]]
        if not enclosing:
            problems.append(f"要素{i}「{label(boxes[i])}」に、自分にも囲む枠にも線が無い")

    if problems:
        print(f"{path}: {len(problems)}件")
        for p in problems:
            print(f"  {p}")
        sys.exit(1)
    elements = sum(1 for i in boxes if ELEMENT_ID.match(i))
    print(f"{path}: 問題なし(要素{elements}・線{len(edges)})")


if __name__ == "__main__":
    main()
