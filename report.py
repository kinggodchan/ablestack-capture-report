"""기본 슬라이드의 서식을 유지하면서 현장 정보와 PNG를 PPTX에 삽입합니다."""
import struct
from pathlib import Path
from unicodedata import east_asian_width
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
for prefix, uri in (("p", P), ("a", A), ("r", R)):
    ET.register_namespace(prefix, uri)


def xml(element):
    # Office가 패키지 형식 및 관계를 인식하도록 기본 네임스페이스를 지정합니다.
    for uri in (CT, REL):
        if element.tag.startswith("{" + uri + "}"):
            ET.register_namespace("", uri)
            break
    return ET.tostring(element, encoding="utf-8", xml_declaration=True)


def remove_where(parent, predicate):
    for node in list(parent):
        if predicate(node):
            parent.remove(node)


def png_dimensions(png):
    if (len(png) < 45 or not png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")
            or not png.endswith(b"\x00\x00\x00\x00IEND\xaeB\x60\x82")):
        raise ValueError("완전한 PNG 파일을 지정합니다.")
    width, height = struct.unpack(">II", png[16:24])
    if not width or not height:
        raise ValueError("PNG 이미지의 크기를 확인합니다.")
    return width, height


def fit_image(slide, png):
    # 원본 PNG 비율을 보존하면서 슬라이드 안에 맞춥니다.
    width, height = png_dimensions(png)
    scale = min(1192 / width, 548 / height)
    w, h = width * scale, height * scale
    frame = slide.find(f".//{{{P}}}pic/{{{P}}}spPr/{{{A}}}xfrm")
    off, size = frame.find(f"{{{A}}}off"), frame.find(f"{{{A}}}ext")
    for node, key, value in [(off, "x", 44 + (1192-w)/2), (off, "y", 108 + (548-h)/2),
                             (size, "cx", w), (size, "cy", h)]:
        node.set(key, str(round(value * 9525)))
    for crop in slide.iter(f"{{{A}}}srcRect"):
        crop.attrib.clear()


def fill_text(slide, fields):
    for shape in slide.findall(f".//{{{P}}}sp"):
        width = shape.find(f"{{{P}}}spPr/{{{A}}}xfrm/{{{A}}}ext")
        for run in shape.iter(f"{{{A}}}r"):
            node = run.find(f"{{{A}}}t")
            name = (node.text or "")[2:-2]
            if node.text != "{{" + name + "}}" or name not in fields:
                continue
            node.text = fields[name]
            style = run.find(f"{{{A}}}rPr")
            if width is not None and style is not None and style.get("sz"):
                # 긴 현장명, 주소, 비고가 한 줄을 넘지 않도록 폭에 맞춥니다.
                units = sum(1 if east_asian_width(c) in {"F", "W"} else 0.65 for c in node.text)
                if units:
                    max_size = int(width.attrib["cx"]) * 100 / (12700 * units)
                    style.set("sz", str(int(min(int(style.get("sz")), max_size))))


def write_report(folder, project, mode, rows, stamp, evidence=()):
    ok = sum(r["status"] == "success" for r in rows)
    summary = f"자동 캡처 {len(rows)}건   성공 {ok}건   실패 {len(rows)-ok}건"
    if evidence:
        summary += f"   현장 증빙 {len(evidence)}건"
    section = "16. 구성 완료 및 기능 테스트"
    cover = {"PROJECT": project, "MODE": f"{mode} 구성   /   {section}", "DATE": stamp, "SUMMARY": summary}
    slides = [(1, cover, None)]
    for r in rows:
        captured = r["status"] == "success"
        fields = {"KIND": f"{section}   /   설치   /   {r['service']}", "NAME": r["name"],
                  "META": f"{r['endpoint']}     /     {r['time']}", "REASON": r.get("reason", "")}
        if captured:
            fields["META"] += "     /     캡처 성공   /   서비스 상태 담당자 확인"
            slides.append((2, fields, folder / r["png"]))
        else:
            slides.append((3, fields, None))
    for item in evidence:
        fields = {"KIND": f"{section}   /   {item['category']}", "NAME": item["name"], "META": "현장 제출 증빙"}
        if item["note"]:
            fields["META"] += "   /   " + item["note"]
        slides.append((2, fields, folder / item["png"]))
    path = folder / "report.pptx"
    temp = folder / "report.pptx.part"
    with ZipFile(Path(__file__).with_name("layout.pptx")) as src, ZipFile(temp, "w", ZIP_DEFLATED) as out:
        new_index = ET.fromstring(src.read("ppt/presentation.xml"))
        slide_ids = new_index.find(f"{{{P}}}sldIdLst")
        slide_ids.clear()
        rels = ET.fromstring(src.read("ppt/_rels/presentation.xml.rels"))
        remove_where(rels, lambda n: n.get("Type", "").endswith("/slide"))
        types = ET.fromstring(src.read("[Content_Types].xml"))
        remove_where(types, lambda n: n.get("PartName", "").startswith(("/ppt/slides/", "/ppt/notesSlides/")))
        for filename in src.namelist():
            if filename.startswith(("ppt/slides/", "ppt/notesSlides/", "ppt/media/")):
                continue
            if filename not in {"[Content_Types].xml", "ppt/presentation.xml",
                                "ppt/_rels/presentation.xml.rels", "docProps/app.xml"}:
                out.writestr(filename, src.read(filename))
        app = ET.fromstring(src.read("docProps/app.xml"))
        for node in app:
            if node.tag.endswith("}Slides"):
                node.text = str(len(slides))
            if node.tag.endswith("}Notes"):
                node.text = "0"
        out.writestr("docProps/app.xml", xml(app))
        for index, (layout, values, image) in enumerate(slides, 1):
            slide = ET.fromstring(src.read(f"ppt/slides/slide{layout}.xml"))
            fill_text(slide, values)
            links = ET.fromstring(src.read(f"ppt/slides/_rels/slide{layout}.xml.rels"))
            remove_where(links, lambda n: n.get("Type", "").endswith("/notesSlide"))
            if image is not None:
                png = image.read_bytes()
                fit_image(slide, png)
                part = f"ppt/media/capture{index}.png"
                out.writestr(part, png, compress_type=0)
                for link in links:
                    if link.get("Type", "").endswith("/image"):
                        link.set("Target", "/" + part)
            part = f"ppt/slides/slide{index}.xml"
            rid = f"rCapture{index}"
            ET.SubElement(slide_ids, f"{{{P}}}sldId", {"id": str(255 + index), f"{{{R}}}id": rid})
            ET.SubElement(rels, f"{{{REL}}}Relationship", {"Type": R + "/slide", "Target": "/" + part, "Id": rid})
            ET.SubElement(types, f"{{{CT}}}Override", {"PartName": "/" + part,
                          "ContentType": "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"})
            out.writestr(part, xml(slide))
            out.writestr(f"ppt/slides/_rels/slide{index}.xml.rels", xml(links))
        out.writestr("ppt/presentation.xml", xml(new_index))
        out.writestr("ppt/_rels/presentation.xml.rels", xml(rels))
        out.writestr("[Content_Types].xml", xml(types))
    temp.replace(path)
    return path
