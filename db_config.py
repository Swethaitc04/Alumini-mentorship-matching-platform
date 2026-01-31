import mysql.connector
from mysql.connector import Error

def get_db_connection():
    """
    Returns a MySQL connection using a dedicated user
    """
    try:
        connection = mysql.connector.connect(
            host="localhost",
            user="alumni_user",         
            password="Strong123", 
            database="alumni_mentorship"
        )
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None
