import pandas as pd

# 1. Load CSV
df = pd.read_csv('sensor_data.csv')

# 2. Filter target columns
keep_cols = [
    "Location_ID", "Sensor_Description", "Sensor_Name",
    "Location_Type", "Status", "Direction_1",
    "Direction_2", "Latitude", "Longitude"
]
df = df[keep_cols]

# 3. Check missing values
print("--- Missing Values Count ---")
print(df.isna().sum())

print("\n--- 5 Sample Rows with Missing Values ---")
print(df[df.isna().any(axis=1)].head(5))

missing_rows = df[df.isna().any(axis=1)]

# Summary stats for ONLY non-numeric (text/categorical) columns
print(missing_rows.describe(include=['object']))
#Boyd Community location is indoor thus they do not need to be dropped

# 4. Let's Keep all 134 rows intact
df_clean = df.copy()

# 5. Rename columns to match SQL schema
df_clean = df_clean.rename(columns={
    "Location_ID": "location_id",
    "Sensor_Description": "sensor_description",
    "Sensor_Name": "sensor_name",
    "Location_Type": "location_type",
    "Status": "sensor_status",
    "Direction_1": "direction_1",
    "Direction_2": "direction_2",
    "Latitude": "latitude",
    "Longitude": "longitude"
})

# 6. Convert NaN to None so Postgres receives SQL NULL for indoor sensors
df_clean = df_clean.where(pd.notnull(df_clean), None)

# 7. Save cleaned dataframe to CSV in the same directory
output_filename = "sensor_data_cleaned.csv"
df_clean.to_csv(output_filename, index=False)

print(f"\nSuccessfully saved cleaned data to {output_filename}")