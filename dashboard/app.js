// Shared layout for Plotly charts (Light Theme)
const lightLayout = {
    paper_bgcolor: 'transparent',
    plot_bgcolor: 'transparent',
    font: { family: 'Inter, sans-serif', color: '#1e293b' },
    margin: { t: 60, r: 30, l: 60, b: 60 },
    xaxis: { 
        gridcolor: '#e2e8f0', 
        zerolinecolor: '#cbd5e1',
        tickfont: { color: '#64748b' }
    },
    yaxis: { 
        gridcolor: '#e2e8f0', 
        zerolinecolor: '#cbd5e1',
        tickfont: { color: '#64748b' }
    },
    hoverlabel: {
        bgcolor: 'rgba(255, 255, 255, 0.95)',
        bordercolor: 'rgba(0,0,0,0.1)',
        font: { family: 'Inter, sans-serif', color: '#1e293b' },
        borderpad: 8
    }
};

const DATA_PATH = '../Analysis_Data/analysis_output/';

// Load Data & Initialize Charts
async function initDashboard() {
    try {
        await renderDiscountDepth();
        await renderPromoMechanics();
        await renderPlatformWins();
        await renderPriceDispersion();
        await renderCategorySaturation();
        await renderBrandHealth();
        await renderDemandGap();
        await renderTrendMomentum();
        await renderPaymentGrowth();
    } catch (error) {
        console.error("Error loading dashboard data:", error);
    }
}

// ==========================================
// 1. Pricing Strategy
// ==========================================
async function renderDiscountDepth() {
    const data = await d3.csv(`${DATA_PATH}A1_brand_discount_depth.csv`);
    const topData = data.slice(0, 15).reverse();
    
    const trace = {
        type: 'bar',
        x: topData.map(d => parseFloat(d.avg_discount_pct)),
        y: topData.map(d => d.brand_clean),
        orientation: 'h',
        marker: {
            color: topData.map(d => parseFloat(d.avg_discount_pct)),
            colorscale: [
                [0, 'rgba(168, 85, 247, 0.4)'],
                [1, 'rgba(168, 85, 247, 1)']
            ],
            line: { color: 'rgba(255,255,255,0.1)', width: 1 },
            borderline: { width: 0 }
        },
        hovertemplate: '<br><b>%{y}</b><br>Avg Discount: %{x}%<extra></extra>'
    };

    const layout = {
        ...lightLayout,
        xaxis: { ...lightLayout.xaxis, title: 'Avg Discount (%)' },
        margin: { t: 20, r: 20, l: 120, b: 50 },
        bargap: 0.2
    };

    Plotly.newPlot('chart-discount-depth', [trace], layout, {responsive: true, displayModeBar: false});
}

async function renderPromoMechanics() {
    const data = await d3.csv(`${DATA_PATH}A1_promo_type_summary.csv`);
    
    const trace = {
        type: 'bar',
        x: data.map(d => d.promo_type.replace(/_/g, ' ')),
        y: data.map(d => parseInt(d.total_records)),
        marker: { 
            color: 'rgba(168, 85, 247, 0.8)',
            line: { color: '#a855f7', width: 2 }
        },
        hovertemplate: '<br><b>%{x}</b><br>Records: %{y}<br>Avg Discount: %{customdata}%<extra></extra>',
        customdata: data.map(d => parseFloat(d.avg_discount).toFixed(1))
    };

    const layout = {
        ...lightLayout,
        yaxis: { ...lightLayout.yaxis, title: 'Product Count' },
        margin: { t: 20, r: 20, l: 60, b: 60 },
        bargap: 0.4
    };

    Plotly.newPlot('chart-promo-mechanic', [trace], layout, {responsive: true, displayModeBar: false});
}

// ==========================================
// 2. Cross-Platform Parity
// ==========================================
async function renderPlatformWins() {
    const data = await d3.csv(`${DATA_PATH}A2_platform_cheapest_wins.csv`);
    
    const trace = {
        type: 'pie',
        labels: data.map(d => d.platform),
        values: data.map(d => parseInt(d.cheapest_wins)),
        hole: 0.7,
        marker: { 
            colors: ['rgba(59, 130, 246, 0.9)', 'rgba(14, 165, 233, 0.7)'],
            line: { color: '#030712', width: 4 }
        },
        textinfo: 'label+percent',
        textfont: { size: 14, color: '#1e293b' },
        hovertemplate: '<b>%{label}</b><br>Cheapest Wins: %{value}<extra></extra>'
    };

    const layout = {
        ...lightLayout,
        showlegend: false,
        margin: { t: 20, r: 20, l: 20, b: 20 },
        annotations: [{
            text: '<b>Win<br>Rate</b>',
            font: { size: 20, color: '#1e293b' },
            showarrow: false
        }]
    };

    Plotly.newPlot('chart-platform-wins', [trace], layout, {responsive: true, displayModeBar: false});
}

async function renderPriceDispersion() {
    const data = await d3.csv(`${DATA_PATH}A2_product_price_dispersion.csv`);
    
    // Sort by CV highest first, then take top 10, then reverse for the horizontal bar chart
    data.sort((a, b) => parseFloat(b.cv_percent) - parseFloat(a.cv_percent));
    const topData = data.slice(0, 10).reverse();

    const trace = {
        type: 'bar',
        x: topData.map(d => parseFloat(d.cv_percent)),
        y: topData.map(d => {
            const name = d.brand_clean + ' ' + d.product_name;
            return name.length > 25 ? name.substring(0, 25) + '...' : name;
        }),
        orientation: 'h',
        marker: { 
            color: 'rgba(239, 68, 68, 0.8)',
            line: { color: '#ef4444', width: 2 }
        },
        text: topData.map(d => d.platforms),
        hovertemplate: '<b>%{customdata.full_name}</b><br>Price Var (CV): %{x}%<br>Min Price: Rp %{customdata.min:,.0f} | Max Price: Rp %{customdata.max:,.0f}<br>Platforms: %{text}<extra></extra>',
        customdata: topData.map(d => ({
            full_name: d.brand_clean + ' - ' + d.product_name,
            min: parseFloat(d.min_price),
            max: parseFloat(d.max_price)
        }))
    };

    const layout = {
        ...lightLayout,
        xaxis: { ...lightLayout.xaxis, title: 'Coefficient of Variation (%)', type: 'linear', ticksuffix: '%' },
        margin: { t: 20, r: 20, l: 200, b: 50 },
        bargap: 0.3
    };

    Plotly.newPlot('chart-price-dispersion', [trace], layout, {responsive: true, displayModeBar: false});
}

// ==========================================
// 3. Category & Keyword Saturation
// ==========================================
async function renderCategorySaturation() {
    const data = await d3.csv(`${DATA_PATH}A4_category_saturation.csv`);
    
    // Sort by competing_brands descending
    data.sort((a, b) => parseInt(b.competing_brands) - parseInt(a.competing_brands));
    const topData = data.slice(0, 15).reverse(); // Top 15 categories

    const trace = {
        type: 'bar',
        x: topData.map(d => parseInt(d.competing_brands)),
        y: topData.map(d => d.keyword),
        orientation: 'h',
        marker: {
            color: topData.map(d => parseInt(d.competing_brands)),
            colorscale: [
                [0, 'rgba(168, 85, 247, 0.4)'],
                [1, 'rgba(168, 85, 247, 1)']
            ],
            line: { color: 'rgba(255,255,255,0.1)', width: 1 }
        },
        hovertemplate: '<b>Category: %{y}</b><br>Competing Brands: %{x}<br>Total SKUs Found: %{customdata}<extra></extra>',
        customdata: topData.map(d => parseInt(d.matching_products))
    };

    const layout = {
        ...lightLayout,
        xaxis: { ...lightLayout.xaxis, title: 'Number of Competing Brands', type: 'linear' },
        margin: { t: 20, r: 20, l: 120, b: 50 },
        bargap: 0.2
    };

    Plotly.newPlot('chart-category-saturation', [trace], layout, {responsive: true, displayModeBar: false});
}

// ==========================================
// 3. Brand Health
// ==========================================
async function renderBrandHealth() {
    const data = await d3.csv(`${DATA_PATH}A5_brand_health.csv`);
    const topData = data.slice(0, 40);

    const trace = {
        type: 'scatter',
        mode: 'markers+text',
        x: topData.map(d => parseFloat(d.median_price)),
        y: topData.map(d => parseFloat(d.weighted_avg_rating)),
        text: topData.map(d => d.brand_clean),
        textposition: 'top center',
        textfont: { color: '#475569', size: 11 },
        marker: {
            size: topData.map(d => Math.sqrt(parseInt(d.total_reviews)) / 4),
            color: topData.map(d => parseFloat(d.weighted_avg_rating)),
            colorscale: [
                [0, 'rgba(52, 211, 153, 0.2)'],
                [1, 'rgba(52, 211, 153, 1)']
            ],
            showscale: true,
            colorbar: {
                title: 'Rating',
                tickfont: { color: '#475569' },
                thickness: 10
            },
            line: { color: 'rgba(0,0,0,0.1)', width: 1.5 }
        },
        hovertemplate: '<b>%{text}</b><br>Rating: %{y:.2f}<br>Median Price: Rp %{x:,.0f}<br>Total Reviews: %{customdata:,}<extra></extra>',
        customdata: topData.map(d => parseInt(d.total_reviews))
    };

    const layout = {
        ...lightLayout,
        xaxis: { ...lightLayout.xaxis, title: 'Median Price (IDR)', type: 'log' },
        yaxis: { ...lightLayout.yaxis, title: 'Weighted Avg Rating', type: 'linear', range: [4.0, 5.0] },
        margin: { t: 20, r: 40, l: 60, b: 50 },
        hovermode: 'closest'
    };

    Plotly.newPlot('chart-brand-health', [trace], layout, {responsive: true, displayModeBar: false});
}

// ==========================================
// 4. Trends
// ==========================================
async function renderDemandGap() {
    const data = await d3.csv(`${DATA_PATH}A4_demand_supply_gap.csv`);
    const validData = data.filter(d => parseFloat(d.demand_supply_ratio) > 0 && d.interpretation.indexOf('No matching') === -1);
    
    const colors = validData.map(d => {
        if (d.interpretation.includes('Underserved')) return 'rgba(52, 211, 153, 0.9)';
        if (d.interpretation.includes('Balanced')) return 'rgba(245, 158, 11, 0.8)';
        return 'rgba(239, 68, 68, 0.7)';
    });

    const trace = {
        type: 'scatter',
        mode: 'markers+text',
        x: validData.map(d => parseInt(d.matching_sku_count)),
        y: validData.map(d => parseFloat(d.avg_search_interest)),
        text: validData.map(d => d.keyword),
        textposition: 'top center',
        textfont: { size: 11, color: '#f1f5f9' },
        marker: {
            size: 14,
            color: colors,
            line: { color: '#1e293b', width: 1.5 },
            symbol: 'diamond'
        },
        hovertemplate: '<b>%{text}</b><br>Search Interest: %{y}<br>SKUs: %{x}<br>Ratio: %{customdata}<extra></extra>',
        customdata: validData.map(d => d.demand_supply_ratio)
    };

    const layout = {
        ...lightLayout,
        xaxis: { ...lightLayout.xaxis, title: 'Total Competing SKUs (Supply)', type: 'log' },
        yaxis: { ...lightLayout.yaxis, title: 'Search Volume (Demand)', type: 'linear' },
        margin: { t: 40, r: 20, l: 60, b: 50 },
        annotations: [
            { x: 0, y: 1.05, xref: 'paper', yref: 'paper', text: '🟩 Underserved  🟧 Balanced  🟥 Oversaturated', showarrow: false, font: {size: 11} }
        ]
    };

    Plotly.newPlot('chart-demand-gap', [trace], layout, {responsive: true, displayModeBar: false});
}

async function renderTrendMomentum() {
    const data = await d3.csv(`${DATA_PATH}A4_keyword_momentum.csv`);
    const topData = data.slice(0, 15);

    const trace = {
        type: 'bar',
        x: topData.map(d => d.keyword),
        y: topData.map(d => parseFloat(d.slope_per_week)),
        marker: { 
            color: 'rgba(245, 158, 11, 0.8)',
            line: { color: '#f59e0b', width: 2 }
        },
        hovertemplate: '<br><b>%{x}</b><br>Growth/Week: +%{y:.2f} pts<extra></extra>'
    };

    const layout = {
        ...lightLayout,
        yaxis: { ...lightLayout.yaxis, title: 'Weekly Growth (Slope)' },
        xaxis: { ...lightLayout.xaxis, tickangle: 45 },
        margin: { t: 20, r: 20, l: 60, b: 80 },
        bargap: 0.3
    };

    Plotly.newPlot('chart-trend-momentum', [trace], layout, {responsive: true, displayModeBar: false});
}

// ==========================================
// 5. Macro & Payments
// ==========================================
async function renderPaymentGrowth() {
    const qrisData = await d3.csv(`${DATA_PATH}A8_qris_growth.csv`);
    const emoneyData = await d3.csv(`${DATA_PATH}A8_emoney_growth.csv`);
    
    const years = qrisData.map(d => parseInt(d.Year));

    const qrisTrace = {
        type: 'scatter',
        mode: 'lines+markers',
        name: 'QRIS',
        x: years,
        y: qrisData.map(d => parseFloat(d.Transaction_Value_Trillion_IDR)),
        line: { color: '#22d3ee', width: 4, shape: 'spline' },
        marker: { size: 10, color: '#1e293b', line: { color: '#22d3ee', width: 2 } },
        fill: 'tozeroy',
        fillcolor: 'rgba(34, 211, 238, 0.1)'
    };

    const emoneyFiltered = emoneyData.filter(d => parseInt(d.Year) >= 2019);
    const emoneyTrace = {
        type: 'scatter',
        mode: 'lines+markers',
        name: 'E-Money',
        x: emoneyFiltered.map(d => parseInt(d.Year)),
        y: emoneyFiltered.map(d => parseFloat(d.Transaction_Value_Trillion_IDR)),
        line: { color: '#c084fc', width: 4, shape: 'spline' },
        marker: { size: 10, color: '#1e293b', line: { color: '#c084fc', width: 2 } },
        fill: 'tonexty',
        fillcolor: 'rgba(192, 132, 252, 0.1)'
    };

    const layout = {
        ...lightLayout,
        title: { text: 'Exponential Growth of Digital Payments (Trillion IDR)', font: { color: '#1e293b', size: 18 } },
        xaxis: { ...lightLayout.xaxis, title: 'Year', dtick: 1 },
        yaxis: { ...lightLayout.yaxis, title: 'Trillion IDR', type: 'log' },
        legend: { x: 0.05, y: 0.95, font: { color: '#1e293b', size: 14 }, bgcolor: 'rgba(0,0,0,0.5)' },
        hovermode: 'x unified'
    };

    Plotly.newPlot('chart-payments-growth', [emoneyTrace, qrisTrace], layout, {responsive: true, displayModeBar: false});
}

document.addEventListener('DOMContentLoaded', initDashboard);
