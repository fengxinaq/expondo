import pandas as pd
from pathlib import Path
from typing import Optional, Dict, Any

class ShipmentsProcessor:
    """
    封装读取、清洗、按年月筛选，并按 House Bill 唯一性拆分导出的处理流程。
    """

    def __init__(
        self,
        hb_col: str = "House Bill / Order Code",
        cpid_col: str = "Container / Package ID",
        depart_col: str = "Actual Departure from Port/Terminal",
    ) -> None:
        self.hb_col = hb_col
        self.cpid_col = cpid_col
        self.depart_col = depart_col
        self.df: Optional[pd.DataFrame] = None

    def load(
        self,
        file_path: str,
        header: int = 6,
        strip_whitespace: bool = True,
        drop_empty_rows: bool = True,
        move_cols_first: bool = True,
    ) -> "ShipmentsProcessor":
        """
        读取 Excel、清洗、移列到前。
        """
        # 1) 读文件 + 去掉全空列
        df = pd.read_excel(file_path, header=header).dropna(axis=1, how="all")

        # 2) 清洗：去空白、将纯空白字符串当作缺失
        if strip_whitespace:
            # 对 object 列统一做 strip，并使用 pandas 字符串 dtype（便于下一步处理）
            for col in df.select_dtypes(include=["object"]).columns:
                df[col] = pd.Series(df[col], dtype="string").str.strip()
        # 将空白字符串视作缺失值
        df = df.replace(r"^\s*$", pd.NA, regex=True)

        # 3) 去掉全空行（真正的“空行”）
        if drop_empty_rows:
            df = df.dropna(how="all")

        # 4) 将两列移到最前
        if move_cols_first:
            missing = [c for c in (self.hb_col, self.cpid_col) if c not in df.columns]
            if missing:
                raise KeyError(f"DataFrame 缺少必要列: {missing}")
            cols_to_move = [self.hb_col, self.cpid_col]
            new_order = cols_to_move + [c for c in df.columns if c not in cols_to_move]
            df = df[new_order]

        self.df = df
        return self

    def filter_by_departure(self, year: Optional[int], month: Optional[int]) -> "ShipmentsProcessor":
        """
        按年-月筛选出 `Actual Departure from Port/Terminal` 落在该年月的所有行。
        若 year 或 month 为 None，则不筛选。
        """
        if year is None or month is None:
            return self

        if self.df is None:
            raise RuntimeError("请先调用 .load() 读取数据。")
        if self.depart_col not in self.df.columns:
            raise KeyError(f"DataFrame 缺少日期列: {self.depart_col}")

        # 解析为 datetime（无法解析的会变成 NaT，自然不会命中筛选条件）
        depart_dt = pd.to_datetime(self.df[self.depart_col], errors="coerce")
        mask = (depart_dt.dt.year == int(year)) & (depart_dt.dt.month == int(month))
        self.df = self.df.loc[mask].copy()
        return self

    def split_and_export(
        self,
        out_xlsx: str = "housebill_split.xlsx",
        engine: str = "xlsxwriter",
        na_position: str = "last",
    ) -> Dict[str, Any]:
        """
        按 House Bill 唯一性拆分到 1To1 / 1ToMany，分别排序并写入两个工作表。
        返回汇总信息；同时打印总行数与各类行数。
        """
        if self.df is None:
            raise RuntimeError("请先调用 .load()（和可选的 .filter_by_departure()）准备数据。")

        data = self.df.copy()

        # 稳妥统计每行所在 House Bill 在全表出现的次数（含 NaN）
        hb_counts = data.groupby(self.hb_col, dropna=False)[self.hb_col].transform("size")
        mask_1to1 = hb_counts == 1

        # 1To1：按 Container / Package ID 升序
        df_1to1 = data.loc[mask_1to1].sort_values(
            by=[self.cpid_col], ascending=True, na_position=na_position, kind="stable"
        )

        # 1ToMany：按 House Bill / Order Code 升序
        df_1tomany = data.loc[~mask_1to1].sort_values(
            by=[self.hb_col], ascending=True, na_position=na_position, kind="stable"
        )

        # 导出到两个工作表
        out_path = Path(out_xlsx)
        with pd.ExcelWriter(out_path, engine=engine) as writer:
            df_1to1.to_excel(writer, sheet_name="1To1", index=False)
            df_1tomany.to_excel(writer, sheet_name="1ToMany", index=False)

        total_rows = len(data)
        print(f"已处理总行数: {total_rows}")
        print(f"1To1 行数: {len(df_1to1)}，1ToMany 行数: {len(df_1tomany)}")

        return {
            "output": str(out_path.resolve()),
            "total_rows": total_rows,
            "rows_1to1": len(df_1to1),
            "rows_1tomany": len(df_1tomany),
            "df_1to1": df_1to1,        # 如不需要返回 DataFrame，可去掉
            "df_1toMany": df_1tomany,  # 同上
        }


def process_shipments(
    file_path: str,
    out_xlsx: str,
    year: Optional[int] = None,
    month: Optional[int] = None,
    header: int = 6,
) -> Dict[str, Any]:
    """
    便捷函数：一行代码完成 读取 → 清洗 →（可选）按年月筛选 → 拆分并导出。
    """
    proc = (
        ShipmentsProcessor()
        .load(file_path=file_path, header=header)
        .filter_by_departure(year=year, month=month)
    )
    return proc.split_and_export(out_xlsx=out_xlsx)

file_path = r'/Users/fengxin/Downloads/shipments_20250901.xlsx'

if __name__ == '__main__':
    proc = ShipmentsProcessor()
    proc.load(file_path=file_path, header=6)             # 读取 + 清洗 + 移列
    proc.filter_by_departure(year=2025, month=7)         # 仅保留 2025-08 的记录
    summary = proc.split_and_export(out_xlsx="/Users/fengxin/Downloads/result_july_20250901.xlsx")
    print(summary)