import pandas as pd
import sys

def convert_sheet_to_csv(excel_file, sheet_name, output_csv):
    try:
        # Load the specific sheet from the Excel file
        df = pd.read_excel(excel_file, sheet_name=sheet_name, engine='xlrd')
        
        # Save to CSV
        df.to_csv(output_csv, index=False, encoding='utf-8')
        print(f"Successfully converted '{sheet_name}' from '{excel_file}' to '{output_csv}'")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    excel_file = 'alimentos.xls'
    sheet_name = 'Alimentos-400'
    output_csv = 'alimentos_400.csv'
    
    convert_sheet_to_csv(excel_file, sheet_name, output_csv)
