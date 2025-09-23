import psycopg2

def create_database(name_db):
    conn = psycopg2.connect(name_db)
