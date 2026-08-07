import os
import json


def lambda_handler(event, context):
    db_host = os.getenv('DB_HOST')
    db_name = os.getenv('DB_NAME')

    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': 'Hourly ingestion lambda placeholder',
            'db_host': db_host,
            'db_name': db_name,
        })
    }
