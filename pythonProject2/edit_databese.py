import sqlite3
from werkzeug.security import generate_password_hash

connection = sqlite3.connect('sqlite (1).db', check_same_thread=False)
cursor = connection.cursor()

#cursor.execute('''CREATE TABLE user (
#    id INTEGER PRIMARY KEY AUTOINCREMENT,
#    username TEXT UNIQUE NOT NULL,
#   password_hash TEXT NOT NULL
#)''')

# cursor.execute('''CREATE TABLE post (
# id INTEGER PRIMARY KEY AUTOINCREMENT,
#  title TEXT NOT NULL,
#   content TEXT NOT NULL,
#    author_id INTEGER
#)''')
#
#cursor.execute('INSERT INTO user (username, password_hash) VALUES (?, ?)',
#              ('RSA', generate_password_hash('radwas')))
#
#cursor.executemany('INSERT INTO post (title, content, author_id) VALUES (?, ?, ?)', [
#    ('First post', 'Hello, world!', 1),
#   ('Second post', 'Another test post.', 2),
#    ('Third post', 'Flask and SQLite.', 3)
#])
#
# cursor.execute('''CREATE TABLE IF NOT EXISTS comment (
#     id INTEGER PRIMARY KEY AUTOINCREMENT,
#     post_id INTEGER NOT NULL,
#     username TEXT NOT NULL,
#     content TEXT NOT NULL,
#     created TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
#     FOREIGN KEY (post_id) REFERENCES post (id),
# )''')
#
# cursor.execute('ALTER TABLE comment ADD COLUMN user_id INTEGER')
# connection.commit()


connection.commit()
connection.close()
