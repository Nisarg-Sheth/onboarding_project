import os
from dotenv import load_dotenv
import pg8000

load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))

DB_HOST = os.getenv('DB_HOST')
DB_PORT = int(os.getenv('DB_PORT', 5432))
DB_NAME = os.getenv('DB_NAME')
DB_USER = os.getenv('DB_USER')
DB_PASSWORD = os.getenv('DB_PASSWORD')


def main():
    conn = pg8000.connect(
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
    )
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO SENSOR_LOCATION (sensor_name, latitude, longitude)
        VALUES (%s, %s, %s)
        """,
        ('Local Seed Sensor', -37.8136, 144.9631),
    )
    conn.commit()
    cursor.close()
    conn.close()
    print('Seeded sensor successfully.')


if __name__ == '__main__':
    main()
