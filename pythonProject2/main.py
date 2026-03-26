from flask import Flask, render_template, g, redirect, url_for, request
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_secret_key'
DATABASE = 'sqlite (1).db'

login_manager = LoginManager(app)
login_manager.login_view = 'login'


def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception):
    db = g.pop('db', None)
    if db is not None:
        db.close()


class User(UserMixin):
    def __init__(self, id, username, password_hash):
        self.id = id
        self.username = username
        self.password_hash = password_hash


@login_manager.user_loader
def load_user(user_id):
    db = get_db()
    cursor = db.cursor()
    user = cursor.execute('SELECT * FROM user WHERE id = ?', (user_id,)).fetchone()
    if user:
        return User(user['id'], user['username'], user['password_hash'])
    return None


@app.route('/hi/')
def game():
    return render_template('game.html')


@app.route('/hollow_knight/')
def hollow_knight():
    return render_template('Hollow_knight.html')


@app.route('/Dungeon/')
def dungeon():
    return render_template('shattered pixel dungeon.html')


@app.route('/undertale/')
def terraria():
    return render_template('undertale.html')


@app.route('/')
def index():
    db = get_db()
    cursor = db.cursor()

    cursor.execute('''
        SELECT post.id, post.title, post.content, post.author_id,
               user.username, COUNT(like.id) AS likes
        FROM post
        JOIN user ON post.author_id = user.id
        LEFT JOIN like ON post.id = like.post_id
        GROUP BY post.id
        ORDER BY post.id DESC
    ''')
    result = cursor.fetchall()

    posts = []
    liked_posts = []

    if current_user.is_authenticated:
        likes_result = cursor.execute(
            'SELECT post_id FROM like WHERE user_id = ?', (current_user.id,)
        ).fetchall()
        liked_posts = [x['post_id'] for x in likes_result]

    for row in result:
        posts.append({
            'id': row['id'],
            'title': row['title'],
            'content': row['content'],
            'author_id': row['author_id'],
            'username': row['username'],
            'likes': row['likes'],
            'liked': row['id'] in liked_posts
        })

    return render_template('index.html', posts=posts)


@app.route('/add/', methods=['GET', 'POST'])
@login_required
def add_post():
    if request.method == "POST":
        title = request.form['title']
        content = request.form['content']
        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            'INSERT INTO post (title, content, author_id) VALUES (?, ?, ?)',
            (title, content, current_user.id)
        )
        db.commit()
        return redirect(url_for('index'))

    return render_template('add_post.html')


@app.route('/post/<post_id>')
def post(post_id):
    db = get_db()
    cursor = db.cursor()

    # Pobranie posta
    result = cursor.execute(
        'SELECT * FROM post WHERE id = ?', (post_id,)
    ).fetchone()

    if not result:
        return "Post not found", 404

    post_dict = {
        'id': result['id'],
        'title': result['title'],
        'content': result['content'],
        'author_id': result['author_id']  # <--- konieczne do przycisku DELETE
    }

    # Pobranie komentarzy wraz z id i user_id
    comments = cursor.execute(
        'SELECT id, user_id, username, content, created FROM comment WHERE post_id = ? ORDER BY id DESC',
        (post_id,)
    ).fetchall()

    return render_template('post.html', post=post_dict, comments=comments)


@app.route('/register/', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']

        try:
            db = get_db()
            cursor = db.cursor()

            cursor.execute(
                'INSERT INTO user (username, password_hash) VALUES (?, ?)',
                (username, generate_password_hash(password))
            )

            db.commit()
            return redirect(url_for('login'))

        except sqlite3.IntegrityError:
            return render_template('register.html', message='Username already exists')

    return render_template('register.html')


@app.route("/login/", methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']

        db = get_db()
        cursor = db.cursor()

        user = cursor.execute(
            'SELECT * FROM user WHERE username = ?', (username,)
        ).fetchone()

        if user and check_password_hash(user['password_hash'], password):
            login_user(User(user['id'], user['username'], user['password_hash']))
            return redirect(url_for('index'))

        return render_template('login.html', message='Invalid username or password')

    return render_template('login.html')


@app.route('/logout/')
@login_required
def logout():
    logout_user()
    return redirect(url_for('index'))


@app.route('/delete/<int:post_id>', methods=['POST'])
@login_required
def delete_post(post_id):
    db = get_db()
    cursor = db.cursor()

    post = cursor.execute(
        'SELECT * FROM post WHERE id = ?', (post_id,)
    ).fetchone()

    if post and post['author_id'] == current_user.id:
        cursor.execute('DELETE FROM post WHERE id = ?', (post_id,))
        db.commit()

    return redirect(url_for('index'))


def user_is_liking(user_id, post_id):
    db = get_db()
    cursor = db.cursor()
    like = cursor.execute(
        'SELECT 1 FROM like WHERE user_id = ? AND post_id = ?',
        (user_id, post_id)
    ).fetchone()

    return like is not None


@app.route('/like/<int:post_id>')
@login_required
def like_post(post_id):
    db = get_db()
    cursor = db.cursor()

    post = cursor.execute('SELECT * FROM post WHERE id = ?', (post_id,)).fetchone()

    if not post:
        return 'POST NOT FOUND', 404

    if user_is_liking(current_user.id, post_id):
        cursor.execute(
            'DELETE FROM like WHERE user_id = ? AND post_id = ?',
            (current_user.id, post_id)
        )
        db.commit()
    else:
        cursor.execute(
            'INSERT INTO like (user_id, post_id) VALUES (?, ?)',
            (current_user.id, post_id)
        )
        db.commit()

    return redirect(url_for('index'))


@app.route('/post/<post_id>/comment', methods=['POST'])
@login_required
def add_comment(post_id):
    content = request.form.get('content')

    if not content:
        return "Invalid comment", 400

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        'INSERT INTO comment (post_id, user_id, username, content) VALUES (?, ?, ?, ?)',
        (post_id, current_user.id, current_user.username, content)
    )

    db.commit()
    return redirect(url_for('post', post_id=post_id))


@app.route('/delete_comment/<int:comment_id>', methods=['POST'])
@login_required
def delete_comment(comment_id):
    db = get_db()
    cursor = db.cursor()

    comment = cursor.execute(
        'SELECT * FROM comment WHERE id = ?', (comment_id,)
    ).fetchone()

    if not comment:
        return "Comment not found", 404

    if comment['user_id'] != current_user.id:
        return "You cannot delete this comment!", 403

    cursor.execute(
        'DELETE FROM comment WHERE id = ?', (comment_id,)
    )
    db.commit()

    return redirect(url_for('post', post_id=comment['post_id']))


if __name__ == '__main__':
    app.run(debug=True)
