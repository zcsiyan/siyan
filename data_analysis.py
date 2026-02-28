#!/usr/bin/env python3
"""
Cursor 数据分析脚本
支持 CSV / Excel 文件的自动化探索性数据分析（EDA），
生成统计摘要、分布图、相关性热力图及缺失值报告。

用法:
    python3 data_analysis.py <数据文件路径> [--output 输出目录]

示例:
    python3 data_analysis.py sales.csv
    python3 data_analysis.py report.xlsx --output ./analysis_results
"""

import argparse
import os
import sys
from pathlib import Path
from datetime import datetime

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns

plt.rcParams["font.sans-serif"] = ["Noto Sans CJK JP", "Noto Sans CJK SC", "SimHei", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

# ──────────────────────────────────────────────
# 数据加载
# ──────────────────────────────────────────────

def load_data(filepath: str) -> pd.DataFrame:
    ext = Path(filepath).suffix.lower()
    loaders = {
        ".csv": lambda p: pd.read_csv(p),
        ".tsv": lambda p: pd.read_csv(p, sep="\t"),
        ".xlsx": lambda p: pd.read_excel(p, engine="openpyxl"),
        ".xls": lambda p: pd.read_excel(p),
        ".json": lambda p: pd.read_json(p),
        ".parquet": lambda p: pd.read_parquet(p),
    }
    loader = loaders.get(ext)
    if loader is None:
        raise ValueError(f"不支持的文件格式: {ext}（支持 csv/tsv/xlsx/xls/json/parquet）")
    df = loader(filepath)
    print(f"✓ 已加载 {filepath}  ({df.shape[0]} 行 × {df.shape[1]} 列)")
    return df

# ──────────────────────────────────────────────
# 统计概览
# ──────────────────────────────────────────────

def print_overview(df: pd.DataFrame) -> str:
    lines = []
    lines.append("=" * 60)
    lines.append("                    数据概览")
    lines.append("=" * 60)
    lines.append(f"行数: {df.shape[0]}    列数: {df.shape[1]}")
    lines.append(f"内存占用: {df.memory_usage(deep=True).sum() / 1024:.1f} KB")
    lines.append("")

    lines.append("列信息:")
    lines.append(f"{'列名':<25} {'类型':<15} {'非空数':<10} {'缺失率':>8}")
    lines.append("-" * 60)
    for col in df.columns:
        non_null = df[col].count()
        miss_rate = (1 - non_null / len(df)) * 100
        lines.append(f"{str(col):<25} {str(df[col].dtype):<15} {non_null:<10} {miss_rate:>7.1f}%")

    num_cols = df.select_dtypes(include="number").columns.tolist()
    if num_cols:
        lines.append("")
        lines.append("数值列统计:")
        desc = df[num_cols].describe().T
        desc["cv"] = desc["std"] / desc["mean"]
        lines.append(desc.to_string())

    cat_cols = df.select_dtypes(include=["object", "category", "str"]).columns.tolist()
    if cat_cols:
        lines.append("")
        lines.append("分类列统计:")
        for col in cat_cols:
            nuniq = df[col].nunique()
            top_vals = df[col].value_counts().head(5)
            lines.append(f"\n  [{col}]  唯一值: {nuniq}")
            for val, cnt in top_vals.items():
                pct = cnt / len(df) * 100
                lines.append(f"    {val:<30} {cnt:>6}  ({pct:.1f}%)")

    report = "\n".join(lines)
    print(report)
    return report

# ──────────────────────────────────────────────
# 可视化
# ──────────────────────────────────────────────

def plot_distributions(df: pd.DataFrame, output_dir: str):
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if not num_cols:
        print("  跳过分布图（无数值列）")
        return

    n = len(num_cols)
    cols = min(n, 3)
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 4 * rows))
    axes = [axes] if n == 1 else axes.flat

    for i, col in enumerate(num_cols):
        ax = axes[i]
        data = df[col].dropna()
        ax.hist(data, bins=30, edgecolor="white", alpha=0.85, color="#4C9BE8")
        ax.set_title(col, fontsize=11)
        ax.set_ylabel("频数")
        mean_val = data.mean()
        ax.axvline(mean_val, color="#E84C4C", linestyle="--", linewidth=1.2, label=f"均值={mean_val:.2f}")
        ax.legend(fontsize=8)

    for j in range(i + 1, rows * cols):
        axes[j].set_visible(False)

    fig.suptitle("数值列分布", fontsize=14, y=1.01)
    fig.tight_layout()
    path = os.path.join(output_dir, "distributions.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ 分布图 → {path}")


def plot_correlation(df: pd.DataFrame, output_dir: str):
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if len(num_cols) < 2:
        print("  跳过相关性热力图（数值列 < 2）")
        return

    corr = df[num_cols].corr()
    fig, ax = plt.subplots(figsize=(max(8, len(num_cols) * 0.8), max(6, len(num_cols) * 0.6)))
    import numpy as np
    mask = np.triu(np.ones_like(corr, dtype=bool), k=1)
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="RdBu_r", center=0,
                mask=mask, square=True, linewidths=0.5, ax=ax)
    ax.set_title("相关性热力图", fontsize=14)
    fig.tight_layout()
    path = os.path.join(output_dir, "correlation.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ 相关性热力图 → {path}")


def plot_missing(df: pd.DataFrame, output_dir: str):
    miss = df.isnull().sum()
    miss = miss[miss > 0].sort_values(ascending=False)
    if miss.empty:
        print("  跳过缺失值图（无缺失值）")
        return

    fig, ax = plt.subplots(figsize=(max(8, len(miss) * 0.6), 5))
    miss_pct = miss / len(df) * 100
    bars = ax.barh(miss.index.astype(str), miss_pct, color="#E8A84C", edgecolor="white")
    ax.set_xlabel("缺失率 (%)")
    ax.set_title("缺失值分布", fontsize=14)
    for bar, pct in zip(bars, miss_pct):
        ax.text(bar.get_width() + 0.5, bar.get_y() + bar.get_height() / 2,
                f"{pct:.1f}%", va="center", fontsize=9)
    fig.tight_layout()
    path = os.path.join(output_dir, "missing_values.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ 缺失值图 → {path}")


def plot_top_categories(df: pd.DataFrame, output_dir: str, top_n: int = 10):
    cat_cols = df.select_dtypes(include=["object", "category", "str"]).columns.tolist()
    if not cat_cols:
        print("  跳过分类图（无分类列）")
        return

    for col in cat_cols[:6]:
        counts = df[col].value_counts().head(top_n)
        fig, ax = plt.subplots(figsize=(8, max(4, len(counts) * 0.4)))
        bars = ax.barh(counts.index.astype(str)[::-1], counts.values[::-1],
                       color="#6BC88E", edgecolor="white")
        ax.set_title(f"[{col}] Top {min(top_n, len(counts))} 分布", fontsize=12)
        ax.set_xlabel("数量")
        for bar, val in zip(bars, counts.values[::-1]):
            ax.text(bar.get_width() + max(counts) * 0.01, bar.get_y() + bar.get_height() / 2,
                    str(val), va="center", fontsize=9)
        fig.tight_layout()
        safe_name = "".join(c if c.isalnum() or c == "_" else "_" for c in str(col))
        path = os.path.join(output_dir, f"category_{safe_name}.png")
        fig.savefig(path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        print(f"  ✓ 分类图 [{col}] → {path}")


def plot_boxplots(df: pd.DataFrame, output_dir: str):
    num_cols = df.select_dtypes(include="number").columns.tolist()
    if not num_cols:
        return

    n = len(num_cols)
    cols = min(n, 4)
    rows = (n + cols - 1) // cols
    fig, axes = plt.subplots(rows, cols, figsize=(4 * cols, 4 * rows))
    axes = [axes] if n == 1 else axes.flat if hasattr(axes, "flat") else [axes]

    for i, col in enumerate(num_cols):
        ax = axes[i]
        data = df[col].dropna()
        bp = ax.boxplot(data, vert=True, patch_artist=True,
                        boxprops=dict(facecolor="#B8D4F0", edgecolor="#4C9BE8"),
                        medianprops=dict(color="#E84C4C"))
        ax.set_title(col, fontsize=10)
        q1, q3 = data.quantile(0.25), data.quantile(0.75)
        iqr = q3 - q1
        outliers = ((data < q1 - 1.5 * iqr) | (data > q3 + 1.5 * iqr)).sum()
        if outliers > 0:
            ax.set_xlabel(f"异常值: {outliers}", fontsize=8, color="#E84C4C")

    for j in range(i + 1, rows * cols):
        if j < len(axes):
            axes[j].set_visible(False)

    fig.suptitle("箱线图（异常值检测）", fontsize=14, y=1.01)
    fig.tight_layout()
    path = os.path.join(output_dir, "boxplots.png")
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print(f"  ✓ 箱线图 → {path}")

# ──────────────────────────────────────────────
# 生成示例数据（用于快速测试）
# ──────────────────────────────────────────────

def generate_sample_data(filepath: str):
    import numpy as np
    np.random.seed(42)
    n = 500
    regions = np.random.choice(["华东", "华南", "华北", "西南", "华中"], n)
    products = np.random.choice(["产品A", "产品B", "产品C", "产品D"], n)
    sales = np.round(np.random.lognormal(mean=7, sigma=0.8, size=n), 2)
    quantity = np.random.randint(1, 100, n)
    cost = np.round(sales * np.random.uniform(0.3, 0.7, n), 2)
    profit = np.round(sales - cost, 2)
    dates = pd.date_range("2024-01-01", periods=n, freq="D").strftime("%Y-%m-%d").tolist()
    np.random.shuffle(dates)
    rating = np.round(np.random.normal(4.0, 0.8, n).clip(1, 5), 1)

    df = pd.DataFrame({
        "日期": dates[:n],
        "区域": regions,
        "产品": products,
        "销售额": sales,
        "数量": quantity,
        "成本": cost,
        "利润": profit,
        "评分": rating,
    })
    mask = np.random.random(n) < 0.05
    df.loc[mask, "评分"] = None
    df.to_csv(filepath, index=False)
    print(f"✓ 已生成示例数据 → {filepath}")
    return filepath

# ──────────────────────────────────────────────
# 主流程
# ──────────────────────────────────────────────

def run_analysis(filepath: str, output_dir: str):
    os.makedirs(output_dir, exist_ok=True)

    df = load_data(filepath)
    report_text = print_overview(df)

    print("\n生成可视化...")
    plot_distributions(df, output_dir)
    plot_correlation(df, output_dir)
    plot_missing(df, output_dir)
    plot_top_categories(df, output_dir)
    plot_boxplots(df, output_dir)

    report_path = os.path.join(output_dir, "report.txt")
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(f"数据分析报告\n生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"数据源: {filepath}\n\n")
        f.write(report_text)
    print(f"\n✓ 文字报告 → {report_path}")

    print(f"\n{'=' * 60}")
    print(f"  分析完成！所有结果保存在: {output_dir}/")
    print(f"{'=' * 60}")


def main():
    parser = argparse.ArgumentParser(description="Cursor 数据分析脚本 — 自动化 EDA")
    parser.add_argument("file", nargs="?", help="数据文件路径（csv/xlsx/json/parquet）")
    parser.add_argument("--output", "-o", default=None, help="输出目录（默认: ./analysis_<文件名>）")
    parser.add_argument("--demo", action="store_true", help="使用内置示例数据运行演示")

    args = parser.parse_args()

    if args.demo:
        sample_path = "sample_sales_data.csv"
        generate_sample_data(sample_path)
        filepath = sample_path
    elif args.file:
        filepath = args.file
    else:
        parser.print_help()
        sys.exit(1)

    if not os.path.isfile(filepath):
        print(f"✗ 文件不存在: {filepath}", file=sys.stderr)
        sys.exit(1)

    if args.output:
        output_dir = args.output
    else:
        stem = Path(filepath).stem
        output_dir = f"analysis_{stem}"

    run_analysis(filepath, output_dir)


if __name__ == "__main__":
    main()
