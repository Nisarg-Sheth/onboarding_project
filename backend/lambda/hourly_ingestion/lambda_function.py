import os
import json
import urllib.request
import pg8000

# Environment variables injected by AWS
DB_HOST = os.getenv('DB_HOST')
DB_PORT = int(os.getenv('DB_PORT', 5432))
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')
API_URL = os.getenv('API_URL', 'https://api.example.com/data')

def lambda_handler(event, context):
    conn = None
    cursor = None
    try:
        # 1. Fetch data from the API
        req = urllib.request.Request(API_URL, headers={'User-Agent': 'AWS-Lambda'})
        with urllib.request.urlopen(req) as response:
            api_data = json.loads(response.read().decode('utf-8'))

        # -------------------------------------------------------------
        # TODO: Process `api_data` and extract your record tuples here
        # records = [(row['field1'], row['field2']) for row in api_data]
        # -------------------------------------------------------------

        # 2. Connect to RDS PostgreSQL
        conn = pg8000.connect(
            host=DB_HOST,
            port=DB_PORT,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD
        )
        cursor = conn.cursor()

        # -------------------------------------------------------------
        # TODO: Execute your batch insert
        # cursor.executemany("INSERT INTO ... VALUES (%s, %s)", records)
        # conn.commit()
        # -------------------------------------------------------------

        return {
            'statusCode': 200,
            'body': json.dumps({'message': 'API ingestion successful!'})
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