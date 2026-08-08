import os
import pandas as pd
import pg8000
from dotenv import load_dotenv

# Load .env from project root
load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '../.env'))

DB_HOST = os.getenv('DB_HOST')
DB_PORT = int(os.getenv('DB_PORT', 5432))
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')

def main():
    # 1. Load the cleaned CSV
    csv_path = os.path.join(os.path.dirname(__file__), 'sensor_data_cleaned.csv')
    df = pd.read_csv(csv_path)

    # 2. Convert pandas NaN to Python None for SQL NULL
    df = df.where(pd.notnull(df), None)

    # 3. Create tuples matching exact table column order
    sensor_records = [
        (
            int(row['location_id']),
            row['sensor_name'],
            row['sensor_description'],
            row['location_type'],
            row['sensor_status'],
            row['direction_1'],
            row['direction_2'],
            float(row['latitude']),
            float(row['longitude'])
        )
        for _, row in df.iterrows()
    ]

    # 4. Connect to RDS PostgreSQL
    conn = pg8000.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    cursor = conn.cursor()

    # 5. Insert query matching table definition
    insert_query = """
        INSERT INTO SENSOR_LOCATION (
            location_id,
            sensor_name,
            sensor_description,
            location_type,
            sensor_status,
            direction_1,
            direction_2,
            latitude,
            longitude
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (location_id) DO NOTHING;
    """

    # 6. Execute batch insertion
    cursor.executemany(insert_query, sensor_records)
    conn.commit()

    print(f"Successfully seeded {len(sensor_records)} sensors into SENSOR_LOCATION table.")

    cursor.close()
    conn.close()

if __name__ == '__main__':
    main()