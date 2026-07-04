import pandas as pd
from pathlib import Path

def _calculate_days_to_failure(asset_risk: pd.DataFrame) -> int:
    """Uses linear extrapolation on recent risk deviation to estimate days until total failure (deviation=1.0)."""
    if len(asset_risk) < 6:
        return 10  # Default fallback if insufficient data
        
    dev_now = asset_risk.iloc[-1]['max_dev']
    dev_5d_ago = asset_risk.iloc[-6]['max_dev']
    
    daily_rate = (dev_now - dev_5d_ago) / 5
    
    if daily_rate > 0:
        days_to_failure = (1.0 - dev_now) / daily_rate
        return max(1, int(days_to_failure))
        
    return 999  # Stable or decreasing risk

def check_spares_linkage() -> None:
    """Evaluates assets in the 'Act' tier against inventory lead times to identify stockout risks."""
    base_dir = Path(__file__).resolve().parent
    risk_path = base_dir.parent / 'sentinel_risk_scores.csv'
    spares_path = base_dir.parent / 'sentinel_spares_reference.csv'
    
    risk_df = pd.read_csv(risk_path)
    spares_df = pd.read_csv(spares_path)
    
    risk_df['date'] = pd.to_datetime(risk_df['date'])
    
    alerts = []
    
    for asset_id in risk_df['asset_id'].unique():
        asset_risk = risk_df[risk_df['asset_id'] == asset_id].sort_values('date')
        latest_row = asset_risk.iloc[-1]
        
        # Only check spares linkage for assets in 'Act' tier
        if latest_row['tier'] == 'Act':
            days_to_failure = _calculate_days_to_failure(asset_risk)
            
            spare_info = spares_df[spares_df['asset_id'] == asset_id].iloc[0]
            lead_time = int(spare_info['lead_time_days'])
            in_stock = spare_info['in_stock'] == 'Y'
            
            stockout_risk = False
            if not in_stock and lead_time > days_to_failure:
                stockout_risk = True
                
            alerts.append({
                'date': latest_row['date'],
                'asset_id': asset_id,
                'tier': latest_row['tier'],
                'days_to_failure': days_to_failure,
                'part_name': spare_info['part_name'],
                'lead_time_days': lead_time,
                'in_stock': spare_info['in_stock'],
                'stockout_risk': stockout_risk
            })
            
    alerts_df = pd.DataFrame(alerts)
    output_path = base_dir.parent / 'sentinel_stockout_alerts.csv'
    alerts_df.to_csv(output_path, index=False)
    print(f"Generated stockout alerts at {output_path}")

if __name__ == "__main__":
    check_spares_linkage()
