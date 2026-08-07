INSERT INTO SENSOR_LOCATION (sensor_name, latitude, longitude)
VALUES
    ('Monash Clayton', -37.9105, 145.1360),
    ('Melbourne CBD', -37.8136, 144.9631)
ON CONFLICT DO NOTHING;
