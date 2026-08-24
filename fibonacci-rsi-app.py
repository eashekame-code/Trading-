import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# App configuration
st.set_page_config(
    page_title="Fibonacci Extensions & RSI Confluence Dashboard",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Fibonacci Extensions & RSI Confluence Dashboard")
st.markdown("""
This interactive application helps you calculate **Fibonacci Extensions** based on the three-point system (Points A, B, and C) and find confluence with the **Relative Strength Index (RSI)** to spot trend exhaustion zones.
""")

# --- HELPER FUNCTIONS FOR CALCULATIONS ---
def calculate_fib_extensions(pt_a, pt_b, pt_c, direction="Uptrend"):
    """
    Calculates Fibonacci Extensions based on the 3-point system:
    Uptrend: Initial Trend = B - A; Price Extension = C + (Initial Trend * Ratio)
    Downtrend: Initial Trend = A - B; Price Extension = C - (Initial Trend * Ratio)
    """
    ratios = {
        "61.8%": 0.618,
        "100.0%": 1.000,
        "127.2%": 1.272,
        "138.2%": 1.382,
        "161.8% (Golden Ratio)": 1.618,
        "261.8%": 2.618
    }
    
    if direction == "Uptrend":
        initial_trend = pt_b - pt_a
        results = {}
        for label, ratio in ratios.items():
            multiple = initial_trend * ratio
            results[label] = pt_c + multiple
    else: # Downtrend
        initial_trend = pt_a - pt_b
        results = {}
        for label, ratio in ratios.items():
            multiple = initial_trend * ratio
            results[label] = pt_c - multiple
            
    return initial_trend, results

def calculate_rsi(prices, period=14):
    """Calculates the standard Relative Strength Index (RSI)."""
    deltas = np.diff(prices)
    seed = deltas[:period+1]
    up = seed[seed >= 0].sum() / period
    down = -seed[seed < 0].sum() / period
    rs = up / down if down != 0 else 0
    rsi = np.zeros_like(prices)
    rsi[:period] = 100. - 100. / (1. + rs)

    for i in range(period, len(prices)):
        delta = deltas[i - 1]
        if delta > 0:
            upval = delta
            downval = 0.
        else:
            upval = 0.
            downval = -delta

        up = (up * (period - 1) + upval) / period
        down = (down * (period - 1) + downval) / period
        rs = up / down if down != 0 else 0
        rsi[i] = 100. - 100. / (1. + rs)
        
    return rsi

# --- GENERATE REALISTIC SIMULATED DATA ---
@st.cache_data
def generate_mock_data(asset_type="BTC/USDT"):
    """Generates a realistic simulated price series with a clear A-B-C Fibonacci structure."""
    np.random.seed(42)
    periods = 100
    
    if asset_type == "BTC/USDT":
        # Simulate a classical crypto cycle: base, strong rally (A-B), correction (B-C), trend continuation
        base_price = 50000.0
        prices = []
        current = base_price
        
        for i in range(periods):
            if i < 20: # Consolidating base
                current += np.random.normal(50, 150)
            elif i >= 20 and i < 50: # Strong Rally (Point A to Point B)
                current += np.random.normal(500, 300)
            elif i >= 50 and i < 70: # Corrective Pullback (Point B to Point C)
                current += np.random.normal(-400, 200)
            else: # Resume uptrend towards extensions
                current += np.random.normal(600, 350)
            prices.append(current)
            
        df = pd.DataFrame({"Close": prices})
        df["Open"] = df["Close"].shift(1).fillna(base_price) + np.random.normal(0, 50, periods)
        df["High"] = df[["Open", "Close"]].max(axis=1) + np.abs(np.random.normal(150, 80, periods))
        df["Low"] = df[["Open", "Close"]].min(axis=1) - np.abs(np.random.normal(150, 80, periods))
        
        # Explicit coordinates for plotting A-B-C
        pt_a_idx, pt_b_idx, pt_c_idx = 20, 50, 70
        
    else: # EUR/USD
        base_price = 1.0800
        prices = []
        current = base_price
        for i in range(periods):
            if i < 20:
                current += np.random.normal(0.0001, 0.0010)
            elif i >= 20 and i < 50: # Rally
                current += np.random.normal(0.0015, 0.0008)
            elif i >= 50 and i < 70: # Correction
                current += np.random.normal(-0.0012, 0.0007)
            else: # Trend Continuation
                current += np.random.normal(0.0018, 0.0010)
            prices.append(current)
            
        df = pd.DataFrame({"Close": prices})
        df["Open"] = df["Close"].shift(1).fillna(base_price) + np.random.normal(0, 0.0002, periods)
        df["High"] = df[["Open", "Close"]].max(axis=1) + np.abs(np.random.normal(0.0004, 0.0002, periods))
        df["Low"] = df[["Open", "Close"]].min(axis=1) - np.abs(np.random.normal(0.0004, 0.0002, periods))
        
        pt_a_idx, pt_b_idx, pt_c_idx = 20, 50, 70
        
    df["RSI"] = calculate_rsi(df["Close"].values)
    return df, pt_a_idx, pt_b_idx, pt_c_idx

# --- SIDEBAR CONTROL PANEL ---
st.sidebar.header("🛠️ Settings & Parameters")

# Asset Selector
asset_selection = st.sidebar.selectbox("Select Asset Class", ["BTC/USDT (Crypto)", "EUR/USD (Forex)"])
asset_slug = "BTC/USDT" if "BTC/USDT" in asset_selection else "EUR/USD"

df, def_a, def_b, def_c = generate_mock_data(asset_slug)

# Retrieve automatic prices for default points
price_a_default = float(round(df["Low"].iloc[def_a], 2 if asset_slug == "BTC/USDT" else 5))
price_b_default = float(round(df["High"].iloc[def_b], 2 if asset_slug == "BTC/USDT" else 5))
price_c_default = float(round(df["Low"].iloc[def_c], 2 if asset_slug == "BTC/USDT" else 5))

direction = st.sidebar.radio("Market Direction", ["Uptrend", "Downtrend"])

st.sidebar.markdown("### 📍 Adjust Anchor Points (A-B-C)")
if direction == "Uptrend":
    pt_a = st.sidebar.number_input("Point A - Swing Low Start", value=price_a_default, step=100.0 if asset_slug == "BTC/USDT" else 0.001, format="%.2f" if asset_slug == "BTC/USDT" else "%.5f")
    pt_b = st.sidebar.number_input("Point B - Swing High Peak", value=price_b_default, step=100.0 if asset_slug == "BTC/USDT" else 0.001, format="%.2f" if asset_slug == "BTC/USDT" else "%.5f")
    pt_c = st.sidebar.number_input("Point C - Retracement Low", value=price_c_default, step=100.0 if asset_slug == "BTC/USDT" else 0.001, format="%.2f" if asset_slug == "BTC/USDT" else "%.5f")
    
    # Validation checks
    if pt_c < pt_a:
        st.sidebar.error("⚠️ Pitfall Alert: Point C cannot be lower than Point A in an uptrend.")
    if pt_b < pt_a:
        st.sidebar.error("⚠️ Setup Error: Point B must be higher than Point A.")
else:
    pt_a = st.sidebar.number_input("Point A - Swing High Start", value=price_b_default, step=100.0 if asset_slug == "BTC/USDT" else 0.001, format="%.2f" if asset_slug == "BTC/USDT" else "%.5f")
    pt_b = st.sidebar.number_input("Point B - Swing Low Bottom", value=price_a_default, step=100.0 if asset_slug == "BTC/USDT" else 0.001, format="%.2f" if asset_slug == "BTC/USDT" else "%.5f")
    pt_c = st.sidebar.number_input("Point C - Retracement High", value=price_c_default + (price_b_default - price_c_default)*0.5, step=100.0 if asset_slug == "BTC/USDT" else 0.001, format="%.2f" if asset_slug == "BTC/USDT" else "%.5f")
    
    # Validation checks
    if pt_c > pt_a:
        st.sidebar.error("⚠️ Pitfall Alert: Point C cannot be higher than Point A in a downtrend.")
    if pt_b > pt_a:
        st.sidebar.error("⚠️ Setup Error: Point B must be lower than Point A.")

# RSI Settings
st.sidebar.markdown("### 📈 RSI Parameters")
rsi_period = st.sidebar.slider("RSI Period", 5, 30, 14)
rsi_overbought = st.sidebar.slider("Overbought Level", 60, 85, 70)
rsi_oversold = st.sidebar.slider("Oversold Level", 15, 40, 30)

# --- CALCULATIONS ---
initial_trend, extensions = calculate_fib_extensions(pt_a, pt_b, pt_c, direction)

# --- LAYOUT SPLIT ---
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📊 Price Chart & RSI Overlay")
    
    # Set up interactive plot with subplots
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, 
                        vertical_spacing=0.08, 
                        row_width=[0.3, 0.7])
    
    # Add Candlestick Chart
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df["Open"],
        high=df["High"],
        low=df["Low"],
        close=df["Close"],
        name=asset_slug
    ), row=1, col=1)
    
    # Plot Anchor Points
    fig.add_trace(go.Scatter(
        x=[def_a, def_b, def_c],
        y=[pt_a, pt_b, pt_c],
        mode="markers+text",
        text=["Point A", "Point B", "Point C"],
        textposition="top center",
        marker=dict(color="orange", size=12, symbol="diamond"),
        name="Anchors"
    ), row=1, col=1)
    
    # Add Horizontal Extension Lines
    colors = ["#3b5998", "#228B22", "#FF8C00", "#FF4500", "#FF0000", "#8B0000"]
    for i, (label, val) in enumerate(extensions.items()):
        fig.add_hline(
            y=val, 
            line_dash="dash", 
            line_color=colors[i % len(colors)],
            annotation_text=f"{label} ({round(val, 2 if asset_slug == 'BTC/USDT' else 5)})",
            annotation_position="top right",
            row=1, col=1
        )
        
    # Plot RSI Chart
    fig.add_trace(go.Scatter(
        x=df.index,
        y=df["RSI"],
        line=dict(color="#9932CC", width=2),
        name="RSI"
    ), row=2, col=1)
    
    # RSI Threshold lines
    fig.add_hline(y=rsi_overbought, line_dash="dot", line_color="red", row=2, col=1)
    fig.add_hline(y=rsi_oversold, line_dash="dot", line_color="green", row=2, col=1)
    fig.add_hrect(y0=rsi_oversold, y1=rsi_overbought, fillcolor="rgba(153, 50, 204, 0.05)", line_width=0, row=2, col=1)
    
    fig.update_layout(
        height=650,
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        margin=dict(l=20, r=20, t=30, b=20)
    )
    
    st.plotly_chart(fig, use_container_width=True)

with col2:
    st.subheader("📐 Fibonacci Price Projections")
    
    # Display formula explanation
    st.info(f"""
    **Current Formula Setup ({direction}):**
    *   **Initial Trend Magnitude:** {round(initial_trend, 2 if asset_slug == 'BTC/USDT' else 5)}
    *   **Formula:** `Price Extension = Point C {'+' if direction == 'Uptrend' else '-'} (Initial Trend * Ratio)`
    """)
    
    # Display values in a table
    table_data = []
    for label, price in extensions.items():
        table_data.append({
            "Extension Ratio": label,
            "Target Price": f"{price:,.2f}" if asset_slug == "BTC/USDT" else f"{price:.5f}"
        })
    st.table(pd.DataFrame(table_data))
    
    # --- CONFLUENCE RADAR & REAL-TIME STRATEGY TIPS ---
    st.subheader("🎯 Real-Time Confluence Signals")
    
    current_price = df["Close"].iloc[-1]
    current_rsi = df["RSI"].iloc[-1]
    
    st.write(f"**Current Price:** `{current_price:,.2f}` | **Current RSI:** `{current_rsi:.1f}`")
    
    # Check if price is near any extension level (within 1.5% for crypto, 0.1% for Forex)
    threshold = 0.015 if asset_slug == "BTC/USDT" else 0.001
    near_level = False
    
    for label, target in extensions.items():
        pct_diff = abs(current_price - target) / target
        if pct_diff <= threshold:
            st.warning(f"⚠️ **Price approaching {label} Target!** (Diff: {pct_diff:.2%})")
            near_level = True
            
            # Check RSI confluence
            if current_rsi >= rsi_overbought:
                st.error(f"🚨 **Divergence / Exhaustion Alert:** Price is testing the {label} extension while RSI is Overbought ({current_rsi:.1f}). High reversal risk.")
            elif current_rsi <= rsi_oversold:
                st.success(f"💚 **Oversold Support Alert:** Price is testing {label} downside extension while RSI is Oversold ({current_rsi:.1f}). Potential bounce zone.")
            else:
                st.info("ℹ️ Price is testing this level with neutral momentum. Watch for candles to confirm market reaction.")
                
    if not near_level:
        st.write("🟢 No active extension zones are currently being tested. Trend is progressing toward projected targets.")

# --- EDUCATIONAL CHEAT SHEET ---
st.markdown("---")
st.subheader("📘 Fibonacci Extensions Cheat Sheet")
cols = st.columns(3)
with cols[0]:
    st.markdown("""
    **Primary Levels:**
    *   **61.8%:** First key level. Often a minor profit target where price consolidated temporarily.
    *   **100.0%:** Equal Move target. The second leg matches the initial impulse leg perfectly. Very heavy psychological zone.
    """)
with cols[1]:
    st.markdown("""
    **Core Target Zones:**
    *   **127.2% - 138.2%:** Moderate continuation zone where traders aggressively scale out of long positions or tighten trailing stops.
    *   **161.8%:** **The Golden Ratio**. Major turning point / trend exhaustion level. Pullback probability is highly elevated.
    """)
with cols[2]:
    st.markdown("""
    **Strict Checklist for Valid Anchors:**
    1.  **Point A:** The origin of the major swing trend.
    2.  **Point B:** The extreme point right before a correction is triggered.
    3.  **Point C:** The low/high of the pullback. **Must not break Point A's origin!** If it does, the model is invalid.
    """)
