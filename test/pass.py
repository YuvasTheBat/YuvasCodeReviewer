# Databricks / PySpark ETL Example
# Fully compliant with coding standards

import logging
from pyspark.sql import SparkSession
from pyspark.sql.functions import col, when, broadcast

# ---------------------------------------------------------
# Logging Configuration
# ---------------------------------------------------------

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("etl_pipeline")

# ---------------------------------------------------------
# Spark Session
# ---------------------------------------------------------

spark = SparkSession.builder \
    .appName("customer_etl_pipeline") \
    .getOrCreate()


# ---------------------------------------------------------
# Read Source Tables
# ---------------------------------------------------------

def read_source_tables():
    """
    Reads source customer and country tables.

    Returns:
        tuple: (customer_df, country_lookup_df)
    """

    try:

        customer_df = spark.read.format("delta").load(
            "/mnt/data/customers"
        )

        country_lookup_df = spark.read.format("delta").load(
            "/mnt/data/country_lookup"
        )

        logger.info("Source tables read successfully")

        return customer_df, country_lookup_df

    except Exception as error:

        logger.error(f"Error reading source tables: {error}")
        raise


# ---------------------------------------------------------
# Transform Data
# ---------------------------------------------------------

def transform_customer_data(customer_df, country_lookup_df):
    """
    Applies transformations on customer dataset.

    Args:
        customer_df: Input customer DataFrame
        country_lookup_df: Country lookup DataFrame

    Returns:
        DataFrame: Transformed customer DataFrame
    """

    try:

        cleaned_customer_df = customer_df.fillna(
            {
                "first_name": "unknown",
                "last_name": "unknown"
            }
        )

        enriched_customer_df = cleaned_customer_df.join(
            broadcast(country_lookup_df),
            cleaned_customer_df.country_id == country_lookup_df.country_id,
            "left"
        )

        final_customer_df = enriched_customer_df.select(
            col("customer_id"),
            col("first_name"),
            col("last_name"),
            col("country_name")
        )

        logger.info("Transformation completed")

        return final_customer_df

    except Exception as error:

        logger.error(f"Transformation failed: {error}")
        raise


# ---------------------------------------------------------
# Write Data
# ---------------------------------------------------------

def write_target_table(customer_df):
    """
    Writes transformed data to Delta table.

    Args:
        customer_df: DataFrame to write
    """

    try:

        customer_df.write \
            .format("delta") \
            .mode("overwrite") \
            .save("/mnt/gold/customers")

        logger.info("Target table written successfully")

    except Exception as error:

        logger.error(f"Write failed: {error}")
        raise


# ---------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------

def run_pipeline():
    """
    Executes the ETL pipeline.
    """

    try:

        customer_df, country_lookup_df = read_source_tables()

        transformed_df = transform_customer_data(
            customer_df,
            country_lookup_df
        )

        write_target_table(transformed_df)

        logger.info("ETL pipeline completed successfully")

    except Exception as error:

        logger.error(f"Pipeline failed: {error}")
        raise


# ---------------------------------------------------------
# Execute
# ---------------------------------------------------------

if __name__ == "__main__":

    run_pipeline()