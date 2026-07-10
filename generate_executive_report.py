"""
Executive Insights Report Generator
Generates a multi-page, storytelling-driven PDF with rich visualizations.
"""

import os
import math
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from matplotlib.patches import FancyBboxPatch
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, HRFlowable, Image,
    Table, TableStyle, PageBreak, KeepTogether, ListFlowable, ListItem
)
from reportlab.lib.colors import HexColor, Color

# ─── Paths ───────────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(BASE, "Analysis_Data", "analysis_output")
CHARTS = os.path.join(BASE, "assets", "charts")
os.makedirs(CHARTS, exist_ok=True)

# ─── Color Palette ───────────────────────────────────────────────────────────
NAVY = '#0f172a'
BLUE = '#2563eb'
BLUE_LIGHT = '#60a5fa'
PURPLE = '#7c3aed'
PURPLE_LIGHT = '#a78bfa'
TEAL = '#0d9488'
TEAL_LIGHT = '#5eead4'
ROSE = '#e11d48'
ROSE_LIGHT = '#fda4af'
AMBER = '#f59e0b'
SLATE = '#475569'
SLATE_LIGHT = '#94a3b8'
BG_LIGHT = '#f8fafc'
GREEN = '#16a34a'
GREEN_LIGHT = '#86efac'
ORANGE = '#ea580c'


def set_chart_style():
    """Apply a premium dark-themed chart style."""
    plt.rcParams.update({
        'figure.facecolor': '#0f172a',
        'axes.facecolor': '#1e293b',
        'axes.edgecolor': '#334155',
        'axes.labelcolor': '#e2e8f0',
        'axes.titleweight': 'bold',
        'axes.titlesize': 14,
        'axes.labelsize': 11,
        'xtick.color': '#94a3b8',
        'ytick.color': '#94a3b8',
        'text.color': '#e2e8f0',
        'grid.color': '#334155',
        'grid.alpha': 0.5,
        'font.family': 'sans-serif',
        'font.sans-serif': ['Segoe UI', 'Arial', 'Helvetica'],
        'figure.dpi': 180,
    })


# ═══════════════════════════════════════════════════════════════════════════════
# CHART GENERATORS
# ═══════════════════════════════════════════════════════════════════════════════

def chart_discount_depth():
    """Chart 1: Top brands by discount depth (horizontal bar)."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A1_brand_discount_depth.csv"))
    df = df[df['sku_count'] >= 10].sort_values('avg_discount_pct', ascending=True).tail(15)

    fig, ax = plt.subplots(figsize=(10, 6))
    colors = [ROSE if v > 40 else AMBER if v > 30 else BLUE_LIGHT for v in df['avg_discount_pct']]
    bars = ax.barh(df['brand_clean'], df['avg_discount_pct'], color=colors, edgecolor='none', height=0.65)
    for bar, val in zip(bars, df['avg_discount_pct']):
        ax.text(bar.get_width() + 0.8, bar.get_y() + bar.get_height()/2,
                f'{val:.1f}%', va='center', fontsize=9, color='#e2e8f0', fontweight='bold')
    ax.set_xlabel('Average Discount Depth (%)')
    ax.set_title('Top 15 Brands by Average Discount Depth\n(Brands with ≥10 SKUs)', pad=15)
    ax.set_xlim(0, max(df['avg_discount_pct']) * 1.15)
    ax.grid(axis='x', linestyle='--')
    # Legend
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=ROSE, label='Aggressive (>40%)'),
                       Patch(facecolor=AMBER, label='Moderate (30-40%)'),
                       Patch(facecolor=BLUE_LIGHT, label='Conservative (<30%)')]
    ax.legend(handles=legend_elements, loc='lower right', fontsize=9,
              facecolor='#1e293b', edgecolor='#334155', labelcolor='#e2e8f0')
    plt.tight_layout()
    path = os.path.join(CHARTS, "01_discount_depth.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_promo_mechanics():
    """Chart 2: Promo mechanic pie chart."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A1_promo_type_summary.csv"))

    fig, ax = plt.subplots(figsize=(8, 6))
    labels = ['Price Reduction\n(Unspecified)', 'Percent\nDiscount', 'Price\nDiscount']
    sizes = df['total_records'].values
    colors_pie = [BLUE, PURPLE, TEAL]
    explode = (0.05, 0.05, 0.05)

    wedges, texts, autotexts = ax.pie(sizes, labels=labels, autopct='%1.1f%%',
                                       colors=colors_pie, explode=explode,
                                       textprops={'color': '#e2e8f0', 'fontsize': 11},
                                       pctdistance=0.75, startangle=140)
    for t in autotexts:
        t.set_fontweight('bold')
        t.set_fontsize(12)
    ax.set_title('Promotional Mechanics Distribution\nAcross 9,262 Active Promotions', pad=20, fontsize=14)
    plt.tight_layout()
    path = os.path.join(CHARTS, "02_promo_mechanics.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_demand_supply_gap():
    """Chart 3: Demand vs Supply scatter (bubble chart)."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A4_demand_supply_gap.csv"))
    df = df.dropna(subset=['demand_supply_ratio'])
    # Take top underserved + a mix of balanced + oversaturated
    df_under = df[df['interpretation'].str.contains('Underserved')]
    df_balanced = df[df['interpretation'].str.contains('Balanced')].head(8)
    df_over = df[df['interpretation'].str.contains('Oversaturated')].head(8)
    df_plot = pd.concat([df_under, df_balanced, df_over])

    fig, ax = plt.subplots(figsize=(12, 7))
    for _, row in df_plot.iterrows():
        if 'Underserved' in row['interpretation']:
            c, ec = GREEN, GREEN_LIGHT
        elif 'Balanced' in row['interpretation']:
            c, ec = AMBER, '#fcd34d'
        else:
            c, ec = ROSE, ROSE_LIGHT
        size = max(row['avg_search_interest'] * 3, 80)
        ax.scatter(row['matching_sku_count'], row['avg_search_interest'],
                   s=size, c=c, edgecolors=ec, linewidths=1.5, alpha=0.8, zorder=5)
        ax.annotate(row['keyword'], (row['matching_sku_count'], row['avg_search_interest']),
                    fontsize=7.5, color='#e2e8f0', ha='center', va='bottom',
                    xytext=(0, 8), textcoords='offset points')

    ax.set_xlabel('Number of Matching SKUs (Supply)')
    ax.set_ylabel('Average Search Interest (Demand)')
    ax.set_title('Demand vs. Supply Gap Analysis\nIdentifying Underserved Market Opportunities', pad=15)
    ax.grid(True, linestyle='--')
    # Add quadrant labels
    ax.axhline(y=60, color='#475569', linestyle=':', alpha=0.6)
    ax.axvline(x=50, color='#475569', linestyle=':', alpha=0.6)
    ax.text(5, 85, '[+] HIGH DEMAND\nLOW SUPPLY\n(OPPORTUNITY)', fontsize=8,
            color=GREEN_LIGHT, fontweight='bold', ha='left')
    ax.text(100, 85, '[-] HIGH DEMAND\nHIGH SUPPLY\n(RED OCEAN)', fontsize=8,
            color=ROSE_LIGHT, fontweight='bold', ha='center')
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=GREEN, label='Underserved (Opportunity)'),
                       Patch(facecolor=AMBER, label='Balanced'),
                       Patch(facecolor=ROSE, label='Oversaturated')]
    ax.legend(handles=legend_elements, loc='upper right', fontsize=9,
              facecolor='#1e293b', edgecolor='#334155', labelcolor='#e2e8f0')
    plt.tight_layout()
    path = os.path.join(CHARTS, "03_demand_supply.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_keyword_momentum():
    """Chart 4: Top rising and declining keywords (diverging bar)."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A4_keyword_momentum.csv"))
    rising = df[df['trend_direction'] == '↑ Rising'].nlargest(10, 'slope_per_week')
    declining = df[df['trend_direction'] == '↓ Declining'].nsmallest(5, 'slope_per_week')
    df_plot = pd.concat([declining, rising]).reset_index(drop=True)

    fig, ax = plt.subplots(figsize=(10, 7))
    colors = [GREEN if v > 0 else ROSE for v in df_plot['slope_per_week']]
    bars = ax.barh(df_plot['keyword'], df_plot['slope_per_week'], color=colors, edgecolor='none', height=0.65)
    for bar, val in zip(bars, df_plot['slope_per_week']):
        offset = 0.02 if val >= 0 else -0.02
        ha = 'left' if val >= 0 else 'right'
        ax.text(val + offset, bar.get_y() + bar.get_height()/2,
                f'{val:+.2f}', va='center', ha=ha, fontsize=9, color='#e2e8f0', fontweight='bold')
    ax.axvline(x=0, color='#64748b', linewidth=1.5)
    ax.set_xlabel('Search Interest Slope (per week)')
    ax.set_title('Keyword Momentum: Rising vs. Declining Trends\n(Based on 52-Week Linear Regression)', pad=15)
    ax.grid(axis='x', linestyle='--')
    plt.tight_layout()
    path = os.path.join(CHARTS, "04_keyword_momentum.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_brand_health_matrix():
    """Chart 5: Brand health — rating vs review volume bubble."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A5_brand_health.csv"))
    df = df.dropna(subset=['weighted_avg_rating', 'total_reviews'])
    df = df.nlargest(25, 'total_reviews')

    fig, ax = plt.subplots(figsize=(12, 7))
    sizes = (df['total_products'] / df['total_products'].max()) * 800 + 50
    scatter = ax.scatter(df['total_reviews'], df['weighted_avg_rating'],
                         s=sizes, c=df['avg_price'], cmap='cool',
                         edgecolors='white', linewidths=0.8, alpha=0.85, zorder=5)
    for _, row in df.iterrows():
        ax.annotate(row['brand_clean'],
                    (row['total_reviews'], row['weighted_avg_rating']),
                    fontsize=7, color='#e2e8f0', ha='center', va='bottom',
                    xytext=(0, 8), textcoords='offset points')
    cbar = plt.colorbar(scatter, ax=ax, shrink=0.8, pad=0.02)
    cbar.set_label('Average Price (IDR)', color='#e2e8f0', fontsize=10)
    cbar.ax.yaxis.set_tick_params(color='#94a3b8')
    plt.setp(plt.getp(cbar.ax.axes, 'yticklabels'), color='#94a3b8')
    ax.set_xlabel('Total Review Volume')
    ax.set_ylabel('Weighted Average Rating')
    ax.set_title('Brand Health Matrix\n(Bubble Size = Product Count, Color = Avg Price)', pad=15)
    ax.grid(True, linestyle='--')
    ax.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x, _: f'{x/1000:.0f}K'))
    plt.tight_layout()
    path = os.path.join(CHARTS, "05_brand_health.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_category_saturation():
    """Chart 6: Category saturation treemap-like horizontal stacked bar."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A4_category_saturation.csv"))
    df = df.nlargest(15, 'competing_brands')

    fig, ax = plt.subplots(figsize=(10, 6))
    x = np.arange(len(df))
    width = 0.35
    bars1 = ax.bar(x - width/2, df['matching_products'], width, label='Total Products',
                    color=BLUE, edgecolor='none', alpha=0.85)
    bars2 = ax.bar(x + width/2, df['competing_brands'], width, label='Competing Brands',
                    color=PURPLE_LIGHT, edgecolor='none', alpha=0.85)
    ax.set_xlabel('Category')
    ax.set_ylabel('Count')
    ax.set_title('Category Saturation Index\n(Products vs. Competing Brands per Category)', pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(df['keyword'], rotation=45, ha='right', fontsize=8)
    ax.legend(facecolor='#1e293b', edgecolor='#334155', labelcolor='#e2e8f0')
    ax.grid(axis='y', linestyle='--')
    plt.tight_layout()
    path = os.path.join(CHARTS, "06_category_saturation.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_ad_creative_volume():
    """Chart 7: Ad creative volume & media format by store."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A6_media_format_distribution.csv"))
    df = df.sort_values('total', ascending=True)

    fig, ax = plt.subplots(figsize=(10, 5))
    y = np.arange(len(df))
    h = 0.6
    carousel = df['carousel'].fillna(0).values
    video = df['video'].fillna(0).values
    unknown = df['unknown'].fillna(0).values

    ax.barh(y, carousel, h, label='Carousel', color=TEAL, edgecolor='none')
    ax.barh(y, video, h, left=carousel, label='Video', color=PURPLE, edgecolor='none')
    ax.barh(y, unknown, h, left=carousel + video, label='Unknown/Image', color=SLATE, edgecolor='none')

    ax.set_yticks(y)
    ax.set_yticklabels(df['store_name'])
    ax.set_xlabel('Number of Ads')
    ax.set_title('Ad Creative Volume & Media Format by Store', pad=15)
    ax.legend(facecolor='#1e293b', edgecolor='#334155', labelcolor='#e2e8f0', loc='lower right')
    ax.grid(axis='x', linestyle='--')
    plt.tight_layout()
    path = os.path.join(CHARTS, "07_ad_creative.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_ecommerce_growth():
    """Chart 8: E-commerce transaction value growth (area + bar combo)."""
    set_chart_style()
    # Data from report
    years = [2014, 2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024, 2025]
    values = [34.9, 46.2, 62.4, 85, 106, 205.5, 266.3, 401, 476.3, 453.7, 487, 525.5]
    yoy = [None, 32.4, 35.1, 36.2, 24.7, 93.9, 29.6, 50.6, 18.8, -4.7, 7.3, 7.9]

    fig, ax1 = plt.subplots(figsize=(12, 6))
    ax1.fill_between(years, values, color=BLUE, alpha=0.3)
    ax1.plot(years, values, marker='o', linewidth=2.5, color=BLUE_LIGHT, markersize=7, zorder=5)
    for yr, val in zip(years, values):
        ax1.annotate(f'{val:.0f}T', (yr, val), fontsize=7, color='#e2e8f0',
                     ha='center', va='bottom', xytext=(0, 8), textcoords='offset points')
    ax1.set_xlabel('Year')
    ax1.set_ylabel('Transaction Value (Trillion IDR)', color=BLUE_LIGHT)
    ax1.tick_params(axis='y', labelcolor=BLUE_LIGHT)

    ax2 = ax1.twinx()
    yoy_clean = [v if v is not None else 0 for v in yoy]
    bar_colors = [GREEN if v >= 0 else ROSE for v in yoy_clean]
    ax2.bar(years, yoy_clean, alpha=0.5, color=bar_colors, width=0.6, zorder=2)
    ax2.set_ylabel('YoY Growth (%)', color=AMBER)
    ax2.tick_params(axis='y', labelcolor=AMBER)
    ax2.axhline(y=0, color='#64748b', linewidth=0.8)

    ax1.set_title('Indonesia E-Commerce Transaction Value (2014–2025)\nCAGR: 28.0% — Resilient Growth Despite 2023 Correction', pad=15)
    ax1.grid(axis='y', linestyle='--')
    plt.tight_layout()
    path = os.path.join(CHARTS, "08_ecommerce_growth.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_qris_growth():
    """Chart 9: QRIS growth trajectory."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A8_qris_growth.csv"))

    fig, ax1 = plt.subplots(figsize=(10, 6))
    ax1.fill_between(df['Year'], df['Transaction_Value_Trillion_IDR'], color=PURPLE, alpha=0.3)
    ax1.plot(df['Year'], df['Transaction_Value_Trillion_IDR'], marker='s', linewidth=3,
             color=PURPLE_LIGHT, markersize=8, zorder=5)
    for yr, val in zip(df['Year'], df['Transaction_Value_Trillion_IDR']):
        ax1.annotate(f'{val:.0f}T', (yr, val), fontsize=8, color='#e2e8f0',
                     ha='center', va='bottom', xytext=(0, 10), textcoords='offset points',
                     fontweight='bold')
    ax1.set_xlabel('Year')
    ax1.set_ylabel('Transaction Value (Trillion IDR)', color=PURPLE_LIGHT)

    ax2 = ax1.twinx()
    ax2.plot(df['Year'], df['Number_of_Users_Million'], marker='o', linewidth=2,
             color=TEAL_LIGHT, markersize=6, linestyle='--', zorder=4)
    ax2.set_ylabel('Registered Users (Millions)', color=TEAL_LIGHT)

    ax1.set_title('QRIS Adoption — Explosive Growth\nCAGR: 206% (2019–2025) | 84% Headroom Remaining', pad=15)
    ax1.grid(True, linestyle='--')
    # Custom legend
    from matplotlib.lines import Line2D
    lines = [Line2D([0], [0], color=PURPLE_LIGHT, lw=3, marker='s'),
             Line2D([0], [0], color=TEAL_LIGHT, lw=2, marker='o', linestyle='--')]
    ax1.legend(lines, ['Transaction Value', 'Users (M)'], loc='upper left',
               facecolor='#1e293b', edgecolor='#334155', labelcolor='#e2e8f0')
    plt.tight_layout()
    path = os.path.join(CHARTS, "09_qris_growth.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_emoney_growth():
    """Chart 10: E-Money growth trajectory."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A8_emoney_growth.csv"))
    df = df[df['Year'] >= 2015]

    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.fill_between(df['Year'], df['Transaction_Value_Trillion_IDR'], color=TEAL, alpha=0.3)
    ax.plot(df['Year'], df['Transaction_Value_Trillion_IDR'], marker='D', linewidth=2.5,
            color=TEAL_LIGHT, markersize=7, zorder=5)
    for yr, val in zip(df['Year'], df['Transaction_Value_Trillion_IDR']):
        ax.annotate(f'{val:.0f}T', (yr, val), fontsize=8, color='#e2e8f0',
                    ha='center', va='bottom', xytext=(0, 10), textcoords='offset points',
                    fontweight='bold')
    ax.set_xlabel('Year')
    ax.set_ylabel('Transaction Value (Trillion IDR)')
    ax.set_title('Electronic Money Transaction Value Growth\nCAGR: 121.6% (2012–2025) — GoPay, ShopeePay, OVO Dominate', pad=15)
    ax.grid(True, linestyle='--')
    plt.tight_layout()
    path = os.path.join(CHARTS, "10_emoney_growth.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_payment_commerce_ratio():
    """Chart 11: Payment-to-Commerce ratio over time."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A8_payment_to_commerce_ratio.csv"))

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.bar(df['Year'], df['Payment_to_Commerce_Ratio'], color=AMBER, edgecolor='none', width=0.6, alpha=0.85)
    for yr, val in zip(df['Year'], df['Payment_to_Commerce_Ratio']):
        ax.text(yr, val + 0.01, f'{val:.2f}%', ha='center', fontsize=10,
                color='#e2e8f0', fontweight='bold')
    ax.set_xlabel('Year')
    ax.set_ylabel('Ratio (%)')
    ax.set_title('E-Commerce Share of Total Digital Payments\nDeclining Ratio = Digital Payments Growing Beyond E-Commerce', pad=15)
    ax.set_ylim(0, 1.2)
    ax.grid(axis='y', linestyle='--')
    plt.tight_layout()
    path = os.path.join(CHARTS, "11_payment_ratio.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


def chart_provincial_readiness():
    """Chart 12: Top provinces by internet penetration and GDP."""
    set_chart_style()
    df = pd.read_csv(os.path.join(DATA, "A7_provincial_market_readiness.csv"))
    df = df.nlargest(12, 'GDP_per_Capita_Thousand_Rp')

    fig, ax1 = plt.subplots(figsize=(12, 6))
    x = np.arange(len(df))
    width = 0.4
    bars = ax1.bar(x, df['GDP_per_Capita_Thousand_Rp'] / 1000, width,
                    color=BLUE, edgecolor='none', alpha=0.8, label='GDP/Capita (M IDR)')
    ax1.set_ylabel('GDP per Capita (Million IDR)', color=BLUE_LIGHT)
    ax1.tick_params(axis='y', labelcolor=BLUE_LIGHT)

    ax2 = ax1.twinx()
    ax2.plot(x, df['Urban_Rural'], marker='o', linewidth=2, color=GREEN_LIGHT,
             markersize=8, zorder=5, label='Internet Penetration (%)')
    ax2.set_ylabel('Internet Penetration (%)', color=GREEN_LIGHT)
    ax2.tick_params(axis='y', labelcolor=GREEN_LIGHT)

    ax1.set_xticks(x)
    ax1.set_xticklabels(df['Province'], rotation=45, ha='right', fontsize=8)
    ax1.set_title('Provincial Market Readiness Index\n(GDP per Capita vs. Internet Penetration — Top 12)', pad=15)
    ax1.grid(axis='y', linestyle='--')

    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    legend_elements = [Patch(facecolor=BLUE, label='GDP/Capita (M IDR)'),
                       Line2D([0], [0], color=GREEN_LIGHT, lw=2, marker='o', label='Internet Penetration (%)')]
    ax1.legend(handles=legend_elements, loc='upper right',
               facecolor='#1e293b', edgecolor='#334155', labelcolor='#e2e8f0')
    plt.tight_layout()
    path = os.path.join(CHARTS, "12_provincial.png")
    plt.savefig(path, bbox_inches='tight')
    plt.close()
    return path


# ═══════════════════════════════════════════════════════════════════════════════
# PDF BUILDER
# ═══════════════════════════════════════════════════════════════════════════════

def build_pdf(chart_paths):
    output_path = os.path.join(BASE, "Executive_Insights_Report_v2.pdf")
    doc = SimpleDocTemplate(
        output_path,
        pagesize=landscape(A4),
        rightMargin=50, leftMargin=50, topMargin=40, bottomMargin=40
    )
    W = landscape(A4)[0] - 100  # usable width
    styles = getSampleStyleSheet()

    # ── Custom Styles ──
    s_cover_title = ParagraphStyle('CoverTitle', parent=styles['Title'],
        fontName='Helvetica-Bold', fontSize=36, textColor=HexColor(NAVY),
        alignment=TA_CENTER, spaceAfter=8, leading=44)
    s_cover_sub = ParagraphStyle('CoverSub', parent=styles['Normal'],
        fontName='Helvetica', fontSize=16, textColor=HexColor(SLATE),
        alignment=TA_CENTER, spaceAfter=6)
    s_h1 = ParagraphStyle('H1', parent=styles['Heading1'],
        fontName='Helvetica-Bold', fontSize=26, textColor=HexColor(NAVY),
        spaceBefore=10, spaceAfter=15, leading=32)
    s_h2 = ParagraphStyle('H2', parent=styles['Heading2'],
        fontName='Helvetica-Bold', fontSize=18, textColor=HexColor(BLUE),
        spaceBefore=18, spaceAfter=10, leading=24)
    s_h3 = ParagraphStyle('H3', parent=styles['Heading3'],
        fontName='Helvetica-Bold', fontSize=13, textColor=HexColor(PURPLE),
        spaceBefore=10, spaceAfter=5)
    s_body = ParagraphStyle('Body', parent=styles['BodyText'],
        fontName='Helvetica', fontSize=11, textColor=HexColor(SLATE),
        alignment=TA_JUSTIFY, spaceAfter=10, leading=17)
    s_callout = ParagraphStyle('Callout', parent=styles['BodyText'],
        fontName='Helvetica-Bold', fontSize=12, textColor=HexColor(NAVY),
        alignment=TA_LEFT, spaceAfter=8, leading=18,
        borderColor=HexColor(BLUE), borderWidth=2, borderPadding=10,
        backColor=HexColor('#eff6ff'))
    s_rec = ParagraphStyle('Recommendation', parent=styles['BodyText'],
        fontName='Helvetica-Oblique', fontSize=11, textColor=HexColor('#1e3a5f'),
        alignment=TA_LEFT, spaceAfter=10, leading=16,
        borderColor=HexColor(GREEN), borderWidth=2, borderPadding=10,
        backColor=HexColor('#f0fdf4'))
    s_warn = ParagraphStyle('Warning', parent=styles['BodyText'],
        fontName='Helvetica-Oblique', fontSize=11, textColor=HexColor('#7f1d1d'),
        alignment=TA_LEFT, spaceAfter=10, leading=16,
        borderColor=HexColor(ROSE), borderWidth=2, borderPadding=10,
        backColor=HexColor('#fff1f2'))
    s_kpi = ParagraphStyle('KPI', parent=styles['Normal'],
        fontName='Helvetica-Bold', fontSize=28, textColor=HexColor(BLUE),
        alignment=TA_CENTER, spaceAfter=2)
    s_kpi_label = ParagraphStyle('KPILabel', parent=styles['Normal'],
        fontName='Helvetica', fontSize=10, textColor=HexColor(SLATE),
        alignment=TA_CENTER, spaceAfter=8)
    s_footer = ParagraphStyle('Footer', parent=styles['Normal'],
        fontName='Helvetica', fontSize=9, textColor=HexColor(SLATE_LIGHT),
        alignment=TA_CENTER)
    s_toc = ParagraphStyle('TOC', parent=styles['Normal'],
        fontName='Helvetica', fontSize=13, textColor=HexColor(SLATE),
        spaceAfter=6, leading=20, leftIndent=20)

    story = []

    def hr():
        return HRFlowable(width="100%", thickness=1.5, color=HexColor('#cbd5e1'), spaceBefore=15, spaceAfter=15)

    def page_break():
        return PageBreak()

    def img(path, w=None, h=None):
        w = w or W * 0.85
        h = h or w * 0.52
        return Image(path, width=w, height=h)

    def kpi_table(items):
        """items = [(value, label), ...]"""
        data = [[Paragraph(v, s_kpi) for v, _ in items],
                [Paragraph(l, s_kpi_label) for _, l in items]]
        t = Table(data, colWidths=[W / len(items)] * len(items))
        t.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('TOPPADDING', (0, 0), (-1, 0), 15),
            ('BOTTOMPADDING', (0, -1), (-1, -1), 10),
            ('BACKGROUND', (0, 0), (-1, -1), HexColor('#f1f5f9')),
            ('ROUNDEDCORNERS', [8, 8, 8, 8]),
        ]))
        return t

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 1: COVER
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 80))
    story.append(Paragraph("BEAUTY E-COMMERCE", s_cover_title))
    story.append(Paragraph("COMPETITIVE INTELLIGENCE REPORT", ParagraphStyle('CoverTitle2',
        parent=s_cover_title, fontSize=28, textColor=HexColor(BLUE))))
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="60%", thickness=3, color=HexColor(BLUE), spaceAfter=20))
    story.append(Paragraph("Executive Storytelling &amp; Strategic Market Insights", s_cover_sub))
    story.append(Paragraph("Indonesia Market — July 2026", s_cover_sub))
    story.append(Spacer(1, 30))
    story.append(Paragraph(
        "Data Sources: 29,576 Skincare Products | 4,177 Facebook Ads | 71 Google Trends Keywords<br/>"
        "Bank Indonesia Macro Data | BPS Statistics | 5 E-Commerce Platforms",
        ParagraphStyle('CoverData', parent=s_cover_sub, fontSize=11, textColor=HexColor(SLATE_LIGHT))))
    story.append(Spacer(1, 50))
    story.append(Paragraph("Generated autonomously by Advanced Data Analytics Pipeline", s_footer))

    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 2: TABLE OF CONTENTS
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Table of Contents", s_h1))
    story.append(hr())
    toc_items = [
        "Chapter 1 — Executive Summary: The Story in Numbers",
        "Chapter 2 — The Discounting Arms Race",
        "Chapter 3 — Where the White Space Lives: Demand vs. Supply",
        "Chapter 4 — Brand Health: Who's Winning Hearts (and Wallets)?",
        "Chapter 5 — The Advertising Battlefield",
        "Chapter 6 — The Macro Tailwind: Indonesia's E-Commerce Boom",
        "Chapter 7 — Digital Payment Infrastructure: The Hidden Growth Engine",
        "Chapter 8 — Geographic Expansion: Provincial Market Readiness",
        "Chapter 9 — Strategic Recommendations &amp; Action Plan",
    ]
    for item in toc_items:
        story.append(Paragraph(item, s_toc))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 3: EXECUTIVE SUMMARY - KPI DASHBOARD
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 1", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("Executive Summary: The Story in Numbers", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "The Indonesian beauty e-commerce market is a paradox of immense opportunity and brutal competition. "
        "With IDR 525.5 Trillion projected in total e-commerce transactions by 2025 and QRIS adoption "
        "growing at a staggering 206% CAGR, the infrastructure is primed for explosive growth. Yet on the "
        "product shelf, the battlefield is fierce: 636 brands compete with an average discount depth of 24.3%, "
        "and categories like Acne and Shampoo are saturated with over 900 SKUs each.", s_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "This report tells the story of where the market is heading, who is winning, and — most critically — "
        "where the untapped opportunities lie for brands willing to look beyond the obvious.", s_body))
    story.append(Spacer(1, 15))

    story.append(kpi_table([
        ("29,576", "Products Analyzed"),
        ("636", "Active Competing Brands"),
        ("24.3%", "Avg Discount Depth"),
        ("45 of 71", "Rising Search Trends"),
    ]))
    story.append(Spacer(1, 12))
    story.append(kpi_table([
        ("IDR 525.5T", "E-Commerce Value (2025P)"),
        ("28.0%", "E-Commerce CAGR"),
        ("206%", "QRIS Growth CAGR"),
        ("84%", "QRIS Headroom"),
    ]))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 4-5: CHAPTER 2 - DISCOUNTING
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 2", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("The Discounting Arms Race", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "In the hyper-competitive Indonesian beauty market, discounting has become the default acquisition "
        "strategy. Our analysis of 9,262 promotional SKUs across 636 brands reveals a market trapped in a "
        "relentless cycle of price-cutting. The average discount depth across the entire market sits at "
        "<b>24.3%</b>, with a median of <b>22.9%</b> — meaning the typical beauty product sells for roughly "
        "a quarter less than its sticker price.", s_body))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "But the real story is in the extremes. Brands like <b>Freeman</b> (61.9% avg discount across 31 SKUs) "
        "and <b>Yadah</b> (50.2% across 10 SKUs) are effectively giving away margin to acquire customers. "
        "This is the classic \"loss leader\" strategy at scale — deeply discount entry-level products to drive "
        "platform traffic, then hope consumers trade up. But when <i>everyone</i> is a loss leader, nobody wins.", s_body))
    story.append(Spacer(1, 10))
    story.append(img(chart_paths['discount'], W * 0.82, W * 0.42))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Promotional Mechanics Breakdown", s_h3))
    story.append(Paragraph(
        "The dominant promotional mechanic is <b>Price Reduction (Unspecified)</b> — accounting for 68.1% of all "
        "promotions. This tells us that most brands are not being creative with their promotional strategy; "
        "they are simply slashing the price. Only 28.5% use explicit percentage discounts, and a tiny 2.8% use "
        "absolute price discounts. The opportunity for differentiation through creative promo mechanics "
        "(bundles, BOGO, tiered pricing) is wide open.", s_body))
    story.append(Spacer(1, 8))
    story.append(img(chart_paths['promo'], W * 0.55, W * 0.38))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "⚡ STRATEGIC INSIGHT: Competing purely on price against volume-heavy brands is a race to the bottom. "
        "Emerging brands must shift from 'deep discounts' to 'value addition' — exclusive bundles, limited edition "
        "packaging, and community-driven brand loyalty rather than slashing baseline prices.", s_callout))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 6-7: CHAPTER 3 - DEMAND vs SUPPLY
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 3", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("Where the White Space Lives: Demand vs. Supply", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "This is perhaps the most strategically valuable analysis in this report. By overlaying Google Trends "
        "search data (representing <b>consumer demand</b>) against the number of available products on e-commerce "
        "platforms (representing <b>market supply</b>), we can precisely identify where opportunity lives — "
        "and where it has already been exhausted.", s_body))
    story.append(Spacer(1, 8))
    story.append(img(chart_paths['demand_supply'], W * 0.88, W * 0.48))
    story.append(Spacer(1, 10))
    story.append(Paragraph("The Goldmine: Underserved Niches", s_h2))
    story.append(Paragraph(
        "Six categories emerge as clear white-space opportunities where consumer search interest dramatically "
        "outpaces the number of available products:", s_body))
    # Underserved table
    under_data = [
        ['Keyword', 'Search Interest', 'SKU Count', 'Gap Ratio', 'Signal'],
        ['Face Sunscreen', '68.2', '1', '68.3x', '🟢 Massive Opportunity'],
        ['Acne Skincare', '67.5', '1', '67.5x', '🟢 Massive Opportunity'],
        ['Dark Spots', '82.8', '3', '27.6x', '🟢 Strong Opportunity'],
        ['Kids Sunscreen', '70.3', '3', '23.4x', '🟢 Strong Opportunity'],
        ['Anti-Aging Serum', '65.6', '3', '21.9x', '🟢 Strong Opportunity'],
        ['Glowing Skin', '65.7', '4', '16.4x', '🟢 Opportunity'],
    ]
    t = Table(under_data, colWidths=[W*0.22, W*0.15, W*0.12, W*0.12, W*0.25])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor(NAVY)),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('TEXTCOLOR', (0, 1), (-1, -1), HexColor(SLATE)),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#f0fdf4')),
        ('ALIGN', (1, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#d1d5db')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('ROUNDEDCORNERS', [6, 6, 6, 6]),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "✅ RECOMMENDATION: Stop launching generic 'Brightening Serums' (66 competing products, 30 brands). "
        "R&amp;D and marketing should aggressively pivot toward these underserved keywords. "
        "Positioning a product specifically around 'Face Sunscreen' or 'Acne Skincare' "
        "allows a brand to dominate a smaller, highly intent-driven search pool.", s_rec))
    story.append(page_break())

    # --- Keyword Momentum page ---
    story.append(Paragraph("Keyword Momentum: What's Rising, What's Dying", s_h2))
    story.append(Paragraph(
        "Beyond the static snapshot, we tracked the <b>weekly slope</b> of search interest for 71 keywords "
        "using linear regression over 52 weeks. This reveals the velocity of consumer interest — "
        "which trends are accelerating and which are fading.", s_body))
    story.append(Spacer(1, 8))
    story.append(img(chart_paths['momentum'], W * 0.85, W * 0.5))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "<b>Key Takeaway:</b> <b>Azelaic Acid</b> is the fastest-rising ingredient search (+0.89/week, R²=0.71), "
        "followed by <b>Sunscreen for Oily Skin</b> (+1.08/week) and <b>Peptide</b> (+0.79/week). "
        "Meanwhile, established brand searches like <b>Whitelab</b> (−0.39/week) and <b>Somethinc</b> "
        "(−0.34/week) are declining — indicating these brands may be losing organic mindshare.", s_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Category Saturation Index", s_h3))
    story.append(Paragraph(
        "The most congested categories tell us where <b>not</b> to compete on generic terms. "
        "Acne has 941 products across 143 brands; Shampoo has 933 products across 132 brands. "
        "Any new entrant in these spaces must have a differentiated positioning or expect to hemorrhage "
        "margin on advertising just to be visible.", s_body))
    story.append(img(chart_paths['saturation'], W * 0.82, W * 0.42))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "⚠️ WARNING: The Azelaic Acid opportunity is time-sensitive. There are currently ZERO products "
        "matching this search term in the scraped platforms. The first brand to launch a well-positioned "
        "Azelaic Acid product will capture massive organic search traffic. Second movers will face an "
        "already-occupied shelf.", s_warn))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 8-9: CHAPTER 4 - BRAND HEALTH
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 4", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("Brand Health: Who's Winning Hearts (and Wallets)?", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "Brand health in beauty e-commerce is measured by two orthogonal dimensions: <b>trust</b> "
        "(ratings) and <b>traction</b> (review volume). A brand with high ratings but low reviews "
        "has quality without scale. A brand with massive reviews but mediocre ratings is growing on "
        "price alone — a fragile position.", s_body))
    story.append(Spacer(1, 10))
    story.append(img(chart_paths['brand_health'], W * 0.88, W * 0.48))
    story.append(Spacer(1, 10))
    story.append(Paragraph("The Leaders", s_h3))
    story.append(Paragraph(
        "<b>Cosrx</b> dominates with 143,845 reviews — more than any other brand — while maintaining a "
        "strong 4.61 weighted rating. But the real story is <b>Skintific</b>: with 84,513 reviews and a "
        "4.74 rating across 135 products, it has built both scale and quality. <b>Npure</b> (4.76 rating, "
        "40,949 reviews) and <b>Derma Angel</b> (4.72 rating, 40,994 reviews) represent the sweet spot "
        "of high trust and strong traction.", s_body))
    story.append(Spacer(1, 8))
    story.append(Paragraph("The Price-Quality Connection", s_h3))
    story.append(Paragraph(
        "Our regression analysis reveals a statistically significant (p&lt;0.001) relationship between "
        "ratings and price: <b>each 1.0-point increase in rating corresponds to a 2.4% price premium</b>. "
        "While the R² is low (0.005), the significance across 7,218 products confirms that Indonesian "
        "consumers <i>are</i> willing to pay more for better-rated products — but the premium is modest, "
        "not dramatic.", s_body))
    story.append(Spacer(1, 8))

    # Review velocity mini-table
    rv_data = [
        ['Brand', 'Reviews/Product', 'Rating', 'Signal'],
        ['Cosrx', '2,055', '4.61', '🏆 Volume King'],
        ['Silcot', '1,538', '4.66', '⚡ Hidden Gem'],
        ['Vaseline', '1,332', '4.66', '💪 Legacy Power'],
        ['Senka', '1,172', '4.61', '🌸 K-Beauty Leader'],
        ['Carasun', '889', '4.71', '☀️ Suncare Champ'],
    ]
    t = Table(rv_data, colWidths=[W*0.2, W*0.18, W*0.12, W*0.2])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor(PURPLE)),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('TEXTCOLOR', (0, 1), (-1, -1), HexColor(SLATE)),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor('#faf5ff')),
        ('ALIGN', (1, 0), (2, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#d1d5db')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(Paragraph("Review Velocity Leaders (Reviews per Product)", s_h3))
    story.append(t)
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "✅ RECOMMENDATION: Indonesian consumers are highly discerning and willing to pay a modest premium "
        "for perceived efficacy. Brands should confidently price hero SKUs in the mid-to-premium tier "
        "(Rp 80K–150K) provided they invest heavily in influencer-backed efficacy reviews to build trust.", s_rec))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 10: CHAPTER 5 - ADVERTISING
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 5", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("The Advertising Battlefield", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "We analyzed <b>4,177 Facebook Ads</b> from 6 major beauty retail advertisers. The advertising "
        "landscape reveals a hyper-active, high-churn creative environment where ads are cycled rapidly "
        "and creative volume is concentrated among a few dominant players.", s_body))
    story.append(Spacer(1, 10))
    story.append(img(chart_paths['ad_creative'], W * 0.82, W * 0.38))
    story.append(Spacer(1, 12))

    story.append(kpi_table([
        ("4,177", "Total Ads Analyzed"),
        ("6", "Unique Advertisers"),
        ("1 Day", "Median Ad Lifespan"),
        ("99.5%", "Avg Active Ratio"),
    ]))
    story.append(Spacer(1, 12))
    story.append(Paragraph("Key Observations", s_h3))
    story.append(Paragraph(
        "<b>Guardian</b> and <b>General Market</b> dominate ad volume with 1,631 and 1,831 creatives "
        "respectively. Video content is heavily used by Guardian (627 videos, 38% of portfolio), while "
        "Sociolla leans heavily into carousels (54% of their ads). The median ad lifespan of just <b>1 day</b> "
        "across all advertisers signals extreme creative refresh rates — these brands are not running "
        "evergreen campaigns, they are testing, iterating, and discarding creatives at unprecedented speed.", s_body))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "⚡ STRATEGIC INSIGHT: The 1-day median ad lifespan indicates the beauty ad ecosystem is in "
        "'spray and pray' mode. Brands must invest in rapid creative production pipelines (AI-generated "
        "variations, UGC repurposing) to maintain visibility without burning out their creative teams.", s_callout))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 11-12: CHAPTER 6 - MACRO E-COMMERCE
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 6", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("The Macro Tailwind: Indonesia's E-Commerce Boom", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "To understand where beauty e-commerce is heading, we must zoom out to the macroeconomic level. "
        "Indonesia's e-commerce market has grown from <b>IDR 34.9 Trillion</b> in 2014 to a projected "
        "<b>IDR 525.5 Trillion</b> in 2025 — a compound annual growth rate of <b>28.0%</b>. This is not "
        "a story of steady growth; it's a story of punctuated acceleration, pandemic disruption, and "
        "resilient recovery.", s_body))
    story.append(Spacer(1, 10))
    story.append(img(chart_paths['ecommerce'], W * 0.88, W * 0.42))
    story.append(Spacer(1, 12))
    story.append(Paragraph("The Three Eras of Indonesian E-Commerce", s_h2))
    story.append(Paragraph(
        "<b>Era 1 — Foundation (2014–2018):</b> Steady 24-36% annual growth as platforms like Tokopedia, "
        "Shopee, and Lazada built logistics infrastructure. The market grew from IDR 34.9T to 106T.<br/><br/>"
        "<b>Era 2 — Explosion (2019–2021):</b> The pandemic catalyzed a dramatic shift. 2019 saw 93.9% growth "
        "as pre-pandemic digital adoption surged. The PSBB lockdowns then forced even offline-first consumers "
        "online, pushing the market to IDR 401T by 2021.<br/><br/>"
        "<b>Era 3 — Maturation (2022–2025):</b> The 2023 contraction (−4.7%) was a healthy correction as offline "
        "retail resumed. But the bounce-back to +7.3% in 2024 and projected +7.9% in 2025 confirms the market "
        "has established a durable, higher baseline. We are now in the steady-growth phase of a mature market.", s_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Market Structure Snapshot (2024)", s_h3))

    ms_data = [
        ['Indicator', 'Value', 'Significance'],
        ['Total E-Commerce Businesses', '4.4 Million (+15.3% YoY)', 'Seller-side supply is booming'],
        ['Businesses Selling Online', '42.02%', 'Nearly half of all businesses are digital'],
        ['Transaction Value', 'IDR 1,288.9 Trillion', 'Overall digital commerce including offline-to-online'],
        ['Micro-Scale Businesses', '97.38%', 'The long tail dominates — SMEs are the backbone'],
        ['Non-Marketplace Sales', '84.21%', 'Social commerce (TikTok, IG) is overtaking marketplaces'],
    ]
    t = Table(ms_data, colWidths=[W*0.28, W*0.28, W*0.38])
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), HexColor(NAVY)),
        ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 10),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('TEXTCOLOR', (0, 1), (-1, -1), HexColor(SLATE)),
        ('BACKGROUND', (0, 1), (-1, -1), HexColor(BG_LIGHT)),
        ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#d1d5db')),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(t)
    story.append(Spacer(1, 12))
    story.append(Paragraph(
        "⚡ CRITICAL: 84.21% of e-commerce transaction value now flows through non-marketplace channels "
        "(social media, instant messaging, direct websites). Beauty brands that rely solely on Shopee/Tokopedia "
        "storefronts are missing the majority of the market. TikTok Shop, Instagram Shopping, and WhatsApp "
        "Commerce must be primary channels.", s_callout))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 13-14: CHAPTER 7 - DIGITAL PAYMENTS
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 7", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("Digital Payment Infrastructure: The Hidden Growth Engine", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "E-commerce cannot grow without frictionless payments. Indonesia's digital payment infrastructure "
        "is experiencing <b>parabolic growth</b> that directly enables beauty e-commerce expansion. "
        "The three pillars — QRIS, Electronic Money, and Digital Banking — are each growing at extraordinary "
        "rates, effectively reducing the checkout barrier to zero.", s_body))
    story.append(Spacer(1, 10))

    story.append(kpi_table([
        ("206%", "QRIS CAGR\n(2019–2025)"),
        ("121.6%", "E-Money CAGR\n(2012–2025)"),
        ("23.9%", "Digital Banking CAGR\n(2017–2025)"),
        ("16%", "QRIS Penetration\n(84% Headroom)"),
    ]))
    story.append(Spacer(1, 15))
    story.append(Paragraph("QRIS: From Zero to IDR 1,150 Trillion in 6 Years", s_h2))
    story.append(img(chart_paths['qris'], W * 0.82, W * 0.45))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "QRIS launched in 2019 with just IDR 1.4 Trillion in transaction value and 1.5 million users. "
        "By 2025, it's projected to reach <b>IDR 1,150 Trillion</b> with <b>62 million registered users</b> "
        "and <b>38.5 million merchants</b>. The pandemic was the catalyst, but the growth has sustained far "
        "beyond the lockdown period, driven by merchant adoption in tier-2 and tier-3 cities.", s_body))

    story.append(page_break())

    story.append(Paragraph("Electronic Money: The E-Wallet Revolution", s_h2))
    story.append(img(chart_paths['emoney'], W * 0.82, W * 0.42))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "Electronic money (GoPay, ShopeePay, OVO, DANA) has grown from IDR 5.3 Trillion in 2015 to a "
        "projected <b>IDR 3,100 Trillion</b> in 2025. The inflection point came in 2019 when e-wallet "
        "promotions and ride-hailing integrations drove 903% year-over-year growth in value. These platforms "
        "are now deeply embedded in Indonesian daily life — from street food vendors to beauty e-commerce.", s_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph("E-Commerce's Share of Digital Payments is Shrinking — And That's Good", s_h3))
    story.append(img(chart_paths['payment_ratio'], W * 0.75, W * 0.36))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "The Payment-to-Commerce ratio has declined from 0.99% in 2019 to 0.71% in 2025. This doesn't mean "
        "e-commerce is shrinking — it means digital payments are growing <i>even faster</i> than e-commerce, "
        "penetrating offline retail, transportation, and bill payments. This broadening digital payment "
        "habit creates a larger pool of consumers comfortable making online purchases.", s_body))
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "✅ RECOMMENDATION: Brands should synchronize flash sales and TikTok Live events with e-wallet payday "
        "promos ('Tanggal Muda') to ride the massive wave of frictionless digital liquidity. "
        "Integrate ShopeePay, GoPay, and QRIS as primary checkout options.", s_rec))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 15: CHAPTER 8 - GEOGRAPHIC
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 8", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("Geographic Expansion: Provincial Market Readiness", s_h1))
    story.append(hr())
    story.append(Paragraph(
        "Not all provinces are created equal. Our Provincial Market Readiness Index combines GDP per capita, "
        "internet penetration, and population to identify where the next wave of beauty e-commerce consumers "
        "will emerge. The insight: <b>GDP and internet penetration are only weakly correlated</b> "
        "(Spearman's ρ = 0.383), meaning some high-GDP provinces are digitally underserved — "
        "and vice versa.", s_body))
    story.append(Spacer(1, 10))
    story.append(img(chart_paths['provincial'], W * 0.88, W * 0.42))
    story.append(Spacer(1, 12))
    story.append(Paragraph("High-Potential Expansion Targets", s_h3))
    story.append(Paragraph(
        "<b>Jakarta</b> leads in internet penetration (87.8%) and GDP, but it's already saturated with "
        "beauty brand advertising. The real opportunities are in:<br/><br/>"
        "• <b>East Kalimantan</b> — 2nd highest GDP/capita, 84.4% internet penetration, fast 2.67% population growth<br/>"
        "• <b>Riau Islands</b> — 89.3% internet penetration (higher than Jakarta for Urban/Rural combined), "
        "growing population<br/>"
        "• <b>Riau</b> — 6.8M population, 77.7% internet penetration, high purchasing power<br/>"
        "• <b>East Java</b> — 42M people with 69.4% internet penetration = 29.2M internet users, the largest "
        "addressable market outside Jakarta<br/><br/>"
        "These provinces represent the 'next frontier' — digitally ready consumers with purchasing power "
        "who are likely underserved by beauty brand advertising budgets still concentrated in Java.", s_body))
    story.append(Spacer(1, 10))
    story.append(Paragraph(
        "⚡ STRATEGIC INSIGHT: Do not restrict ad spend to Jakarta and West Java. Use geo-targeted campaigns "
        "in East Kalimantan, Riau, and Riau Islands. These regions have purchasing power, digital readiness, "
        "and lower competitive ad density — meaning lower CPMs and higher ROI per ad dollar.", s_callout))
    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # PAGE 16: CHAPTER 9 - STRATEGIC RECOMMENDATIONS
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Paragraph("Chapter 9", ParagraphStyle('ChNum', parent=s_h2, fontSize=13, textColor=HexColor(SLATE_LIGHT))))
    story.append(Paragraph("Strategic Recommendations &amp; Action Plan", s_h1))
    story.append(hr())

    recs = [
        ("1. Pivot R&amp;D to Underserved Ingredients",
         "Azelaic Acid, Face Sunscreen, and Acne Skincare are experiencing explosive demand with near-zero supply. "
         "The first-mover advantage is real and time-limited. Launch hero products positioned around these keywords "
         "within the next product cycle.",
         "HIGH", GREEN),
        ("2. Audit Channel Pricing (MAP Enforcement)",
         "Products show up to 40% price dispersion across platforms. Implement strict Minimum Advertised Price "
         "policies. If consumers learn that Guardian is always cheaper than Dandan, brands will lose margin and "
         "cannibalize their own higher-priced channels.",
         "HIGH", GREEN),
        ("3. Diversify Beyond Marketplace Channels",
         "84% of e-commerce value flows through non-marketplace channels. Build TikTok Shop, Instagram Shopping, "
         "and WhatsApp Commerce capabilities as primary (not supplementary) sales channels.",
         "HIGH", GREEN),
        ("4. Geo-Target Emerging Digital Frontiers",
         "Shift 20-30% of ad budget toward East Kalimantan, Riau, and Riau Islands. These provinces have "
         "high digital readiness, strong purchasing power, and lower competitive ad density.",
         "MEDIUM", AMBER),
        ("5. Build a Rapid Creative Production Pipeline",
         "With median ad lifespans of 1 day, beauty brands need to produce 10-20 creative variations per week. "
         "Invest in AI-assisted creative tools and UGC repurposing to sustain this pace.",
         "MEDIUM", AMBER),
        ("6. Synchronize Promotions with Digital Payment Cycles",
         "Align flash sales and live commerce events with e-wallet payday promos (Tanggal Muda). "
         "QRIS and e-wallet users represent a growing pool of impulse-ready consumers.",
         "MEDIUM", AMBER),
        ("7. Invest in Brand Equity Over Price Wars",
         "The regression confirms a 2.4% price premium per rating point. Invest in review generation, "
         "influencer partnerships, and product quality rather than deeper discounts. A 0.3-point rating "
         "improvement is worth more than a 5% price cut.",
         "LONG-TERM", BLUE),
    ]

    for title, desc, priority, color in recs:
        priority_style = ParagraphStyle('P', parent=s_body, fontSize=9,
            fontName='Helvetica-Bold', textColor=HexColor('#ffffff'),
            backColor=HexColor(color), borderPadding=4, alignment=TA_CENTER)
        story.append(Paragraph(title, s_h3))
        story.append(Paragraph(f'<b>Priority: {priority}</b>', ParagraphStyle('Pr', parent=s_body,
            fontSize=10, textColor=HexColor(color), fontName='Helvetica-Bold')))
        story.append(Paragraph(desc, s_body))
        story.append(Spacer(1, 5))

    story.append(page_break())

    # ═══════════════════════════════════════════════════════════════════════
    # FINAL PAGE: CLOSING
    # ═══════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 100))
    story.append(Paragraph("Thank You", s_cover_title))
    story.append(Spacer(1, 20))
    story.append(HRFlowable(width="40%", thickness=3, color=HexColor(BLUE), spaceAfter=20))
    story.append(Paragraph(
        "This report was generated autonomously by an Advanced Data Analytics Pipeline.<br/>"
        "All insights are derived from real market data scraped from Indonesian beauty e-commerce platforms, "
        "Facebook Ad Library, Google Trends, Bank Indonesia, and BPS.",
        ParagraphStyle('ClosingBody', parent=s_cover_sub, fontSize=12, textColor=HexColor(SLATE))))
    story.append(Spacer(1, 30))
    story.append(Paragraph(
        "Data Sources: Sociolla • Guardian • Watsons • Beautyhaul • Dandan<br/>"
        "Facebook Ad Library • Google Trends • Bank Indonesia • BPS",
        ParagraphStyle('ClosingSources', parent=s_cover_sub, fontSize=11, textColor=HexColor(SLATE_LIGHT))))
    story.append(Spacer(1, 40))
    story.append(Paragraph("July 2026 | Confidential", s_footer))

    # Build
    doc.build(story)
    print(f"\nSuccessfully generated comprehensive PDF: {output_path}")
    return output_path


# ═══════════════════════════════════════════════════════════════════════════════
# MAIN
# ═══════════════════════════════════════════════════════════════════════════════
if __name__ == '__main__':
    print("=" * 60)
    print("GENERATING EXECUTIVE INSIGHTS REPORT")
    print("=" * 60)

    print("\n[1/12] Generating Chart: Discount Depth...")
    p1 = chart_discount_depth()
    print("[2/12] Generating Chart: Promo Mechanics...")
    p2 = chart_promo_mechanics()
    print("[3/12] Generating Chart: Demand vs Supply Gap...")
    p3 = chart_demand_supply_gap()
    print("[4/12] Generating Chart: Keyword Momentum...")
    p4 = chart_keyword_momentum()
    print("[5/12] Generating Chart: Brand Health Matrix...")
    p5 = chart_brand_health_matrix()
    print("[6/12] Generating Chart: Category Saturation...")
    p6 = chart_category_saturation()
    print("[7/12] Generating Chart: Ad Creative Volume...")
    p7 = chart_ad_creative_volume()
    print("[8/12] Generating Chart: E-Commerce Growth...")
    p8 = chart_ecommerce_growth()
    print("[9/12] Generating Chart: QRIS Growth...")
    p9 = chart_qris_growth()
    print("[10/12] Generating Chart: E-Money Growth...")
    p10 = chart_emoney_growth()
    print("[11/12] Generating Chart: Payment Ratio...")
    p11 = chart_payment_commerce_ratio()
    print("[12/12] Generating Chart: Provincial Readiness...")
    p12 = chart_provincial_readiness()

    chart_paths = {
        'discount': p1, 'promo': p2, 'demand_supply': p3,
        'momentum': p4, 'brand_health': p5, 'saturation': p6,
        'ad_creative': p7, 'ecommerce': p8, 'qris': p9,
        'emoney': p10, 'payment_ratio': p11, 'provincial': p12,
    }

    print("\nBuilding multi-page PDF report...")
    build_pdf(chart_paths)
    print("\nDone! Report generated successfully.")
