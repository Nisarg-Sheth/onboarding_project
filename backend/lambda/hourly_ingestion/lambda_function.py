import os
import json
import urllib.request
import pg8000
import boto3

# Static Environment Variables
DB_HOST = os.getenv('DB_HOST', '').strip()
DB_PORT = int(os.getenv('DB_PORT', '5432').strip())
DB_NAME = os.getenv('DB_NAME', '').strip()
DB_USER = os.getenv('DB_USER', '').strip()
API_URL = os.getenv(
    'API_URL',
    'https://data.melbourne.vic.gov.au/api/explore/v2.1/catalog/datasets/pedestrian-counting-system-past-hour-counts-per-minute/records?order_by=sensing_datetime%20DESC&limit=100'
)

def lambda_handler(event, context):
    conn = None
    cursor = None
    try:
        # Move secret lookup INSIDE handler function
        secret_arn = os.getenv('SECRET_ARN')
        client = boto3.client('secretsmanager', region_name='ap-southeast-2')
        response = client.get_secret_value(SecretId=secret_arn)
        secret_json = json.loads(response['SecretString'])
        DB_PASSWORD = secret_json['password']

        # 1. Fetch data from the API
        req = urllib.request.Request(API_URL, headers={'User-Agent': 'AWS-Lambda'})
        with urllib.request.urlopen(req) as response:
            api_data = json.loads(response.read().decode('utf-8'))

        # Extract results array and align tuple order with LIVE_PEDESTRIAN_COUNT schema
        raw_results = api_data.get("results", [])
        records = [
            (
                row.get('sensing_datetime'),
                row.get('location_id'),
                row.get('direction_1', 0),
                row.get('direction_2', 0)
            )
            for row in raw_results
            if row.get('sensing_datetime') is not None and row.get('location_id') is not None
        ]

        # 2. Connect to RDS PostgreSQL
        conn = pg8000.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = conn.cursor()

        # SQL insert query
        insert_query = """
            INSERT INTO LIVE_PEDESTRIAN_COUNT (sensing_datetime, location_id, direction_1, direction_2)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (sensing_datetime, location_id) DO NOTHING;
        """
        cursor.executemany(insert_query, records)
        conn.commit()

        # SQL delete query
        delete_query = """
            DELETE FROM LIVE_PEDESTRIAN_COUNT
            WHERE created_at < NOW() - INTERVAL '2 DAY';
        """
        cursor.execute(delete_query)
        conn.commit()

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': 'API ingestion successful!',
                'records_processed': len(records)
            })
        }

    except Exception as e:
        print(f"Error during API ingestion: {e}")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }

    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()