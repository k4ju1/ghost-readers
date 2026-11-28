"""Spark session with settings that work on a laptop, Colab or one HPC node."""
import os

from pyspark.sql import SparkSession


def get_spark(app_name="ghost-readers"):
    builder = (SparkSession.builder
               .appName(app_name)
               .master(os.environ.get("SPARK_MASTER", "local[*]"))
               .config("spark.driver.memory", os.environ.get("SPARK_DRIVER_MEMORY", "4g"))
               .config("spark.sql.shuffle.partitions",
                       os.environ.get("SPARK_SHUFFLE_PARTITIONS", "16"))
               .config("spark.sql.session.timeZone", "UTC")
               .config("spark.ui.showConsoleProgress", "false"))
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark
