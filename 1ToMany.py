import pandas as pd
from typing import List, Optional

SUPPLIER_V = "EXPONDO POLSKA SP. Z O.O. SP. K"

# 映射：Container Size -> E列文本
CONTAINER_SIZE_MAP = {
    "40HC": "00000100 Fracht 40 HC - Freight 40 HQ",
    "20GP": "00000101 Fracht 20 FT - Freight 20 GP",
}

# 固定费用行文案
LINE_DEMURRAGE = "00000800 Opłata demurrage import - Destination Merged Detention Demurrage"
LINE_ISPS      = "00000102 Portowy dodatek bezpieczenstwa - ISPS port security surcharge"
LINE_THC       = "00000103 THC w porcie docelowym - THC at port of destination"
LINE_ROAD      = "00000104 Dostawa drogowa - Road delivery"
LINE_RELEASE   = "00000105 Oplata za zwolnienie kontenera - Container release fee"
LINE_ADMIN     = "00000106 Oplata administracyjna - Administration fee"


def excel_col_to_index(col: str) -> int:
    """将 Excel 列名（如 'A','AF','BQ'）转换为 1-based 列号"""
    col = col.strip().upper()
    n = 0
    for ch in col:
        n = n * 26 + (ord(ch) - ord('A') + 1)
    return n


def index_to_excel_col(idx: int) -> str:
    """将 1-based 列号转换为 Excel 列名"""
    s = []
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        s.append(chr(rem + ord('A')))
    return "".join(reversed(s))


def gen_cols_upto(last_col: str) -> List[str]:
    n = excel_col_to_index(last_col)
    return [index_to_excel_col(i) for i in range(1, n + 1)]


def unique_preserve_order(seq: List) -> List:
    """对序列去重，保留首次出现顺序（元素需可哈希）"""
    seen = set()
    res = []
    for x in seq:
        if x not in seen:
            seen.add(x)
            res.append(x)
    return res


def format_dates_join(series: pd.Series) -> str:
    """
    将日期序列规范化为 dd/mm/yyyy 字符串。
    - 先解析为日期（coerce）
    - 去除空值
    - 去重保序
    - 使用 ', ' 连接
    """
    if series is None or len(series) == 0:
        return ""
    dt = pd.to_datetime(series, errors="coerce").dropna()
    if dt.empty:
        return ""
    # 保序去重（按日期值）
    # 转成日期字符串后再去重，以最终显示字符串为准
    formatted = [d.strftime("%d/%m/%Y") for d in dt]
    return ", ".join(unique_preserve_order(formatted))


def build_coupa_template_1tomany_to_1to1(
    input_file: str = "result.xlsx",
    output_file: str = "coupa_template.xlsx",
    sheet_name_in: str = "1ToMany",
    sheet_name_out: str = "1To1",
):
    # 读取
    df = pd.read_excel(input_file, sheet_name=sheet_name_in)

    # 需要的列容错处理（缺失则补空）
    needed_cols = [
        "House Bill / Order Code",
        "Container / Package ID",
        "Container Size",
        "Vessel",
        "Actual Departure from Port/Terminal",
        "Actual Arrival at Port/Terminal",
        "Estimated Arrival at Port/Terminal",
        "Estimated Customer Delivery",
        "Last Event",
        "Origin Port",
        "Destination Port",
    ]
    for c in needed_cols:
        if c not in df.columns:
            df[c] = pd.NA

    # 输出列：A 到 BQ
    columns = gen_cols_upto("BQ")
    col_idx = {c: i for i, c in enumerate(columns)}  # 字母 -> 索引

    out_rows: List[List] = []

    # 按 House Bill / Order Code 分组（包含空值分组）
    for hb_value, group in df.groupby("House Bill / Order Code", dropna=False):
        # group 预处理
        # 唯一 Container / Package ID（排除空）
        container_ids = group["Container / Package ID"].dropna()
        unique_ids = list(pd.unique(container_ids))
        N = len(unique_ids)

        # Header 行字段
        vessel_first = group["Vessel"].dropna().astype(str)
        vessel_val = vessel_first.iloc[0] if not vessel_first.empty else ""

        # Header: A, D, G, J, L, M, AB, AF, AG, AH
        header = [""] * len(columns)
        header[col_idx["A"]]  = "Requisition"
        header[col_idx["D"]]  = "yes"
        header[col_idx["G"]]  = "supply chain"
        header[col_idx["J"]]  = "d.cavanagh"
        header[col_idx["L"]]  = "EXPONDO POLAND"
        header[col_idx["M"]]  = "120750"
        header[col_idx["AB"]] = "Shipment"
        header[col_idx["AF"]] = vessel_val
        header[col_idx["AG"]] = "" if pd.isna(hb_value) else str(hb_value)
        header[col_idx["AH"]] = str(N)

        out_rows.append(header)

        # 组级日期（用于每个容器对应的“首批 N 行”的 BC/BD/BE）
        # BC: Actual Departure（可能多值）
        bc_joined = format_dates_join(group["Actual Departure from Port/Terminal"])

        # BD: 优先 Actual Arrival，空则用 Estimated Arrival（按行回退后再聚合）
        arrival_eff = group["Actual Arrival at Port/Terminal"].combine_first(
            group["Estimated Arrival at Port/Terminal"]
        )
        bd_joined = format_dates_join(arrival_eff)

        # BE: Estimated Customer Delivery
        be_joined = format_dates_join(group["Estimated Customer Delivery"])

        # 第一批 N 行（C=1..N）：每个 unique Container / Package ID 一行
        seq = 0
        for cid in unique_ids:
            seq += 1
            sub = group[group["Container / Package ID"] == cid]

            # 该容器的维度信息
            csize = sub["Container Size"].dropna().astype(str)
            csize_val = csize.iloc[0] if not csize.empty else ""

            last_events = sub["Last Event"].dropna().astype(str).str.strip().tolist()
            last_event_joined = ", ".join(unique_preserve_order(last_events)) if last_events else ""

            origin_first = sub["Origin Port"].dropna().astype(str)
            origin_val = origin_first.iloc[0] if not origin_first.empty else ""

            dest_first = sub["Destination Port"].dropna().astype(str)
            dest_val = dest_first.iloc[0] if not dest_first.empty else ""

            row = [""] * len(columns)
            row[col_idx["A"]]  = "Requisition Line"
            row[col_idx["C"]]  = str(seq)
            # E 列根据该容器尺寸映射
            row[col_idx["E"]]  = CONTAINER_SIZE_MAP.get(csize_val.strip(), "")
            row[col_idx["V"]]  = SUPPLIER_V
            row[col_idx["Y"]]  = "25"
            row[col_idx["AB"]] = "25"
            # 组级日期（拼接好的字符串，dd/mm/yyyy，多个值以“, ”分隔）
            row[col_idx["BC"]] = bc_joined
            row[col_idx["BD"]] = bd_joined
            row[col_idx["BE"]] = be_joined
            # 该容器对应的字段
            row[col_idx["BL"]] = csize_val
            row[col_idx["BM"]] = last_event_joined
            row[col_idx["BN"]] = origin_val
            row[col_idx["BO"]] = dest_val
            row[col_idx["BQ"]] = cid

            out_rows.append(row)

        # 第二批 N 行（Demurrage，I=1）
        for _ in range(N):
            seq += 1
            row = [""] * len(columns)
            row[col_idx["A"]]  = "Requisition Line"
            row[col_idx["C"]]  = str(seq)
            row[col_idx["E"]]  = LINE_DEMURRAGE
            row[col_idx["I"]]  = "1"
            row[col_idx["V"]]  = SUPPLIER_V
            row[col_idx["Y"]]  = "25"
            row[col_idx["AB"]] = "25"
            out_rows.append(row)

        # 追加 5 行固定费用
        # 1) ISPS（I=N）
        seq += 1
        row = [""] * len(columns)
        row[col_idx["A"]]  = "Requisition Line"
        row[col_idx["C"]]  = str(seq)
        row[col_idx["E"]]  = LINE_ISPS
        row[col_idx["I"]]  = str(N)
        row[col_idx["V"]]  = SUPPLIER_V
        row[col_idx["Y"]]  = "25"
        row[col_idx["AB"]] = "25"
        out_rows.append(row)

        # 2) THC（I=N）
        seq += 1
        row = [""] * len(columns)
        row[col_idx["A"]]  = "Requisition Line"
        row[col_idx["C"]]  = str(seq)
        row[col_idx["E"]]  = LINE_THC
        row[col_idx["I"]]  = str(N)
        row[col_idx["V"]]  = SUPPLIER_V
        row[col_idx["Y"]]  = "25"
        row[col_idx["AB"]] = "25"
        out_rows.append(row)

        # 3) Road delivery（无 I）
        seq += 1
        row = [""] * len(columns)
        row[col_idx["A"]]  = "Requisition Line"
        row[col_idx["C"]]  = str(seq)
        row[col_idx["E"]]  = LINE_ROAD
        row[col_idx["V"]]  = SUPPLIER_V
        row[col_idx["Y"]]  = "25"
        row[col_idx["AB"]] = "25"
        out_rows.append(row)

        # 4) Container release fee（I=1）
        seq += 1
        row = [""] * len(columns)
        row[col_idx["A"]]  = "Requisition Line"
        row[col_idx["C"]]  = str(seq)
        row[col_idx["E"]]  = LINE_RELEASE
        row[col_idx["I"]]  = "1"
        row[col_idx["V"]]  = SUPPLIER_V
        row[col_idx["Y"]]  = "25"
        row[col_idx["AB"]] = "25"
        out_rows.append(row)

        # 5) Administration fee（I=1）
        seq += 1
        row = [""] * len(columns)
        row[col_idx["A"]]  = "Requisition Line"
        row[col_idx["C"]]  = str(seq)
        row[col_idx["E"]]  = LINE_ADMIN
        row[col_idx["I"]]  = "1"
        row[col_idx["V"]]  = SUPPLIER_V
        row[col_idx["Y"]]  = "25"
        row[col_idx["AB"]] = "25"
        out_rows.append(row)

    # 输出到 Excel（写入 1To1 标签页）
    out_df = pd.DataFrame(out_rows, columns=columns)

    with pd.ExcelWriter(output_file, engine="xlsxwriter") as writer:
        out_df.to_excel(writer, index=False, sheet_name=sheet_name_out)
        ws = writer.sheets[sheet_name_out]
        # 适度设置列宽，便于查看
        ws.set_column(excel_col_to_index("A")-1,  excel_col_to_index("A")-1,  18)  # A
        ws.set_column(excel_col_to_index("C")-1,  excel_col_to_index("C")-1,  6)   # C
        ws.set_column(excel_col_to_index("E")-1,  excel_col_to_index("E")-1,  60)  # E
        ws.set_column(excel_col_to_index("I")-1,  excel_col_to_index("I")-1,  8)   # I
        ws.set_column(excel_col_to_index("V")-1,  excel_col_to_index("V")-1,  38)  # V
        ws.set_column(excel_col_to_index("Y")-1,  excel_col_to_index("Y")-1,  8)   # Y
        ws.set_column(excel_col_to_index("AB")-1, excel_col_to_index("AB")-1, 8)   # AB
        ws.set_column(excel_col_to_index("AF")-1, excel_col_to_index("AH")-1, 16)  # AF-AH
        ws.set_column(excel_col_to_index("BC")-1, excel_col_to_index("BE")-1, 24)  # BC-BE
        ws.set_column(excel_col_to_index("BL")-1, excel_col_to_index("BQ")-1, 18)  # BL-BQ

    print(f"完成：已写入 {output_file} 的工作表“{sheet_name_out}”。")


# 使用方法
build_coupa_template_1tomany_to_1to1(
    input_file="/Users/fengxin/Downloads/result_july_20250901.xlsx",
    output_file="/Users/fengxin/Downloads/requisitions_1toMany_20250901.xlsx",
    sheet_name_in="1ToMany",
    sheet_name_out="1ToMany",
)