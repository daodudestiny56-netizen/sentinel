import pandas as pd
from pathlib import Path

def generate_spares_reference() -> None:
    """Generates the static reference data mapping assets to critical spare parts and their stock levels."""
    
    # Adding the new assets: Crusher (out of stock), Cement Mill (in stock), Packing Equipment (in stock)
    spares_data = [
        {
            'asset_id': 'RM-01',
            'asset_type': 'Raw mill bearing',
            'part_name': 'Main Trunnion Bearing Insert',
            'lead_time_days': 45,
            'in_stock': 'N'
        },
        {
            'asset_id': 'KD-01',
            'asset_type': 'Kiln drive',
            'part_name': 'Pinion Gear Assembly',
            'lead_time_days': 120,
            'in_stock': 'N'
        },
        {
            'asset_id': 'CM-01',
            'asset_type': 'Coal mill',
            'part_name': 'Grinding Roller',
            'lead_time_days': 30,
            'in_stock': 'Y'
        },
        {
            'asset_id': 'CR-01',
            'asset_type': 'Crusher',
            'part_name': 'Crusher Hammer/Liner Set',
            'lead_time_days': 60,
            'in_stock': 'N'
        },
        {
            'asset_id': 'CEM-01',
            'asset_type': 'Cement Mill',
            'part_name': 'Mill Trunnion Sensor',
            'lead_time_days': 10,
            'in_stock': 'Y'
        },
        {
            'asset_id': 'PK-01',
            'asset_type': 'Packing Equipment',
            'part_name': 'Bag Weight Load Cell',
            'lead_time_days': 14,
            'in_stock': 'Y'
        }
    ]
    
    df = pd.DataFrame(spares_data)
    
    output_path = Path(__file__).resolve().parent.parent / 'sentinel_spares_reference.csv'
    df.to_csv(output_path, index=False)
    print(f"Generated spares reference data at {output_path}")

if __name__ == "__main__":
    generate_spares_reference()
