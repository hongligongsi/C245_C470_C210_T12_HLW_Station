#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
把 U2(HC32F460JETA-LQFP48) 48 脚对照表以矢量图元(RECT+TEXT)写进立创EDA专业版
工程的原理图页里, 生成一个新的 .epro2 文件(原文件不改动).

原理:
  .epro2 是 ZIP, 内含 project2.json 与 *.epru.
  .epru 是"一行一条记录"的操作流: {"type":...,"ticket":N,"id":"..."}||{...}| 
  每个原理图页对应一个 docType=SCH_PAGE 的文档段. 在某页文档段末尾追加
  RECT(单元格边框) / TEXT(文字) 记录, 即相当于在该页新增图元.

用法:
  py add_pin_table.py <源工程解包目录> <对照表.xlsx | pins.json> <输出.epro2>

  说明: 源工程解包目录 = 把原 .epro2 解压后的目录, 里面需有 *.epru 与原始 .epro2
        (脚本会复制原 zip 内所有条目, 仅替换 .epru 后另存为新文件).
"""
import json
import os
import random
import sys
import zipfile

# ---------------------------------------------------------------- 版式参数
FS = 20            # 表格正文字号(原理图单位)
FS_TITLE = 30      # 表标题字号
FS_NOTE = 18       # 脚注字号
ROW_H = 32         # 行高
PAD_L = 8          # 单元格文字左边距
PAD_R = 14         # 单元格文字右边距
PAD_B = 7          # 文字基线距行底

HEADERS = ["脚号", "端口", "网络名", "功能说明", "固件宏"]
KEYS = ["pin", "port", "net", "func", "macro"]

# 目标原理图页(META.title -> 页面文档), 两张 V1.7 图纸共用同一套 MCU 引脚
PAGES = [
    "T12_JBC470-245-210_V1.7-高压版",
    "T12_JBC245-210_V1.7-低压版",
]

TITLE = "U2  HC32F460JETA-LQFP48  48 脚引脚对照表"
NOTE = ("注: 网络名“—”为未命名或未连接; 固件宏定义见 src/board.h。"
        "45 脚 PB8=BEEP、46 脚 PB9=TFT_LED、44 脚 PB11 为复位支路(不是 BEEP)。")


def text_width(s, fs):
    """估算字符串渲染宽度: ASCII 约 0.6 字宽, CJK 全角 1 字宽."""
    w = 0.0
    for ch in str(s):
        w += fs * (1.0 if ord(ch) > 0x2E7F else 0.6)
    return w


def dump(obj):
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":"))


class IdGen:
    """生成不与已有元素冲突的 16 位十六进制 id."""

    def __init__(self, used, seed):
        self.used = used
        self.rng = random.Random(seed)
        self.ticket = 0

    def new_id(self):
        while True:
            v = "%016x" % self.rng.getrandbits(64)
            if v not in self.used:
                self.used.add(v)
                return v


def rect(idg, x1, y1, x2, y2, z, fill=None, stroke=None):
    data = {
        "groupId": "", "locked": False, "zIndex": z,
        "dotX1": round(x1, 1), "dotY1": round(y1, 1),
        "dotX2": round(x2, 1), "dotY2": round(y2, 1),
        "radiusX": 0, "radiusY": 0, "rotation": 0,
        "strokeColor": stroke, "strokeStyle": None,
        "fillColor": fill, "strokeWidth": None, "fillStyle": None,
    }
    head = {"type": "RECT", "ticket": idg.ticket, "id": idg.new_id()}
    idg.ticket += 1
    return dump(head) + "||" + dump(data) + "|"


def text(idg, x, y, value, fs, z, color="#000000"):
    data = {
        "groupId": "", "locked": False, "zIndex": z,
        "x": round(x, 1), "y": round(y, 1), "rotation": 0,
        "value": value, "color": color, "fillColor": None,
        "fontFamily": "微软雅黑", "fontSize": fs,
        "strikeout": None, "underline": None, "italic": None,
        "fontWeight": None, "align": None, "version": "2.0",
    }
    head = {"type": "TEXT", "ticket": idg.ticket, "id": idg.new_id()}
    idg.ticket += 1
    return dump(head) + "||" + dump(data) + "|"


def build_table(rows, idg, x0, y_top, z_base):
    """在 (x0, y_top) 左上角画表, 返回 (追加的记录行列表, 表底 y)."""
    # --- 计算列宽(表头与内容取大者, 再留边距)
    widths = []
    for k, h in zip(KEYS, HEADERS):
        w = text_width(h, FS)
        for r in rows:
            w = max(w, text_width(r[k], FS))
        widths.append(round(w + PAD_L + PAD_R))

    cols = []            # 每列左边界 x
    cx = x0
    for w in widths:
        cols.append(cx)
        cx += w
    x_right = cx

    out = []
    n_rows = len(rows) + 1            # 含表头
    y_bot = y_top + n_rows * ROW_H

    # --- 表头底色(先画, zIndex 低于文字)
    out.append(rect(idg, x0, y_top, x_right, y_top + ROW_H,
                    z_base, fill="#E8EEF7"))

    # --- 网格: 每格一个 RECT(共用边重合, 最稳妥)
    for i in range(n_rows):
        y1 = y_top + i * ROW_H
        y2 = y1 + ROW_H
        for j in range(len(HEADERS)):
            out.append(rect(idg, cols[j], y1, cols[j] + widths[j], y2,
                            z_base + 1))

    # --- 文字: x=左对齐, y=行底向上 PAD_B(该 EDA 的 TEXT 以左下角为锚点)
    z_text = z_base + 100
    for j, h in enumerate(HEADERS):
        out.append(text(idg, cols[j] + PAD_L, y_top + ROW_H - PAD_B, h, FS, z_text))
        z_text += 1
    for i, r in enumerate(rows):
        yb = y_top + (i + 1) * ROW_H + ROW_H - PAD_B
        for j, k in enumerate(KEYS):
            val = r[k]
            x = cols[j] + PAD_L
            if k == "pin":                       # 脚号居中
                x = cols[j] + (widths[j] - text_width(val, FS)) / 2
            out.append(text(idg, x, yb, str(val), FS, z_text))
            z_text += 1

    return out, y_bot, widths, x_right


def load_rows(path):
    """读取 48 脚素材: 支持 .xlsx(docs/U2_48脚对照表.xlsx) 或 .json 数组."""
    if not path.lower().endswith(".xlsx"):
        return json.load(open(path, encoding="utf-8"))

    # 直接读 xlsx 的 sharedStrings 与 sheet1, 避免引入第三方依赖
    import re
    import xml.etree.ElementTree as ET

    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(path) as z:
        ss_xml = z.read("xl/sharedStrings.xml")
        sh_xml = z.read("xl/worksheets/sheet1.xml")
    shared = []
    for si in ET.fromstring(ss_xml).findall("m:si", ns):
        shared.append("".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))

    def col_letters(ref):
        return re.match(r"[A-Z]+", ref).group(0)

    rows = []
    sheet = ET.fromstring(sh_xml)
    for row in sheet.find("m:sheetData", ns).findall("m:row", ns):
        vals = {}
        for c in row.findall("m:c", ns):
            t = c.get("t")
            v = c.find("m:v", ns)
            if v is None:
                is_ = c.find("m:is", ns)
                txt = "".join(x.text or "" for x in is_.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")) if is_ is not None else ""
            else:
                txt = shared[int(v.text)] if t == "s" else v.text
            vals[col_letters(c.get("r"))] = txt
        a = vals.get("A", "").strip()
        if a.isdigit() and 1 <= int(a) <= 48:          # 仅取 1..48 号数据行, 跳过表头与脚注
            rows.append({"pin": int(a), "port": vals.get("B", ""), "net": vals.get("C", ""),
                         "func": vals.get("D", ""), "macro": vals.get("E", "")})
    rows.sort(key=lambda r: r["pin"])
    return rows


def main(pkg_dir, pins_path, out_epro2):
    rows = load_rows(pins_path)
    assert len(rows) == 48, len(rows)

    epru_name = [f for f in os.listdir(pkg_dir) if f.endswith(".epru")][0]
    epru_path = os.path.join(pkg_dir, epru_name)
    orig = open(epru_path, encoding="utf-8").read().split("\n")
    # 末尾可能有空行(原文件以 \n 结尾)
    trailing_empty = orig and orig[-1] == ""
    if trailing_empty:
        orig = orig[:-1]

    # 已有 id / ticket, 保证唯一
    used_ids = set()
    max_ticket = 0
    for l in orig:
        if not l.startswith("{"):
            continue
        h = l.split("||", 1)[0]
        try:
            ho = json.loads(h)
        except Exception:
            continue
        if isinstance(ho.get("id"), str) and not ho["id"].startswith("["):
            used_ids.add(ho["id"])
        if isinstance(ho.get("ticket"), int):
            max_ticket = max(max_ticket, ho["ticket"])

    heads = [i for i, l in enumerate(orig) if l.startswith('{"type":"DOCHEAD"')]
    heads.append(len(orig))

    idg = IdGen(used_ids, 20261231)
    idg.ticket = max_ticket + 1

    # 先构建好每页要插入的记录(统一 ticket 序列), 再按页插入
    per_page = {}      # 文档序号 -> (插入行列表, 摘要)
    for k in range(len(heads) - 1):
        seg = orig[heads[k]:heads[k + 1]]
        # 只要 SCH_PAGE(图纸页) 文档; 同名的 SCH 文档只是容器, 不含图元
        try:
            if json.loads(seg[0].split("||", 1)[1].rstrip("|")).get("docType") != "SCH_PAGE":
                continue
        except Exception:
            continue
        title = None
        for l in seg:
            if '"type":"META"' in l and '"title"' in l:
                try:
                    title = json.loads(l.split("||", 1)[1].rstrip("|")).get("title")
                except Exception:
                    pass
                if title:
                    break
        if title not in PAGES:
            continue
        # 内容包围盒(不含游离 ATTR), 用于选空白区域
        xs, ys = [], []
        for l in seg:
            if "||" not in l:
                continue
            h, s = l.split("||", 1)
            if not s.startswith("{"):
                continue
            ho = json.loads(h)
            if ho.get("type") not in ("TEXT", "RECT", "WIRE", "ELE_PLACEHOLDER",
                                      "COMPONENT", "LINE"):
                continue
            so = json.loads(s.rstrip("|"))
            for xk, yk in (("x", "y"), ("dotX1", "dotY1"), ("dotX2", "dotY2"),
                           ("startX", "startY"), ("endX", "endY")):
                if isinstance(so.get(xk), (int, float)) and isinstance(so.get(yk), (int, float)):
                    xs.append(so[xk])
                    ys.append(so[yk])
        bx0, bx1, by0, by1 = min(xs), max(xs), min(ys), max(ys)

        # 放在电路下方空白处: 左对齐内容左边界, 顶边在内容底部以下 80
        x0 = bx0
        y_title = by1 + 80 + FS_TITLE           # 标题基线
        y_top = y_title + 16                    # 表顶

        z_base = 5000
        lines = []
        lines.append(text(idg, x0, y_title, TITLE, FS_TITLE, z_base + 200))
        table_lines, y_bot, widths, x_right = build_table(rows, idg, x0, y_top, z_base)
        lines += table_lines
        lines.append(text(idg, x0, y_bot + 40, NOTE, FS_NOTE, z_base + 200))

        per_page[k] = (lines, {
            "title": title, "bbox": (bx0, bx1, by0, by1),
            "table": (x0, y_top, x_right, y_bot), "widths": widths,
        })

    # 从后往前插入, 不影响前面的行号
    new_lines = list(orig)
    for k in sorted(per_page, reverse=True):
        lines = per_page[k][0]
        # 找到该页文档段的真实结尾(下一个 DOCHEAD 的位置, 已含在 heads 中)
        end = heads[k + 1]
        new_lines[end:end] = lines

    # 写回 .epru 文本
    payload = "\n".join(new_lines) + "\n"

    # 重新打包 .epro2: 复制原 zip 内全部条目, 仅替换 .epru
    src_epro2 = None
    for name in os.listdir(pkg_dir):
        if name.endswith(".epro2"):
            src_epro2 = os.path.join(pkg_dir, name)
    if src_epro2 is None:                      # 解包目录里没有原 zip 时, 由调用方复制
        raise SystemExit("找不到源 .epro2, 请把它放到解包目录下")

    with zipfile.ZipFile(src_epro2) as zin, zipfile.ZipFile(out_epro2, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename.endswith(".epru"):
                data = payload.encode("utf-8")
            zi = zipfile.ZipInfo(item.filename, date_time=item.date_time)
            zi.compress_type = item.compress_type
            zi.external_attr = item.external_attr
            zout.writestr(zi, data)

    for k in sorted(per_page):
        info = per_page[k][1]
        print("page:", info["title"], "bbox", info["bbox"],
              "table", info["table"], "widths", info["widths"],
              "records+", len(per_page[k][0]))
    print("written", out_epro2, os.path.getsize(out_epro2), "bytes")


if __name__ == "__main__":
    main(*sys.argv[1:4])
