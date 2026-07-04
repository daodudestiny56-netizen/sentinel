import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Any

def _inject_vibration_temp_degradation(df: pd.DataFrame, start_idx: int, total_hours: int) -> None:
    """Simulates an exponential drift in vibration followed by a sudden temperature spike."""
    deg_length = total_hours - start_idx
    vib_drift = np.exp(np.linspace(0, 2.5, deg_length)) - 1
    df.loc[start_idx:, 'vibration_mm_s'] += vib_drift * 2
    
    temp_spike_idx = total_hours - (3 * 24)
    if temp_spike_idx > 0:
        temp_drift = np.exp(np.linspace(0, 3, total_hours - temp_spike_idx)) - 1
        df.loc[temp_spike_idx:, 'temperature_c'] += temp_drift * 3

def _inject_current_degradation(df: pd.DataFrame, start_idx: int, total_hours: int) -> None:
    """Simulates an exponential drift in motor current with a slow temperature increase."""
    deg_length = total_hours - start_idx
    current_drift = np.exp(np.linspace(0, 2, deg_length)) - 1
    df.loc[start_idx:, 'motor_current_a'] += current_drift * 40
    df.loc[start_idx:, 'temperature_c'] += np.linspace(0, 20, deg_length)

def _inject_concurrent_degradation(df: pd.DataFrame, start_idx: int, total_hours: int) -> None:
    """Simulates concurrent exponential drifting of vibration and temperature."""
    deg_length = total_hours - start_idx
    drift = np.exp(np.linspace(0, 2, deg_length)) - 1
    df.loc[start_idx:, 'vibration_mm_s'] += drift * 1.5
    df.loc[start_idx:, 'temperature_c'] += drift * 5

def _inject_crusher_wear(df: pd.DataFrame, start_idx: int, total_hours: int) -> None:
    """Simulates gradual co-rise in vibration and motor current indicative of liner/bearing wear."""
    deg_length = total_hours - start_idx
    drift = np.exp(np.linspace(0, 1.8, deg_length)) - 1
    df.loc[start_idx:, 'vibration_mm_s'] += drift * 2.5  # Reaches >14 mm/s
    df.loc[start_idx:, 'motor_current_a'] += drift * 45  # Reaches >320 A

def _inject_benign_process_event(df: pd.DataFrame, event_start_day: int, total_hours: int) -> None:
    """Simulates a short-lived rise in vibration/temp that decays back to normal (no repair needed)."""
    start_idx = event_start_day * 24
    event_length = 5 * 24 # 5 days total for the event
    
    if start_idx + event_length > total_hours:
        event_length = total_hours - start_idx
        
    if event_length > 0:
        # Create a bell curve shape for the event
        x = np.linspace(-3, 3, event_length)
        bell_curve = np.exp(-0.5 * x**2)
        
        # Vibration peaks ~40% above baseline (baseline is ~4.0, so +1.6)
        df.loc[start_idx:start_idx+event_length-1, 'vibration_mm_s'] += bell_curve * 1.6
        # Temp peaks ~30% above baseline (baseline is ~55.0, so +16.5)
        df.loc[start_idx:start_idx+event_length-1, 'temperature_c'] += bell_curve * 16.5

def _inject_shallow_drift(df: pd.DataFrame, start_idx: int, total_hours: int) -> None:
    """Simulates a slow, shallow drift in feed rate variability that plateaus."""
    deg_length = total_hours - start_idx
    # Logistic-like plateau shape
    x = np.linspace(-3, 3, deg_length)
    plateau_curve = 1 / (1 + np.exp(-x))
    
    # Base variability is ~5%, elevates to ~15% (+10%)
    df.loc[start_idx:, 'feed_rate_variability_pct'] += plateau_curve * 10.0

def _assign_ground_truth_status(df: pd.DataFrame, start_idx: int, total_hours: int, is_benign: bool = False, is_plateau: bool = False) -> None:
    """Labels the status based on how close the equipment is to the point of failure."""
    df['status'] = 'Normal'
    if is_benign:
        return # Never fails
        
    if is_plateau:
        # Reaches watch/degrading state but stays there
        df.loc[start_idx:, 'status'] = 'Degrading'
        return

    for i in range(start_idx, total_hours):
        hours_until_end = total_hours - i
        if hours_until_end <= 24:
            df.loc[i, 'status'] = 'Failed'
        elif hours_until_end <= 72:
            df.loc[i, 'status'] = 'Critical'
        else:
            df.loc[i, 'status'] = 'Degrading'

def generate_asset_data(asset: Dict[str, Any], timestamps: pd.DatetimeIndex, total_hours: int) -> pd.DataFrame:
    """Generates synthetic historian data for a single asset."""
    df = pd.DataFrame({'timestamp': timestamps})
    df['asset_id'] = asset['asset_id']
    df['asset_type'] = asset['asset_type']
    df['plant'] = asset['plant']
    
    df['vibration_mm_s'] = np.random.normal(asset['vib_normal'][0], asset['vib_normal'][1], total_hours)
    df['temperature_c'] = np.random.normal(asset['temp_normal'][0], asset['temp_normal'][1], total_hours)
    df['motor_current_a'] = np.random.normal(asset['current_normal'][0], asset['current_normal'][1], total_hours)
    df['feed_rate_variability_pct'] = np.random.normal(asset.get('feed_variability_normal', (5.0, 1.0))[0], asset.get('feed_variability_normal', (5.0, 1.0))[1], total_hours)
    
    deg_start_day = asset.get('degradation_start_day', 0)
    deg_start_idx = deg_start_day * 24
    deg_type = asset.get('degradation_type')
    
    if deg_type == 'vibration_temp':
        _inject_vibration_temp_degradation(df, deg_start_idx, total_hours)
    elif deg_type == 'current':
        _inject_current_degradation(df, deg_start_idx, total_hours)
    elif deg_type == 'vib_temp_concurrent':
        _inject_concurrent_degradation(df, deg_start_idx, total_hours)
    elif deg_type == 'crusher_wear':
        _inject_crusher_wear(df, deg_start_idx, total_hours)
    elif deg_type == 'benign_process_event':
        _inject_benign_process_event(df, asset['event_start_day'], total_hours)
    elif deg_type == 'shallow_drift':
        _inject_shallow_drift(df, deg_start_idx, total_hours)
    
    # Random environmental noise spikes
    spike_indices = np.random.choice(df.index, size=int(total_hours * 0.01), replace=False)
    df.loc[spike_indices, 'vibration_mm_s'] += np.random.uniform(2, 5, len(spike_indices))
    
    df['vibration_mm_s'] = df['vibration_mm_s'].clip(lower=0.1)
    df['temperature_c'] = df['temperature_c'].clip(lower=20.0)
    df['motor_current_a'] = df['motor_current_a'].clip(lower=10.0)
    df['feed_rate_variability_pct'] = df['feed_rate_variability_pct'].clip(lower=0.0)
    
    start_run_hours = np.random.randint(500, 2000)
    df['run_hours_since_maintenance'] = start_run_hours + np.arange(total_hours)
    
    _assign_ground_truth_status(
        df, 
        deg_start_idx if deg_type != 'benign_process_event' else asset['event_start_day'] * 24, 
        total_hours,
        is_benign=(deg_type == 'benign_process_event'),
        is_plateau=(deg_type == 'shallow_drift')
    )
    return df

def generate_data() -> None:
    """Orchestrates the creation of the historian dataset across all assets."""
    np.random.seed(42)
    
    days = 90
    total_hours = days * 24
    start_date = datetime.now() - timedelta(days=days)
    timestamps = pd.date_range(start=start_date, periods=total_hours, freq='h')
    
    assets = [
        {
            'asset_id': 'RM-01',
            'asset_type': 'Raw mill bearing',
            'plant': 'Obajana',
            'vib_normal': (3.0, 0.5),
            'temp_normal': (50.0, 2.0),
            'current_normal': (100.0, 5.0),
            'degradation_start_day': 75,
            'degradation_type': 'vibration_temp'
        },
        {
            'asset_id': 'KD-01',
            'asset_type': 'Kiln drive',
            'plant': 'Ibese',
            'vib_normal': (2.0, 0.3),
            'temp_normal': (60.0, 3.0),
            'current_normal': (350.0, 10.0),
            'degradation_start_day': 75,
            'degradation_type': 'current'
        },
        {
            'asset_id': 'CM-01',
            'asset_type': 'Coal mill',
            'plant': 'Gboko',
            'vib_normal': (4.0, 0.6),
            'temp_normal': (70.0, 4.0),
            'current_normal': (150.0, 8.0),
            'degradation_start_day': 83,
            'degradation_type': 'vib_temp_concurrent'
        },
        {
            'asset_id': 'CR-01',
            'asset_type': 'Crusher',
            'plant': 'Okpella',
            'vib_normal': (5.5, 0.5),
            'temp_normal': (55.0, 3.0),
            'current_normal': (185.0, 15.0),
            'degradation_start_day': 78,
            'degradation_type': 'crusher_wear'
        },
        {
            'asset_id': 'CEM-01',
            'asset_type': 'Cement Mill',
            'plant': 'Obajana',
            'vib_normal': (4.0, 0.5),
            'temp_normal': (55.0, 5.0),
            'current_normal': (200.0, 10.0),
            'event_start_day': 70, # Spike happens at day 70 so it shows in 30-day window
            'degradation_type': 'benign_process_event'
        },
        {
            'asset_id': 'PK-01',
            'asset_type': 'Packing Equipment',
            'plant': 'Gboko',
            'vib_normal': (3.0, 0.4),
            'temp_normal': (40.0, 2.0),
            'current_normal': (50.0, 2.0),
            'feed_variability_normal': (5.0, 1.0),
            'degradation_start_day': 25,
            'degradation_type': 'shallow_drift'
        }
    ]
    
    all_data = [generate_asset_data(asset, timestamps, total_hours) for asset in assets]
    final_df = pd.concat(all_data, ignore_index=True)
    
    output_path = Path(__file__).resolve().parent.parent / 'sentinel_historian_data.csv'
    final_df.to_csv(output_path, index=False)
    print(f"Generated synthetic historian data at {output_path}")

if __name__ == "__main__":
    generate_data()
