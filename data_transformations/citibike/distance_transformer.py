from pyspark.sql import SparkSession, DataFrame
from pyspark.sql.functions import col, sin, cos, atan2, sqrt
import math

METERS_PER_FOOT = 0.3048
FEET_PER_MILE = 5280
EARTH_RADIUS_IN_METERS = 6371e3
METERS_PER_MILE = METERS_PER_FOOT * FEET_PER_MILE

# JavaScript:
# const R = 6371e3; // metres
# const φ1 = lat1 * Math.PI/180; // φ, λ in radians
# const φ2 = lat2 * Math.PI/180;
# const Δφ = (lat2-lat1) * Math.PI/180;
# const Δλ = (lon2-lon1) * Math.PI/180;
#
# const a = Math.sin(Δφ/2) * Math.sin(Δφ/2) +
# Math.cos(φ1) * Math.cos(φ2) *
# Math.sin(Δλ/2) * Math.sin(Δλ/2);
#
# const c = 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1-a));
#
# const d = R * c; // in metres

def compute_distance(_spark: SparkSession, dataframe: DataFrame) -> DataFrame:
    df = dataframe.withColumn("start_lat1_calc", col("start_station_latitude") * math.pi / 180.0)
    df = df.withColumn("start_lat2_calc", col("start_station_longitude") * math.pi / 180.0)
    df = df.withColumn("diff_lat_calc", (col("end_station_latitude")-col("start_station_latitude")) * math.pi / 180.0)
    df = df.withColumn("diff_lon_calc", (col("end_station_longitude")-col("start_station_longitude")) * math.pi / 180.0)

    df = df.withColumn("delta_a", sin(col("diff_lat_calc")/2.0) * sin(col("diff_lat_calc")/2.0)
                              + cos(col("start_lat1_calc")) *  cos(col("start_lat2_calc"))
                              * sin(col("diff_lon_calc")/2.0) * sin(col("diff_lon_calc")/2.0))

    df = df.withColumn("delta_c", 2.0 * atan2(sqrt(col("delta_a")), sqrt(1.0-col("delta_a"))))

    df = df.withColumn("distance", EARTH_RADIUS_IN_METERS * col("delta_c"))

    return df


def run(spark: SparkSession, input_dataset_path: str, transformed_dataset_path: str) -> None:
    input_dataset = spark.read.parquet(input_dataset_path)
    input_dataset.show()

    dataset_with_distances = compute_distance(spark, input_dataset)
    dataset_with_distances.show()

    dataset_with_distances.write.parquet(transformed_dataset_path, mode='append')
