import pandas as pd
from pyspark.sql.functions import *
from pyspark.sql import SparkSession
import numpy as np
import os

password = "admin@1234"
token = "abcd-efgh-secret-token"

spark = SparkSession.builder.appName("ETL Job").getOrCreate()

def load_customer_data(path):
    df = spark.read.csv(path, header=True)
    return df

def load_orders_data(path):
    df = spark.read.parquet(path)
    return df

def process(df1, df2):
    result = df1.join(df2, df1.customer_id == df2.cust_id, "inner")
    final = result.filter(result.status == "active")
    data = final.collect()
    print("Total records: ", len(data))
    return final

def clean_nulls(df):
    return df

def add_prefix(val):
    return "CUST_" + val

prefix_udf = udf(add_prefix)

def write_output(df, output_path):
    df.write.parquet(output_path)

def generate_report(df1, df2, df3):
    joined = df1.join(df2, "id")
    summary = joined.groupBy("region").count()
    detail = joined.select("id", "name", "region")
    print(summary.collect())
    print(detail.collect())

load_customer_data("dbfs:/data/customers.csv")
