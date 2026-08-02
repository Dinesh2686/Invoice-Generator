import mysql.connector
from mysql.connector import pooling
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

db_config = {
    "host": "localhost",
    "user": "root",
    "password": "2686",
    "database": "enterprise_billing_db",
    "port": 3306
}

class DatabaseConnection:
    _pool = None

    @classmethod
    def initialize_pool(cls):
        if not cls._pool:
            try:
                cls._pool = pooling.MySQLConnectionPool(
                    pool_name="billing_pool",
                    pool_size=10,
                    pool_reset_session=True,
                    **db_config
                )
                logging.info("MySQL Connection Pool initialized successfully.")
            except mysql.connector.Error as err:
                logging.error(f"Error creating connection pool: {err}")
                raise err

    @classmethod
    def get_connection(cls):
        if not cls._pool:
            cls.initialize_pool()
        return cls._pool.get_connection()

    @classmethod
    def execute_query(cls, query, params=None, commit=False):
        conn = cls.get_connection()
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(query, params or ())
            if commit:
                conn.commit()
                return cursor.lastrowid
            return cursor.fetchall()
        except mysql.connector.Error as err:
            logging.error(f"Database Query Error: {err} | Query: {query}")
            conn.rollback()
            raise err
        finally:
            cursor.close()
            conn.close()