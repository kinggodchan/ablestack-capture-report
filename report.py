"""구축결과서 서식(PPTX)에 현장 개요, 구성 계획 서식과 화면별 설치 현황을 넣습니다."""
import struct
from pathlib import Path
from unicodedata import east_asian_width
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
from xml.sax.saxutils import escape
from zipfile import ZIP_DEFLATED, ZipFile

P = "http://schemas.openxmlformats.org/presentationml/2006/main"
A = "http://schemas.openxmlformats.org/drawingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"
for prefix, uri in (("p", P), ("a", A), ("r", R)):
    ET.register_namespace(prefix, uri)

# 구축결과서 원본(328 x 226pt) 좌표를 그대로 쓰도록 슬라이드 크기와 단위를 맞춥니다.
SLIDE_W, SLIDE_H = 12192000, 8400585
UNIT = SLIDE_W / 328
FONT = "맑은 고딕"
BLACK, WHITE, GRAY, LINE, RED, HEADER = "000000", "FFFFFF", "808080", "D9D9D9", "C00000", "DAEEF3"
TODO = "(작성 필요)"
LAYOUT = "/ppt/slideLayouts/slideLayout6.xml"
COVER, LOGO_WHITE, LOGO = "/ppt/media/cover.jpeg", "/ppt/media/logo-white.png", "/ppt/media/logo.png"

DEVICE_LABELS = {"cockpit": "Cube", "glue": "Glue", "mold": "Mold", "wall": "Wall"}
INVENTORY_TITLE = "구축 구성 및 캡처 항목"
INVENTORY_COLUMNS = ("구성 요소", "장비명", "IP", "포트", "캡처 항목")
SUBJECTS = {"mold": "Mold(클라우드센터)", "glue": "Glue(스토리지센터)", "wall": "Wall"}
COCKPIT_SCREENS = {"ABLESTACK": "ABLESTACK 메뉴"}
MODE_NAMES = {"STANDALONE": "StandAlone", "HCI": "HCI", "VM": "VM"}
SERVICE_DETAILS = {"cockpit": "운영체제 정보 및 호스트 구성", "glue": "클러스터 상태 및 스토리지 구성",
                   "mold": "등록 자원 및 상태 지표", "wall": "자원별 운영 지표 및 추이"}
SCREEN_DETAILS = {
    "cockpit": {
        "개요": "운영체제, 하드웨어, 호스트 가동 시간",
        "저장소": "디스크, 마운트 지점, 사용량",
        "네트워킹": "인터페이스, IP 주소, 연결 상태",
        "ABLESTACK": "가상 어플라이언스, 클러스터 상태",
        "ABLESTACK 클러스터 요약": "제품 유형, Cube와 Mold 버전, 라이선스 및 클러스터 상태",
        "ABLESTACK 상태 카드": "스토리지 사용량, 호스트 노드 구성, 관리 가상머신의 실행 상태",
    },
    "glue": {
        "대시보드": "클러스터 상태, 용량 및 사용량",
        "클러스터 호스트": "호스트 이름, 역할, 상태",
        "물리 디스크": "장치 이름, 장치 유형, 용량",
        "스토리지 디바이스": "OSD ID, 소속 호스트, 상태",
        "데이터 풀": "풀 이름, 구성, 용량 사용량",
    },
    "mold": {
        "대시보드": "자원 수, 용량 및 사용량 지표",
        "가상머신": "VM 표시 이름, 실행 상태, 할당 자원",
        "가상머신용 네트워크": "네트워크 유형, 상태, CIDR",
        "템플릿": "템플릿 이름, 준비 상태, OS 유형",
        "ISO": "ISO 이름, 준비 상태, OS 유형, 크기",
        "요약": "Zone, Pod, 클러스터 및 호스트",
        "Zone": "Zone 이름, 네트워크 유형, 상태",
        "물리 네트워크 목록": "격리 방식, VLAN/VNI, 소속 Zone",
        "물리 네트워크 Guest": "가상 스위치 라벨, 게스트 네트워크 목록",
        "물리 네트워크 Guest IPv6 접두사": "IPv6 접두사, 할당 현황",
        "물리 네트워크 Management": "네트워크 라벨, 관리 IP 범위",
        "물리 네트워크 Public": "네트워크 라벨, 공용 IP 범위",
        "물리 네트워크 Storage": "네트워크 라벨, 스토리지 IP 범위",
        "Pod": "Pod 이름, 소속 Zone, 상태",
        "클러스터": "클러스터 상태, Zone, Pod",
        "호스트": "호스트 이름, 연결 상태, 소속 클러스터",
        "기본 스토리지": "풀 이름, 상태, 등록 용량",
        "시스템VM": "시스템 VM 유형, 실행 상태, 소속 호스트",
    },
    "wall": {
        "종합 대시보드": "클러스터 자원 사용량, 운영 추이",
        "호스트 종합현황": "호스트별 CPU, 메모리 및 운영 추이",
        "가상머신 종합현황": "가상머신별 CPU, 메모리 및 운영 추이",
    },
}
TERMINAL_TOPICS = {"터미널": "Cube", "SCVM 터미널": "SCVM", "CCVM 터미널": "CCVM"}
TERMINAL_DETAIL = "실행 중인 커널 버전, CloudStack 패키지, CA 인증서 패키지, Java 버전"
SERVICE_NOTES = {
    "cockpit": ("Cube / 호스트 관리", "호스트 화면에 표시된 운영체제 정보와 구성 상태를 확인합니다."),
    "glue": ("Glue / 스토리지 관리", "클러스터와 스토리지의 구성 및 상태를 확인합니다."),
    "mold": ("Mold / 클라우드 관리", "등록된 클라우드 자원과 운영 상태를 확인합니다."),
    "wall": ("Wall / 모니터링", "대시보드에 표시되는 자원 지표와 변화 추이를 확인합니다."),
}
SCHEDULE = (
    ("사전 미팅", (("구축 환경 실사\n- 설치 환경 확인", ""),
                ("장비 구성 확인(서버, 스토리지)", "하드웨어 스펙 확인\n스토리지 구성 확인"),
                ("네트워크 구성 확인(케이블링)", "네트워크 대역 확인"),
                ("작업 환경 확인", "작업자 노트북 확인\n장비별 기술지원 확인"),
                ("구축 항목 및 내용 리뷰", ""))),
    ("서버 구성", (("Cube OS 설치, 네트워크 및 스토리지 설정", ""), ("네트워크 설정", ""),
                ("ABLESTACK 클러스터 구성", ""), ("ABLESTACK VM 세부 설정", ""))),
    ("설치 확인", (("설치 현황 확인 및 구축결과서 작성", ""),)),
)
SERVER_SPEC = "- CPU :\n- Memory :\n- SSD :\n- HDD :\n- NIC :\n- Power :"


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


def u(value):
    return round(value * UNIT)


def attr(text):
    return escape(text, {'"': "&quot;"})


def fitted(text, width, size, minimum):
    # 긴 현장명과 화면 이름은 정해진 폭 안에 들어가도록 글자 크기를 줄입니다.
    units = sum(1 if east_asian_width(c) in {"F", "W"} else 0.6 for c in text) or 1
    return max(minimum, min(size, int(width / 12700 * 100 / units) // 50 * 50))


def run(text, size, bold=False, color=BLACK):
    return (f'<a:r><a:rPr lang="ko-KR" altLang="en-US" sz="{size}" b="{int(bold)}" dirty="0">'
            f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill><a:latin typeface="{FONT}"/>'
            f'<a:ea typeface="{FONT}"/><a:cs typeface="{FONT}"/></a:rPr><a:t>{escape(text)}</a:t></a:r>')


def para(*runs, align="l", margin=0, indent=0, before=0, bullet=None, size=1600):
    props = f'<a:pPr marL="{margin}" indent="{indent}" algn="{align}">'
    if before:
        props += f'<a:spcBef><a:spcPts val="{before}"/></a:spcBef>'
    if bullet:
        props += (f'<a:buClr><a:srgbClr val="{GRAY}"/></a:buClr><a:buFont typeface="Arial"/>'
                  f'<a:buChar char="{bullet}"/>')
    else:
        props += "<a:buNone/>"
    return f'<a:p>{props}</a:pPr>{"".join(runs)}<a:endParaRPr lang="ko-KR" sz="{size}"/></a:p>'


def lines(text, size, bold=False, color=BLACK, align="ctr"):
    return "".join(para(run(line, size, bold, color) if line else "", align=align, size=size)
                   for line in text.split("\n"))


def outline(width, color=BLACK, dash=None):
    if not width:
        return "<a:ln><a:noFill/></a:ln>"
    style = f'<a:prstDash val="{dash}"/>' if dash else ""
    return f'<a:ln w="{width}"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill>{style}</a:ln>'


def fill(color):
    return f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill>' if color else "<a:noFill/>"


def frame(x, y, w, h):
    return f'<a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm>'


class Slide:
    def __init__(self):
        self.shapes = []
        self.images = []

    def next_id(self):
        return len(self.shapes) + 2

    def image(self, part):
        self.images.append(part)
        return f"rId{len(self.images) + 1}"

    def box(self, name, x, y, w, h, body="", color=None, line=0, line_color=BLACK, dash=None,
            anchor="t", inset=True):
        pad = 'lIns="91440" tIns="45720" rIns="91440" bIns="45720"' if inset else 'lIns="0" tIns="0" rIns="0" bIns="0"'
        body = body or '<a:p><a:endParaRPr lang="ko-KR"/></a:p>'
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{self.next_id()}" name="{attr(name)}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr>{frame(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{fill(color)}'
            f'{outline(line, line_color, dash)}</p:spPr><p:txBody><a:bodyPr wrap="square" {pad} anchor="{anchor}" '
            f'rtlCol="0"><a:noAutofit/></a:bodyPr><a:lstStyle/>{body}</p:txBody></p:sp>')

    def picture(self, name, part, x, y, w, h, line=0, descr=""):
        self.shapes.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{self.next_id()}" name="{attr(name)}" descr="{attr(descr)}"/>'
            f'<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill><a:blip r:embed="{self.image(part)}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr>{frame(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
            f'{outline(line, LINE)}</p:spPr></p:pic>')

    def table(self, name, x, y, widths, heights, rows, size=1100):
        # rows의 None은 위 칸과 세로로 병합된 칸입니다.
        border = "".join(f'<a:{side} w="9525"><a:solidFill><a:srgbClr val="{BLACK}"/></a:solidFill></a:{side}>'
                         for side in ("lnL", "lnR", "lnT", "lnB"))
        body = []
        for number, (height, row) in enumerate(zip(heights, rows)):
            cells = []
            for index, cell in enumerate(row):
                if cell is None:
                    cells.append(f'<a:tc vMerge="1"><a:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="ko-KR"/>'
                                 f'</a:p></a:txBody><a:tcPr>{border}</a:tcPr></a:tc>')
                    continue
                cell = cell if isinstance(cell, dict) else {"text": cell}
                span = 1
                while number + span < len(rows) and rows[number + span][index] is None:
                    span += 1
                merged = f' rowSpan="{span}"' if span > 1 else ""
                header = number == 0
                text = lines(cell["text"], size, header or cell.get("bold", False), cell.get("color", BLACK),
                             cell.get("align", "ctr"))
                cells.append(f'<a:tc{merged}><a:txBody><a:bodyPr/><a:lstStyle/>{text}</a:txBody>'
                             f'<a:tcPr marL="45720" marR="45720" marT="22860" marB="22860" anchor="ctr">{border}'
                             f'{fill(HEADER if header else None)}</a:tcPr></a:tc>')
            body.append(f'<a:tr h="{height}">{"".join(cells)}</a:tr>')
        grid = "".join(f'<a:gridCol w="{w}"/>' for w in widths)
        self.shapes.append(
            f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{self.next_id()}" name="{attr(name)}"/>'
            f'<p:cNvGraphicFramePr><a:graphicFrameLocks noGrp="1"/></p:cNvGraphicFramePr><p:nvPr/></p:nvGraphicFramePr>'
            f'<p:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{sum(widths)}" cy="{sum(heights)}"/></p:xfrm>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/table"><a:tbl>'
            f'<a:tblPr firstRow="1"/><a:tblGrid>{grid}</a:tblGrid>{"".join(body)}</a:tbl></a:graphicData></a:graphic>'
            f'</p:graphicFrame>')
        # 원본 결과서처럼 표 바깥쪽을 굵은 선으로 감쌉니다.
        self.box(f"{name} border", x, y, sum(widths), sum(heights), line=38100)

    def document(self):
        return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<p:sld xmlns:a="{A}" xmlns:r="{R}" '
                f'xmlns:p="{P}"><p:cSld><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/>'
                f'</p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/>'
                f'<a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>{"".join(self.shapes)}</p:spTree></p:cSld>'
                f'<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>').encode("utf-8")

    def relationships(self):
        links = [f'<Relationship Id="rId1" Type="{R}/slideLayout" Target="{LAYOUT}"/>']
        links += [f'<Relationship Id="rId{i}" Type="{R}/image" Target="{part}"/>'
                  for i, part in enumerate(self.images, 2)]
        return (f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{REL}">'
                f'{"".join(links)}</Relationships>').encode("utf-8")


def page_slide(number, title):
    # 모든 본문 슬라이드는 제목, 회색 구분선, 하단 로고와 쪽 번호를 같은 위치에 둡니다.
    slide = Slide()
    slide.box("Title", u(8), u(6), u(312), u(17), para(run(title, fitted(title, u(312), 2400, 1500), True)),
              anchor="b", inset=False)
    slide.box("Title bar", u(8.8), u(24), u(311), u(2.4), color=GRAY)
    slide.box("Footer line", u(8.5), u(207.6), u(311), u(0.8), color=GRAY)
    slide.picture("ABLESTACK logo", LOGO, u(13.8), u(210.1), u(30.9), u(10.7), descr="ABLESTACK")
    field = (f'<a:fld id="{{B6F15528-21DE-4FAA-801E-634DDDAF4B2B}}" type="slidenum"><a:rPr lang="en-US" sz="1100" '
             f'b="1"><a:solidFill><a:srgbClr val="{BLACK}"/></a:solidFill><a:latin typeface="{FONT}"/>'
             f'<a:ea typeface="{FONT}"/></a:rPr><a:t>{number}</a:t></a:fld>')
    slide.box("Page number", u(144), u(211), u(40), u(8), para(field, align="ctr", size=1100), anchor="ctr", inset=False)
    return slide


def note(slide, text):
    slide.box("Note", u(16), u(197), u(296), u(8), para(run(text, 1000, color=GRAY), align="r", size=1000),
              anchor="b", inset=False)


def captions(slide, left, right):
    slide.box("Check items", u(16), u(196), u(170), u(9), para(run(left, 1000, color=GRAY), size=1000),
              anchor="b", inset=False)
    slide.box("Capture source", u(186), u(196), u(126), u(9), para(run(right, 1000, color=GRAY), align="r", size=1000),
              anchor="b", inset=False)


def cover(project, mode, operator, date):
    slide = Slide()
    slide.picture("Cover background", COVER, 0, 0, SLIDE_W, SLIDE_H)
    slide.picture("ABLESTACK logo", LOGO_WHITE, u(278.4), u(9.4), u(40), u(10), descr="ABLESTACK")
    title = f"{project} 구축결과서"
    slide.box("Cover subtitle", u(27), u(96), u(280), u(10),
              para(run("클라우드 데이터센터 인프라를 위한 서버가상화 솔루션", 1600, color="DDD9C2")), anchor="b", inset=False)
    slide.box("Cover title", u(27), u(108), u(285), u(33),
              para(run(title, fitted(title, u(285), 3400, 2000), True, WHITE)) +
              para(run(f"(ABLESTACK {mode}식)", 3400, True, WHITE)), inset=False)
    slide.box("Cover tagline", u(27), u(146), u(280), u(9),
              para(run("IT 서비스를 위한 모든 인프라와 애플리케이션을 단일 인프라로 운영", 1450, color=WHITE)), inset=False)
    slide.box("Cover details", u(27), u(188), u(280), u(9),
              para(run(f"작성일 {date}    작업자 {operator or '미기재'}", 1200, color="DDD9C2")), inset=False)
    return slide


def overview_slide(mode, operator, overview):
    slide = page_slide(2, "1. 기본 개요")
    item_margin, bullet_margin = u(14), u(24)

    def item(number, label, value=None):
        runs = [run(f"{number}.", 1300, True, GRAY), run(f"   {label}", 1600, True)]
        if value is not None:
            runs += [run(" : ", 1600, True), run(value or TODO, 1600, True, BLACK if value else RED)]
        return para(*runs, margin=item_margin, indent=-item_margin, before=1100)

    def bullet(text, color=BLACK):
        return para(run(text, 1600, color=color), margin=bullet_margin, indent=-u(5), before=700, bullet="•")

    workers = overview.get("workers") or ([operator] if operator else [])
    body = [item(1, "개요", f"ABLESTACK {MODE_NAMES.get(mode, mode)} 구축사업"),
            item(2, "일정", overview.get("schedule", "")),
            item(3, "장소", overview.get("location", "")),
            item(4, "작업자")]
    body += [bullet(worker) for worker in workers] or [bullet(TODO, RED)]
    body.append(item(5, "내용 요약"))
    body += [bullet(text) for text in ("일정 계획", "구성 계획", "설치 현황")]
    body.append(item(6, "확인 사항"))
    body += [bullet(text) for text in ("구성 환경에 대한 사전 확인", "구성 항목에 대한 최종 리뷰", "구성 일정 결정")]
    slide.box("Overview", u(10), u(32), u(300), u(172), "".join(body), inset=False)
    return slide


def schedule_slide():
    slide = page_slide(3, "2. 일정계획")
    rows = [["구분", "내용", "사전", "1차", "2차", "3차", "설명"]]
    heights = [u(10)]
    for group, tasks in SCHEDULE:
        for index, (task, description) in enumerate(tasks):
            rows.append([group if index == 0 else None, {"text": task, "align": "l"}, "", "", "", "",
                         {"text": description, "align": "l"}])
            heights.append(u(15 if "\n" in task + description else 11))
    slide.table("Schedule", u(10), u(33), [u(w) for w in (34, 100, 20, 20, 20, 20, 94)], heights, rows, size=1050)
    note(slide, "일정 칸에 날짜와 수행 여부(O)를 현장 일정에 맞게 작성합니다.")
    return slide


def drawing_slide(number, title, text):
    slide = page_slide(number, title)
    slide.box("Drawing area", u(16), u(34), u(296), u(160), para(run(text, 1400, color=GRAY), align="ctr", size=1400),
              line=12700, line_color=GRAY, dash="dash", anchor="ctr")
    return slide


def hardware_slide(host_count):
    slide = page_slide(5, "4. 구성 계획(HW)")
    rows = [["품목", "장비명", "사양", "수량", "제공자", "비고"],
            ["SWITCH", "", "", "", "", ""],
            ["서버", "", {"text": SERVER_SPEC, "align": "l"}, str(host_count) if host_count else "", "",
             "ABLESTACK"]]
    slide.table("Hardware", u(10), u(33), [u(w) for w in (28, 60, 112, 22, 34, 52)], [u(10), u(16), u(60)], rows)
    note(slide, "장비명, 사양, 제공자는 현장 장비 기준으로 작성합니다.")
    return slide


def address_slide(hosts, services):
    slide = page_slide(7, "6. 구성 계획(IP)")
    rows = [["구분", "용도", "수량", "IP", "Subnet", "Gateway", "비고"]]
    heights = [u(10)]

    def add(purpose, addresses, count, remark=""):
        group = "ABLESTACK" if len(rows) == 1 else None
        address = "\n".join(addresses) if addresses else {"text": TODO, "color": RED}
        rows.append([group, purpose, f"{count}EA" if count else "", address, "", "", remark])
        heights.append(u(max(12, 5 + 5 * len(addresses))))

    add("HOST 관리", hosts, len(hosts))
    add("IPMI 관리", [], len(hosts))
    mold, wall, glue = (services.get(kind, []) for kind in ("mold", "wall", "glue"))
    if glue:
        add("Glue 관리", glue, len(glue), "스토리지센터 접속")
    if mold:
        add("ABLESTACK 포탈", mold, len(mold), "Mold 접속 및 Wall 접속" if not wall or wall == mold else "Mold 접속")
    if wall and wall != mold:
        add("Wall 모니터링", wall, len(wall), "Wall 접속")
    slide.table("Addresses", u(10), u(33), [u(w) for w in (34, 50, 24, 62, 34, 40, 66)], heights, rows)
    note(slide, "Subnet, Gateway, IPMI 주소는 현장 구성에 맞게 작성합니다.")
    return slide


def inventory_slides(first_number, devices):
    # 장비가 많으면 표를 여러 장으로 나눕니다. Cube 행은 같은 장 안에서 구성 요소 칸을 병합합니다.
    pages, page, height = [], [], 0
    for device in devices:
        lines = max(1, sum(1 if east_asian_width(c) in {"F", "W"} else 0.55 for c in device[4]) / 38)
        row_height = 12 + 5 * int(lines)
        if page and height + row_height > 150:
            pages.append(page)
            page, height = [], 0
        page.append((device, row_height))
        height += row_height
    pages.append(page)
    for index, page in enumerate(pages):
        number = first_number + index
        slide = page_slide(number, f"{number - 1}. {INVENTORY_TITLE}")
        rows, heights = [list(INVENTORY_COLUMNS)], [u(10)]
        previous = None
        for device, row_height in page:
            label = device[0]
            first = label if label != "Cube" or previous != "Cube" else None
            rows.append([first, device[1], device[2], device[3], {"text": device[4], "align": "l"}])
            heights.append(u(row_height))
            previous = label
        slide.table("Inventory", u(10), u(33), [u(w) for w in (34, 60, 52, 26, 136)], heights, rows)
        note(slide, "설정한 장비와 접속 포트, 보고서에 첨부된 캡처 화면입니다.")
        yield slide


def capture_title(row, host_numbers):
    kind, screen = row.get("kind"), row.get("screen")
    if kind == "cockpit":
        label = COCKPIT_SCREENS.get(screen, screen or "개요")
        return f"{host_numbers.get(row['endpoint'], 1)}번 호스트 {label}"
    name = row["name"]
    rest = name.split(" · ", 1)[1] if " · " in name else (screen or "대시보드")
    return f"{SUBJECTS.get(kind, row.get('service', '구성 화면'))} {rest.replace(' · ', ' ')}"


def screen_notes(kind, screen):
    """화면별 (주제, 목적, 확인 항목)입니다. Word 보고서도 같은 설명을 씁니다."""
    terminal = TERMINAL_TOPICS.get(screen) if kind == "cockpit" else None
    if terminal:
        return (f"{terminal} / 패키지 확인", f"{terminal} 터미널에서 시스템 환경과 패키지 설치 내역을 확인합니다.",
                TERMINAL_DETAIL)
    topic, summary = SERVICE_NOTES.get(kind, ("구성 화면", "구성과 운영 상태를 확인합니다."))
    return topic, summary, SCREEN_DETAILS.get(kind, {}).get(screen, SERVICE_DETAILS.get(kind, "구성 및 상태 정보"))


def check_items(row):
    return screen_notes(row.get("kind"), row.get("screen"))[2]


def screenshot(slide, part, png, descr):
    width, height = png_dimensions(png)
    x, y, w, h = u(16), u(31), u(296), u(163)
    scale = min(w / width, h / height)
    fit_w, fit_h = round(width * scale), round(height * scale)
    slide.picture("Capture", part, x + (w - fit_w) // 2, y + (h - fit_h) // 2, fit_w, fit_h, 9525, descr)


def addresses(rows):
    found = {}
    for row in rows:
        host = urlsplit(row["endpoint"]).hostname or row["endpoint"]
        if host not in found.setdefault(row.get("kind"), []):
            found[row.get("kind")].append(host)
    return found


def write_report(folder, project, operator, rows, stamp, evidence=(), *, mode="STANDALONE", devices=(),
                 overview=None):
    date = stamp.split(" ", 1)[0]
    found = addresses(rows)
    hosts = found.get("cockpit", [])
    slides = [(cover(project, mode, operator, date), None), (overview_slide(mode, operator, overview or {}), None),
              (schedule_slide(), None),
              (drawing_slide(4, "3. 아키텍처 구성도", "아키텍처 구성도를 이 영역에 삽입합니다."), None),
              (hardware_slide(len(hosts)), None),
              (drawing_slide(6, "5. 구성 계획(NW)", "네트워크 구성도를 이 영역에 삽입합니다."), None),
              (address_slide(hosts, found), None)]
    if devices:
        slides += [(slide, None) for slide in inventory_slides(len(slides) + 1, devices)]
    host_numbers = {}
    for row in rows:
        if row.get("kind") == "cockpit":
            host_numbers.setdefault(row["endpoint"], len(host_numbers) + 1)
    for row in rows:
        number = len(slides) + 1
        title = f"{number - 1}. 설치 현황(SW) - {capture_title(row, host_numbers)}"
        slide = page_slide(number, title)
        source = f"{row['endpoint']} | {row['time']}"
        if row.get("kind") == "cockpit":
            source = f"{row['name'].split(' · ', 1)[0]} | {source}"
        captions(slide, f"확인 항목 : {check_items(row)}", source)
        if row["status"] == "success":
            png = (folder / row["png"]).read_bytes()
            screenshot(slide, f"/ppt/media/capture{number}.png", png, title)
            slides.append((slide, png))
            continue
        message = (para(run("화면을 캡처하지 못했습니다.", 2000, True, RED), align="ctr", size=2000) +
                   para(run(row.get("reason", ""), 1400), align="ctr", before=1200, size=1400) +
                   para(run(f"{row['endpoint']} | {row['time']}", 1100, color=GRAY), align="ctr", before=900, size=1100))
        slide.box("Capture failure", u(40), u(70), u(248), u(80), message, color="F2F2F2", line=9525,
                  line_color=LINE, anchor="ctr")
        slides.append((slide, None))
    for item in evidence:
        number = len(slides) + 1
        title = f"{number - 1}. 기능 시험({item['category']}) - {item['name']}"
        slide = page_slide(number, title)
        captions(slide, f"현장 기록 : {item['note'] or item['category']}", item["category"])
        png = (folder / item["png"]).read_bytes()
        screenshot(slide, f"/ppt/media/capture{number}.png", png, title)
        slides.append((slide, png))
    return package(folder, slides)


def package(folder, slides):
    path = folder / "report.pptx"
    temp = folder / "report.pptx.part"
    with ZipFile(Path(__file__).with_name("layout.pptx")) as src, ZipFile(temp, "w", ZIP_DEFLATED) as out:
        presentation = ET.fromstring(src.read("ppt/presentation.xml"))
        slide_ids = presentation.find(f"{{{P}}}sldIdLst")
        slide_ids.clear()
        rels = ET.fromstring(src.read("ppt/_rels/presentation.xml.rels"))
        remove_where(rels, lambda n: n.get("Type", "").endswith("/slide"))
        types = ET.fromstring(src.read("[Content_Types].xml"))
        remove_where(types, lambda n: n.get("PartName", "").startswith(("/ppt/slides/", "/ppt/notesSlides/")))
        for filename in src.namelist():
            if filename.startswith(("ppt/slides/", "ppt/notesSlides/")):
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
        for index, (slide, png) in enumerate(slides, 1):
            if png is not None:
                out.writestr(f"ppt/media/capture{index}.png", png, compress_type=0)
            part = f"ppt/slides/slide{index}.xml"
            rid = f"rCapture{index}"
            ET.SubElement(slide_ids, f"{{{P}}}sldId", {"id": str(255 + index), f"{{{R}}}id": rid})
            ET.SubElement(rels, f"{{{REL}}}Relationship", {"Type": R + "/slide", "Target": "/" + part, "Id": rid})
            ET.SubElement(types, f"{{{CT}}}Override", {"PartName": "/" + part,
                          "ContentType": "application/vnd.openxmlformats-officedocument.presentationml.slide+xml"})
            out.writestr(part, slide.document())
            out.writestr(f"ppt/slides/_rels/slide{index}.xml.rels", slide.relationships())
        out.writestr("ppt/presentation.xml", xml(presentation))
        out.writestr("ppt/_rels/presentation.xml.rels", xml(rels))
        out.writestr("[Content_Types].xml", xml(types))
    temp.replace(path)
    return path
