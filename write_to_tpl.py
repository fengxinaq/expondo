# Converts 1To1 shipments from result.xlsx into Coupa requisitions via running cutting_out_POs.py
import pandas as pd
from typing import List, Optional
from datetime import datetime

def build_coupa_template(
    input_file: str = "result.xlsx",
    output_file: str = "coupa_template.xlsx",
    sheet_name_in: str = "1To1",
    sheet_name_out: str = "1To1"
):
    # 1) 读取源数据
    df = pd.read_excel(input_file, sheet_name=sheet_name_in)

    # 2) 需要用到的输入字段名称（容错：若缺少会返回空）
    fields_needed = [
        'Container / Package ID', 'Vessel', 'House Bill / Order Code', 'Container Size',
        'Actual Departure from Port/Terminal', 'Actual Arrival at Port/Terminal',
        'Estimated Arrival at Port/Terminal', 'Estimated Customer Delivery',
        'Last Event', 'Origin Port', 'Destination Port'
    ]
    for col in fields_needed:
        if col not in df.columns:
            df[col] = pd.NA

    # 3) 将源数据的日期列尽量解析为日期（对后续写入 Excel 为日期类型很重要）
    date_cols_in = [
        'Actual Departure from Port/Terminal',
        'Actual Arrival at Port/Terminal',
        'Estimated Arrival at Port/Terminal',
        'Estimated Customer Delivery',
    ]
    for c in date_cols_in:
        df[c] = pd.to_datetime(df[c], errors='coerce')

    # 4) 输出列（A 到 BQ）
    columns: List[str] = [
        'A','B','C','D','E','F','G','H','I','J','K','L','M','N','O','P','Q','R','S','T','U','V',
        'W','X','Y','Z','AA','AB','AC','AD','AE','AF','AG','AH','AI','AJ','AK','AL','AM','AN','AO',
        'AP','AQ','AR','AS','AT','AU','AV','AW','AX','AY','AZ','BA','BB','BC','BD','BE','BF','BG',
        'BH','BI','BJ','BK','BL','BM','BN','BO','BP','BQ'
    ]

    # 5) 容器尺寸映射（E 列）
    container_size_map = {
        '40HC': '00000100 Fracht 40 HC - Freight 40 HQ',
        '20GP': '00000101 Fracht 20 FT - Freight 20 GP',
    }

    SUPPLIER_V = "EXPONDO POLSKA SP. Z O.O. SP. K"

    def first_non_null(group: pd.DataFrame, col: str):
        s = group[col].dropna()
        return s.iloc[0] if len(s) else None

    def to_pydate(x: Optional[pd.Timestamp]) -> Optional[datetime]:
        if pd.isna(x):
            return None
        if isinstance(x, pd.Timestamp):
            return x.to_pydatetime()
        parsed = pd.to_datetime(x, errors='coerce')
        return parsed.to_pydatetime() if pd.notna(parsed) else None

    def make_empty_row():
        return [''] * len(columns)

    def make_simple_line(seq_no: int, e_text: str, set_i: bool = True):
        """
        构造你要求的固定 Requisition Line 行：
        - A='Requisition Line'
        - C=<seq_no>
        - E=<e_text>
        - I='1'（若 set_i=True）
        - V=EXPONDO POLSKA SP. Z O.O. SP. K
        - Y=25, AB=25
        """
        row = make_empty_row()
        row[0]  = "Requisition Line"   # A
        row[2]  = str(seq_no)          # C
        row[4]  = e_text               # E
        if set_i:
            row[8] = "1"               # I
        row[21] = SUPPLIER_V           # V
        row[24] = "25"                 # Y
        row[27] = "25"                 # AB
        return row

    out_rows = []

    # 6) 按 Container / Package ID 分组（包含空值分组）
    for container_id, group in df.groupby('Container / Package ID', dropna=False):
        vessel = first_non_null(group, 'Vessel')

        # AG 列：该组所有 House Bill / Order Code，去重保序，用 ", " 连接
        hb_series = group['House Bill / Order Code'].dropna().astype(str).str.strip()
        house_bills_joined = ", ".join(pd.unique(hb_series))

        container_size = first_non_null(group, 'Container Size')
        actual_depart = first_non_null(group, 'Actual Departure from Port/Terminal')
        actual_arrive = first_non_null(group, 'Actual Arrival at Port/Terminal')
        est_arrive    = first_non_null(group, 'Estimated Arrival at Port/Terminal')
        est_cust      = first_non_null(group, 'Estimated Customer Delivery')
        last_event    = first_non_null(group, 'Last Event')
        origin_port   = first_non_null(group, 'Origin Port')
        dest_port     = first_non_null(group, 'Destination Port')

        # Header 行
        header = make_empty_row()
        header[0]  = "Requisition"        # A
        header[3]  = "yes"                # D
        header[6]  = "supply chain"       # G
        header[9]  = "d.cavanagh"         # J
        header[11] = "EXPONDO POLAND"     # L
        header[12] = "120750"             # M
        header[27] = "Shipment"           # AB
        header[31] = vessel or ""         # AF
        header[32] = house_bills_joined   # AG（合并的 House Bills）
        header[33] = "1"                  # AH

        # 详细行（C=1），根据分组填写多列与日期
        detail1 = make_empty_row()
        detail1[0]  = "Requisition Line"                                      # A
        detail1[2]  = "1"                                                     # C
        detail1[4]  = container_size_map.get(str(container_size).strip() if container_size else "", "")  # E
        detail1[21] = SUPPLIER_V                                              # V
        detail1[24] = "25"                                                    # Y
        detail1[27] = "25"                                                    # AB
        # 日期列（写入 datetime，Excel 中按 dd/mm/yyyy 显示）
        detail1[54] = to_pydate(actual_depart)                                # BC
        # BD: 先 Actual Arrival，若空则用 Estimated Arrival
        bd_val = to_pydate(actual_arrive) if actual_arrive is not None else None
        if bd_val is None:
            bd_val = to_pydate(est_arrive)
        detail1[55] = bd_val                                                  # BD
        detail1[56] = to_pydate(est_cust)                                     # BE
        # 其它列
        detail1[63] = container_size or ""                                    # BL
        detail1[64] = last_event or ""                                        # BM
        detail1[65] = origin_port or ""                                       # BN
        detail1[66] = dest_port or ""                                         # BO
        detail1[68] = container_id if pd.notna(container_id) else ""          # BQ

        # 追加 6 条固定内容的明细行（按你的要求）
        detail3 = make_simple_line(2, "00000102 Portowy dodatek bezpieczenstwa - ISPS port security surcharge", set_i=True)
        detail4 = make_simple_line(3, "00000103 THC w porcie docelowym - THC at port of destination", set_i=True)
        detail5 = make_simple_line(4, "00000104 Dostawa drogowa - Road delivery", set_i=False)  # 第3点未要求 I=1
        detail6 = make_simple_line(5, "00000105 Oplata za zwolnienie kontenera - Container release fee", set_i=True)
        detail7 = make_simple_line(6, "00000106 Oplata administracyjna - Administration fee", set_i=True)
        detail8 = make_simple_line(7, "00000800 Opłata demurrage import - Destination Merged Detention Demurrage", set_i=True)

        # 写入顺序：Header -> C=1 -> C=3..8
        out_rows.extend([header, detail1, detail3, detail4, detail5, detail6, detail7, detail8])

    # 7) 写出到 Excel，使用 xlsxwriter 指定日期格式为 dd/mm/yyyy
    out_df = pd.DataFrame(out_rows, columns=columns)

    with pd.ExcelWriter(output_file, engine="xlsxwriter", datetime_format="dd/mm/yyyy") as writer:
        out_df.to_excel(writer, index=False, sheet_name=sheet_name_out)
        wb  = writer.book
        ws  = writer.sheets[sheet_name_out]

        # 定义日期格式并应用到列（BC=索引54, BD=55, BE=56）
        date_fmt = wb.add_format({'num_format': 'dd/mm/yyyy'})
        ws.set_column(54, 54, 12, date_fmt)  # BC
        ws.set_column(55, 55, 12, date_fmt)  # BD
        ws.set_column(56, 56, 12, date_fmt)  # BE

        # 可选：设置部分列宽以提升可读性
        ws.set_column(0, 0, 18)     # A
        ws.set_column(4, 4, 50)     # E
        ws.set_column(8, 8, 10)     # I
        ws.set_column(21, 21, 38)   # V
        ws.set_column(24, 24, 8)    # Y
        ws.set_column(27, 27, 8)    # AB
        ws.set_column(31, 33, 18)   # AF-AH
        ws.set_column(63, 68, 16)   # BL-BQ

    print(f"完成：写入 {output_file}（工作表“{sheet_name_out}”），日期列格式为 dd/mm/yyyy。")

# 用法：
build_coupa_template(r"/Users/fengxin/Downloads/result_july_20250901.xlsx", r"/Users/fengxin/Downloads/requisitions_1To1_20250901.xlsx", "1To1", "1To1")