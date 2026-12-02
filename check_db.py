import sqlite3

con = sqlite3.connect("phishguard_dev.db")
print(con.execute("select name from sqlite_master where type='table'").fetchall())