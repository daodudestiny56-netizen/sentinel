import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from pathlib import Path
from datetime import timedelta
from typing import Tuple

st.set_page_config(page_title="Project Sentinel", layout="wide", page_icon="🛡️")

def inject_custom_css() -> None:
    """Injects custom styling for metric cards and alerts."""
    st.markdown("""
        <style>
        .metric-card {
            background-color: #1E293B;
            padding: 20px;
            border-radius: 10px;
            color: white;
            margin-bottom: 20px;
            box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.1);
        }
        .status-Normal { border-left: 5px solid #22c55e; }
        .status-Watch { border-left: 5px solid #f59e0b; }
        .status-Act { border-left: 5px solid #ef4444; }
        
        .alert-box {
            background-color: #7f1d1d;
            color: #fecaca;
            padding: 15px;
            border-radius: 8px;
            border: 1px solid #ef4444;
            margin-top: 20px;
            font-weight: bold;
        }
        </style>
    """, unsafe_allow_html=True)

@st.cache_data
def load_data() -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Loads all system data files, ensuring datetime parsing."""
    base_dir = Path(__file__).resolve().parent
    
    try:
        hist_df = pd.read_csv(base_dir.parent / 'sentinel_historian_data.csv')
        hist_df['timestamp'] = pd.to_datetime(hist_df['timestamp'])
        
        risk_df = pd.read_csv(base_dir.parent / 'sentinel_risk_scores.csv')
        risk_df['date'] = pd.to_datetime(risk_df['date'])
        
        spares_df = pd.read_csv(base_dir.parent / 'sentinel_spares_reference.csv')
        
        alerts_path = base_dir.parent / 'sentinel_stockout_alerts.csv'
        alerts_df = pd.DataFrame()
        if alerts_path.exists():
            alerts_df = pd.read_csv(alerts_path)
            if not alerts_df.empty:
                alerts_df['date'] = pd.to_datetime(alerts_df['date'])
                
        return hist_df, risk_df, spares_df, alerts_df
    except FileNotFoundError:
        st.error("Data files not found. Please run the data generation and model scripts first.")
        st.stop()

def render_workflow_strip(tier: str, asset_id: str, max_dev: float) -> None:
    """Renders the escalation workflow UI depending on asset state and type."""
    st.markdown("### Escalation Workflow")
    
    # Specific benign override for Cement Mill process event
    is_benign_event = (asset_id == 'CEM-01') and (max_dev > 0.10) and (tier != 'Act')
    
    if is_benign_event:
        workflow_html = f"""
        <div style="display: flex; justify-content: space-between; background-color: #1e293b; padding: 20px; border-radius: 10px;">
            <div style="text-align: center; color: white;">
                <div style="width: 30px; height: 30px; border-radius: 15px; background-color: #3b82f6; margin: 0 auto 10px auto;"></div>
                <b>Logged</b><br/>No action required (Process Event)
            </div>
            <div style="flex-grow: 1; border-top: 2px dashed #475569; margin-top: 15px; margin-left: 10px; margin-right: 10px;"></div>
            <div style="text-align: center; color: #64748b;">
                <div style="width: 30px; height: 30px; border-radius: 15px; background-color: #475569; margin: 0 auto 10px auto;"></div>
                <b>Routine Inspection</b>
            </div>
            <div style="flex-grow: 1; border-top: 2px dashed #475569; margin-top: 15px; margin-left: 10px; margin-right: 10px;"></div>
            <div style="text-align: center; color: #64748b;">
                <div style="width: 30px; height: 30px; border-radius: 15px; background-color: #475569; margin: 0 auto 10px auto;"></div>
                <b>Act</b>
            </div>
        </div>
        """
    else:
        workflow_html = f"""
        <div style="display: flex; justify-content: space-between; background-color: #1e293b; padding: 20px; border-radius: 10px;">
            <div style="text-align: center; color: {'white' if tier in ['Normal', 'Watch', 'Act'] else '#64748b'};">
                <div style="width: 30px; height: 30px; border-radius: 15px; background-color: {'#22c55e' if tier == 'Normal' else '#475569'}; margin: 0 auto 10px auto;"></div>
                <b>Normal</b><br/>No action
            </div>
            <div style="flex-grow: 1; border-top: 2px dashed #475569; margin-top: 15px; margin-left: 10px; margin-right: 10px;"></div>
            <div style="text-align: center; color: {'white' if tier in ['Watch', 'Act'] else '#64748b'};">
                <div style="width: 30px; height: 30px; border-radius: 15px; background-color: {'#f59e0b' if tier == 'Watch' else '#475569'}; margin: 0 auto 10px auto;"></div>
                <b>Watch</b><br/>Routine Inspection Queued
            </div>
            <div style="flex-grow: 1; border-top: 2px dashed #475569; margin-top: 15px; margin-left: 10px; margin-right: 10px;"></div>
            <div style="text-align: center; color: {'white' if tier == 'Act' else '#64748b'};">
                <div style="width: 30px; height: 30px; border-radius: 15px; background-color: {'#ef4444' if tier == 'Act' else '#475569'}; margin: 0 auto 10px auto;"></div>
                <b>Act</b><br/>Work Order Auto-Flagged<br/>Engineer Sign-off Required
            </div>
        </div>
        """
    st.markdown(workflow_html, unsafe_allow_html=True)

def main() -> None:
    inject_custom_css()
    hist_df, risk_df, spares_df, alerts_df = load_data()

    st.title("Project Sentinel")
    st.subheader("Predictive Reliability & Spares Intelligence System")

    st.markdown("### Fleet Overview")
    latest_date = risk_df['date'].max()
    latest_risk = risk_df[risk_df['date'] == latest_date]

    # Create 3 columns for fleet overview (wraps nicely for 6 assets)
    cols = st.columns(3)
    for idx, row in latest_risk.iterrows():
        col = cols[idx % 3]
        with col:
            plant_name = hist_df[hist_df['asset_id'] == row['asset_id']]['plant'].iloc[0]
            st.markdown(f"""
            <div class="metric-card status-{row['tier']}">
                <h4>{row['asset_id']} - {plant_name}</h4>
                <p>Risk Score: <strong>{row['risk_score']}/100 ({row['tier']})</strong></p>
                <p style="font-size: 0.9em; color: #cbd5e1;">{row['driving_factor']}</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")

    selected_asset = st.sidebar.selectbox("Select Asset for Drill-down", hist_df['asset_id'].unique())
    asset_hist = hist_df[hist_df['asset_id'] == selected_asset]
    asset_risk = risk_df[risk_df['asset_id'] == selected_asset]
    asset_spares = spares_df[spares_df['asset_id'] == selected_asset].iloc[0]

    last_30_days_hist = asset_hist[asset_hist['timestamp'] >= (asset_hist['timestamp'].max() - timedelta(days=30))]
    latest_asset_risk = asset_risk.iloc[-1]

    st.header(f"Asset Details: {selected_asset} ({asset_hist['asset_type'].iloc[0]})")

    col1, col2 = st.columns([2, 1])

    with col2:
        st.markdown("### Current Risk Status")
        tier = latest_asset_risk['tier']
        color = "green" if tier == "Normal" else "orange" if tier == "Watch" else "red"
        st.markdown(f"<h1 style='color: {color}; margin-bottom: 0;'>{latest_asset_risk['risk_score']} / 100</h1>", unsafe_allow_html=True)
        st.markdown(f"**Tier:** {tier}")
        st.markdown(f"**Driving Factor:** {latest_asset_risk['driving_factor']}")
        
        st.markdown("### Spares Intelligence")
        st.write(f"**Required Part:** {asset_spares['part_name']}")
        st.write(f"**Lead Time:** {asset_spares['lead_time_days']} days")
        
        in_stock = asset_spares['in_stock'] == 'Y'
        if in_stock:
            st.success("✅ Part In Stock")
        else:
            st.warning("⚠️ Part Out of Stock")
            
        if not alerts_df.empty:
            asset_alert = alerts_df[alerts_df['asset_id'] == selected_asset]
            if not asset_alert.empty and asset_alert.iloc[-1]['stockout_risk']:
                alert = asset_alert.iloc[-1]
                st.markdown(f"""
                <div class="alert-box">
                    🚨 STOCKOUT RISK DETECTED<br/><br/>
                    Part unavailable. Procurement lead time ({alert['lead_time_days']} days) exceeds estimated failure runway ({alert['days_to_failure']} days).<br/>
                    Expected downtime extension: {alert['lead_time_days'] - alert['days_to_failure']} days.
                </div>
                """, unsafe_allow_html=True)

    with col1:
        st.markdown("### 30-Day Trend")
        feature_map = {
            'Vibration': 'vibration_mm_s',
            'Temperature': 'temperature_c',
            'Motor Current': 'motor_current_a',
            'Feed Rate Variability': 'feed_rate_variability_pct'
        }
        
        driving_factor = str(latest_asset_risk['driving_factor']) if pd.notna(latest_asset_risk['driving_factor']) else 'None'
        if driving_factor != 'None' and driving_factor != 'nan':
            # Extract the feature name by splitting at the first digit (e.g. "Vibration 32%..." -> "Vibration")
            feature_str = driving_factor.split(' ')[0]
            if "Feed Rate Variability" in driving_factor:
                feature_name = "Feed Rate Variability"
            elif "Motor Current" in driving_factor:
                feature_name = "Motor Current"
            else:
                feature_name = feature_str
        else:
            feature_name = 'Vibration'
            
        y_col = feature_map.get(feature_name, 'vibration_mm_s')
        
        first_14_days = asset_hist.head(14 * 24)
        baseline_val = first_14_days[y_col].mean()
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=last_30_days_hist['timestamp'], y=last_30_days_hist[y_col], 
                                 mode='lines', name=feature_name, line=dict(color='#3b82f6')))
        
        fig.add_hline(y=baseline_val, line_dash="dash", line_color="green", annotation_text="Baseline")
        fig.add_hline(y=baseline_val * 2.0, line_dash="dash", line_color="red", annotation_text="Critical Threshold")
        
        fig.update_layout(
            title=f"{feature_name} Trend vs Baseline",
            xaxis_title="Date",
            yaxis_title=feature_name,
            template="plotly_dark",
            margin=dict(l=0, r=0, t=40, b=0)
        )
        st.plotly_chart(fig, use_container_width=True)
        
    st.markdown("---")
    render_workflow_strip(tier, selected_asset, latest_asset_risk['max_dev'])

if __name__ == "__main__":
    main()
