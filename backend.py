import os
import json
import time
import random
import hmac
import hashlib
from datetime import datetime, timedelta
from urllib.parse import unquote

from flask import Flask, request, jsonify, g
from flask_cors import CORS
import sqlite3

app = Flask(__name__)
CORS(app)

DATABASE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'database.db')
BOT_TOKEN = os.environ.get('BOT_TOKEN', 'YOUR_BOT_TOKEN_HERE')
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

def init_db():
    db = get_db()
    c = db.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        telegram_id INTEGER UNIQUE NOT NULL,
        username TEXT,
        first_name TEXT,
        photo_url TEXT,
        balance REAL DEFAULT 0,
        click_power REAL DEFAULT 0.05,
        click_upgrade_cost INTEGER DEFAULT 500,
        super_click_cost INTEGER DEFAULT 5000,
        last_daily_claim TEXT,
        xp INTEGER DEFAULT 0,
        level INTEGER DEFAULT 1,
        steam_url TEXT,
        is_admin INTEGER DEFAULT 0,
        created_at TEXT DEFAULT CURRENT_TIMESTAMP
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS items_db (
        name TEXT PRIMARY KEY,
        price INTEGER,
        img_url TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS cases (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        price INTEGER,
        img_url TEXT,
        pool TEXT
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        item_name TEXT NOT NULL,
        item_price INTEGER,
        item_img TEXT,
        obtained_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS user_quests (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        quest_type TEXT NOT NULL,
        target INTEGER NOT NULL,
        progress INTEGER DEFAULT 0,
        reward INTEGER NOT NULL,
        is_completed INTEGER DEFAULT 0,
        claimed INTEGER DEFAULT 0,
        quest_date TEXT NOT NULL,
        FOREIGN KEY (user_id) REFERENCES users(id)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS used_promos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        promo_code TEXT NOT NULL,
        used_at TEXT DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (user_id) REFERENCES users(id),
        UNIQUE(user_id, promo_code)
    )''')
    c.execute('''CREATE TABLE IF NOT EXISTS boss (
        id INTEGER PRIMARY KEY DEFAULT 1,
        hp REAL DEFAULT 75000,
        max_hp REAL DEFAULT 75000
    )''')
    db.commit()

def seed_static_data():
    db = get_db()
    c = db.cursor()
    items = [
        ("ПП-19 Бизон | Дощатый камуфляж", 1200, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_bizon_cu_bizon_so_night_light_png.png"),
        ("MAC-10 | Автозагар", 1500, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_mac10_cu_mac10_so_night_light_png.png"),
        ("Five-SeveN | Каракули", 1800, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_fiveseven_cu_fiveseven_so_night_light_png.png"),
        ("Glock-18 | Литьё", 2500, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_glock_cu_glock_deagle_light_png.png"),
        ("AK-47 | Слизь", 3500, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_ak47_cu_ak47_sludge_light_png.png"),
        ("M4A4 | Магний", 2000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_m4a1_cu_m4a1_so_night_light_png.png"),
        ("USP-S | Закрученный", 3000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_usp_silencer_cu_usp_silencer_so_night_light_png.png"),
        ("AWP | Полевой агент", 4000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_awp_cu_awp_safari_mesh_light_png.png"),
        ("M4A4 | Пустынный шторм", 5000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_m4a1_cu_m4a1_desert_storm_light_png.png"),
    ]
    c.executemany('INSERT OR IGNORE INTO items_db (name, price, img_url) VALUES (?, ?, ?)', items)
    items2 = [
        ("Нож | Керамбит | Градиент", 10000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_knife_karambit_cu_karambit_marble_light_png.png"),
        ("AWP | Азимов", 25000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_awp_cu_awp_asiimov_light_png.png"),
        ("AK-47 | Огненный змей", 50000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_ak47_cu_ak47_fire_serpent_light_png.png"),
        ("M4A4 | Кактус", 75000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_m4a1_cu_m4a4_howl_light_png.png"),
        ("Нож | Бабочка | Градиент", 100000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_knife_butterfly_cu_butterfly_marble_light_png.png"),
        ("Перчатки | Кровавая паутина", 150000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_gloves_studded_bloodhound_light_png.png"),
        ("AWP | Драгон Лор", 200000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_awp_cu_awp_dragon_lore_light_png.png"),
        ("Нож | Керамбит | Убийство", 220000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_knife_karambit_cu_karambit_slaughter_light_png.png"),
        ("AK-47 | Дикий лотос", 250000, "https://raw.githubusercontent.com/ByMykel/counter-strike-image-tracker/main/static/panorama/images/econ/default_generated/weapon_ak47_cu_ak47_wild_lotus_light_png.png"),
    ]
    cases = [
        (1, "Прайм-статус", 3500, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo10.png", json.dumps(["ПП-19 Бизон | Дощатый камуфляж", "MAC-10 | Автозагар", "Five-SeveN | Каракули", "Glock-18 | Литьё", "AK-47 | Слизь"])),
        (2, "Скиновый бум", 5000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo11.png", json.dumps(["M4A4 | Магний", "USP-S | Закрученный", "AK-47 | Слизь", "AWP | Полевой агент", "M4A4 | Пустынный шторм"])),
        (3, "Ножевой бой", 10000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo12.png", json.dumps(["USP-S | Закрученный", "M4A4 | Пустынный шторм", "AWP | Полевой агент", "Нож | Керамбит | Градиент"])),
        (4, "Азимов", 25000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo13.png", json.dumps(["M4A4 | Пустынный шторм", "Нож | Керамбит | Градиент", "AWP | Азимов"])),
        (5, "Глобал Элит", 50000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo14.png", json.dumps(["Нож | Керамбит | Градиент", "AWP | Азимов", "AK-47 | Огненный змей"])),
        (6, "Драгон Лор", 75000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo15.png", json.dumps(["AWP | Азимов", "AK-47 | Огненный змей", "M4A4 | Кактус"])),
        (7, "Керамбит", 100000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo16.png", json.dumps(["AK-47 | Огненный змей", "M4A4 | Кактус", "Нож | Бабочка | Градиент"])),
        (8, "Фаталити", 150000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo17.png", json.dumps(["M4A4 | Кактус", "Нож | Бабочка | Градиент", "Перчатки | Кровавая паутина"])),
        (9, "Соул Киллер", 200000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo18.png", json.dumps(["Нож | Бабочка | Градиент", "Перчатки | Кровавая паутина", "AWP | Драгон Лор"])),
        (10, "Красное смещение", 220000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo19.png", json.dumps(["Перчатки | Кровавая паутина", "AWP | Драгон Лор", "Нож | Керамбит | Убийство"])),
        (11, "Контрабанда", 250000, "https://raw.githubusercontent.com/ByMykel/CSGO-API/main/public/images/cases/csgo20.png", json.dumps(["AWP | Драгон Лор", "Нож | Керамбит | Убийство", "AK-47 | Дикий лотос"])),
    ]
    c.executemany('INSERT OR IGNORE INTO cases (id, name, price, img_url, pool) VALUES (?, ?, ?, ?, ?)', cases)
    c.execute('INSERT OR IGNORE INTO boss (id, hp, max_hp) VALUES (1, 75000, 75000)')
    c.execute('INSERT OR IGNORE INTO users (telegram_id, first_name, is_admin) VALUES (?, ?, 1)', (5288505871, 'Admin'))
    db.commit()
    c.executemany('INSERT OR IGNORE INTO items_db (name, price, img_url) VALUES (?, ?, ?)', items2)
    db.commit()

def verify_telegram_init_data(init_data: str) -> dict | None:
    try:
        parsed = {}
        for part in init_data.split('&'):
            if '=' in part:
                k, v = part.split('=', 1)
                parsed[k] = unquote(v)
        user_json = parsed.get('user', '{}')
        return json.loads(user_json)
    except Exception:
        return None

def get_or_create_user(user_info: dict):
    db = get_db()
    c = db.cursor()
    tg_id = user_info.get('id')
    c.execute('SELECT * FROM users WHERE telegram_id = ?', (tg_id,))
    row = c.fetchone()
    if row:
        return dict(row)
    c.execute(
        'INSERT INTO users (telegram_id, username, first_name, photo_url) VALUES (?, ?, ?, ?)',
        (tg_id, user_info.get('username'), user_info.get('first_name'), user_info.get('photo_url'))
    )
    db.commit()
    c.execute('SELECT * FROM users WHERE telegram_id = ?', (tg_id,))
    return dict(c.fetchone())

@app.before_request
def load_user():
    g.user = None
    g.user_id = None
    auth_header = request.headers.get('Authorization', '')
    if auth_header.startswith('tma '):
        init_data = auth_header[4:]
        user_info = verify_telegram_init_data(init_data)
        if user_info:
            user = get_or_create_user(user_info)
            g.user = user
            g.user_id = user['id']

def require_user():
    if not g.user:
        return jsonify({'error': 'unauthorized'}), 401
    return None

@app.route('/api/init', methods=['POST'])
def api_init():
    err = require_user()
    if err:
        return err
    u = g.user
    return jsonify({
        'id': u['telegram_id'],
        'db_id': u['id'],
        'username': u['first_name'] or 'Игрок',
        'first_name': u['first_name'] or 'Игрок',
        'photo_url': u['photo_url'],
        'balance': u['balance'],
        'click_power': u['click_power'],
        'click_upgrade_cost': u['click_upgrade_cost'],
        'super_click_cost': u['super_click_cost'],
        'xp': u['xp'],
        'level': u['level'],
        'steam_url': u['steam_url'],
        'is_admin': bool(u['is_admin']),
    })

@app.route('/api/user', methods=['GET'])
def api_user():
    err = require_user()
    if err:
        return err
    u = g.user
    return jsonify({
        'balance': u['balance'],
        'click_power': u['click_power'],
        'click_upgrade_cost': u['click_upgrade_cost'],
        'super_click_cost': u['super_click_cost'],
        'xp': u['xp'],
        'level': u['level'],
        'steam_url': u['steam_url'],
        'is_admin': bool(u['is_admin']),
    })

@app.route('/api/click', methods=['POST'])
def api_click():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    c.execute('SELECT balance, xp, level FROM users WHERE id = ?', (g.user_id,))
    row = c.fetchone()
    new_balance = row['balance'] + g.user['click_power']
    new_xp = row['xp'] + 1
    new_level = row['level']
    while new_xp >= new_level * 100:
        new_xp -= new_level * 100
        new_level += 1
    c.execute('UPDATE users SET balance = ?, xp = ?, level = ? WHERE id = ?', (new_balance, new_xp, new_level, g.user_id))
    db.commit()
    return jsonify({'balance': new_balance, 'click_power': g.user['click_power'], 'xp': new_xp, 'level': new_level})

@app.route('/api/buy_click_upgrade', methods=['POST'])
def api_buy_click_upgrade():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    c.execute('SELECT balance, click_power, click_upgrade_cost FROM users WHERE id = ?', (g.user_id,))
    row = c.fetchone()
    if row['balance'] < row['click_upgrade_cost']:
        return jsonify({'error': 'not_enough_money'}), 400
    new_balance = row['balance'] - row['click_upgrade_cost']
    new_power = row['click_power'] + 0.05
    new_cost = row['click_upgrade_cost'] + 250
    c.execute('UPDATE users SET balance = ?, click_power = ?, click_upgrade_cost = ? WHERE id = ?',
              (new_balance, new_power, new_cost, g.user_id))
    db.commit()
    return jsonify({'balance': new_balance, 'click_power': new_power, 'click_upgrade_cost': new_cost})

@app.route('/api/buy_super_upgrade', methods=['POST'])
def api_buy_super_upgrade():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    c.execute('SELECT balance, click_power, super_click_cost FROM users WHERE id = ?', (g.user_id,))
    row = c.fetchone()
    if row['balance'] < row['super_click_cost']:
        return jsonify({'error': 'not_enough_money'}), 400
    new_balance = row['balance'] - row['super_click_cost']
    new_power = row['click_power'] + 0.5
    new_cost = row['super_click_cost'] + 2500
    c.execute('UPDATE users SET balance = ?, click_power = ?, super_click_cost = ? WHERE id = ?',
              (new_balance, new_power, new_cost, g.user_id))
    db.commit()

@app.route('/api/cases', methods=['GET'])
def api_cases():
    db = get_db()
    c = db.cursor()
    c.execute('SELECT id, name, price, img_url, pool FROM cases')
    rows = c.fetchall()
    return jsonify([{
        'id': r['id'],
        'name': r['name'],
        'price': r['price'],
        'img': r['img_url'],
        'pool': json.loads(r['pool'])
    } for r in rows])

@app.route('/api/open_case', methods=['POST'])
def api_open_case():
    err = require_user()
    if err:
        return err
    data = request.get_json() or {}
    case_id = data.get('case_id')
    db = get_db()
    c = db.cursor()
    c.execute('SELECT * FROM cases WHERE id = ?', (case_id,))
    case = c.fetchone()
    if not case:
        return jsonify({'error': 'case_not_found'}), 404
    c.execute('SELECT balance FROM users WHERE id = ?', (g.user_id,))
    user = c.fetchone()
    if user['balance'] < case['price']:
        return jsonify({'error': 'not_enough_money'}), 400
    pool = json.loads(case['pool'])
    item_name = random.choice(pool)
    c.execute('SELECT price, img_url FROM items_db WHERE name = ?', (item_name,))
    item = c.fetchone()
    if not item:
        return jsonify({'error': 'item_not_found'}), 404
    new_balance = user['balance'] - case['price']
    c.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, g.user_id))
    c.execute('INSERT INTO inventory (user_id, item_name, item_price, item_img) VALUES (?, ?, ?, ?)',
              (g.user_id, item_name, item['price'], item['img_url']))
    db.commit()
    return jsonify({'item': item_name, 'price': item['price'], 'img': item['img_url'], 'balance': new_balance})

@app.route('/api/inventory', methods=['GET'])
def api_inventory():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    c.execute('''SELECT item_name, item_price, item_img, COUNT(*) as cnt
                 FROM inventory WHERE user_id = ?
                 GROUP BY item_name, item_price, item_img''', (g.user_id,))
    rows = c.fetchall()
    return jsonify([{
        'name': r['item_name'],
        'price': r['item_price'],
        'img': r['item_img'],
        'count': r['cnt']
    } for r in rows])

@app.route('/api/sell_item', methods=['POST'])
def api_sell_item():
    err = require_user()
    if err:
        return err
    data = request.get_json() or {}
    item_name = data.get('item_name')
    db = get_db()
    c = db.cursor()
    c.execute('''SELECT id, item_price FROM inventory WHERE user_id = ? AND item_name = ? LIMIT 1''',
              (g.user_id, item_name))
    row = c.fetchone()
    if not row:
        return jsonify({'error': 'item_not_found'}), 404
    c.execute('DELETE FROM inventory WHERE id = ?', (row['id'],))
    c.execute('SELECT balance FROM users WHERE id = ?', (g.user_id,))
    user = c.fetchone()
    new_balance = user['balance'] + row['item_price']
    c.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, g.user_id))
    db.commit()
    return jsonify({'balance': new_balance, 'sold': item_name, 'price': row['item_price']})

@app.route('/api/claim_daily', methods=['POST'])
def api_claim_daily():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    c.execute('SELECT balance, last_daily_claim FROM users WHERE id = ?', (g.user_id,))
    user = c.fetchone()
    today = datetime.utcnow().date().isoformat()
    if user['last_daily_claim'] == today:
        return jsonify({'error': 'already_claimed'}), 400
    new_balance = user['balance'] + 100
    c.execute('UPDATE users SET balance = ?, last_daily_claim = ? WHERE id = ?', (new_balance, today, g.user_id))
    db.commit()
    return jsonify({'balance': new_balance, 'reward': 100})

@app.route('/api/quests', methods=['GET'])
def api_quests():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    today = datetime.utcnow().date().isoformat()
    c.execute('SELECT * FROM user_quests WHERE user_id = ? AND quest_date = ?', (g.user_id, today))
    rows = c.fetchall()
    if rows:
        return jsonify([{
            'id': r['id'],
            'type': r['quest_type'],
            'target': r['target'],
            'progress': r['progress'],
            'reward': r['reward'],
            'completed': bool(r['is_completed']),
            'claimed': bool(r['claimed']),
        } for r in rows])
    templates = [
        ('open_case', 3, 500, 'Открой 3 кейса'),
        ('sell_item', 1, 300, 'Продай 1 предмет'),
        ('click', 50, 200, 'Сделай 50 тапов'),
        ('upgrade', 1, 400, 'Соверши 1 апгрейд'),
    ]
    for qtype, target, reward, desc in templates:
        c.execute('INSERT INTO user_quests (user_id, quest_type, target, reward, quest_date) VALUES (?, ?, ?, ?, ?)',
                  (g.user_id, qtype, target, reward, today))
    db.commit()
    c.execute('SELECT * FROM user_quests WHERE user_id = ? AND quest_date = ?', (g.user_id, today))
    rows = c.fetchall()
    return jsonify([{
        'id': r['id'],
        'type': r['quest_type'],
        'target': r['target'],
        'progress': r['progress'],
        'reward': r['reward'],
        'completed': bool(r['is_completed']),
        'claimed': bool(r['claimed']),
    } for r in rows])

@app.route('/api/quest_progress', methods=['POST'])
def api_quest_progress():
    err = require_user()
    if err:
        return err
    data = request.get_json() or {}
    qtype = data.get('type')
    db = get_db()
    c = db.cursor()
    today = datetime.utcnow().date().isoformat()
    c.execute('SELECT * FROM user_quests WHERE user_id = ? AND quest_date = ? AND quest_type = ? AND is_completed = 0',
              (g.user_id, today, qtype))
    row = c.fetchone()
    if not row:
        return jsonify({'ok': True})
    new_progress = row['progress'] + 1
    completed = 1 if new_progress >= row['target'] else 0
    c.execute('UPDATE user_quests SET progress = ?, is_completed = ? WHERE id = ?',
              (new_progress, completed, row['id']))
    db.commit()
    return jsonify({'ok': True, 'completed': bool(completed)})

@app.route('/api/claim_quest', methods=['POST'])
def api_claim_quest():
    err = require_user()
    if err:
        return err
    data = request.get_json() or {}
    quest_id = data.get('quest_id')
    db = get_db()
    c = db.cursor()
    c.execute('SELECT * FROM user_quests WHERE id = ? AND user_id = ?', (quest_id, g.user_id))
    row = c.fetchone()
    if not row:
        return jsonify({'error': 'quest_not_found'}), 404
    if row['claimed']:
        return jsonify({'error': 'already_claimed'}), 400
    if not row['is_completed']:
        return jsonify({'error': 'not_completed'}), 400
    c.execute('UPDATE user_quests SET claimed = 1 WHERE id = ?', (quest_id,))
    c.execute('SELECT balance, xp, level FROM users WHERE id = ?', (g.user_id,))
    user = c.fetchone()
    new_balance = user['balance'] + row['reward']
    new_xp = user['xp'] + row['reward']
    new_level = user['level']
    while new_xp >= new_level * 100:
        new_xp -= new_level * 100
        new_level += 1
    c.execute('UPDATE users SET balance = ?, xp = ?, level = ? WHERE id = ?',
              (new_balance, new_xp, new_level, g.user_id))
    db.commit()
    return jsonify({'balance': new_balance, 'xp': new_xp, 'level': new_level, 'reward': row['reward']})

@app.route('/api/items', methods=['GET'])
def api_items():
    db = get_db()
    c = db.cursor()
    c.execute('SELECT name, price, img_url FROM items_db')
    rows = c.fetchall()
    return jsonify([{'name': r['name'], 'price': r['price'], 'img': r['img_url']} for r in rows])

@app.route('/api/upgrade', methods=['POST'])
def api_upgrade():
    err = require_user()
    if err:
        return err
    data = request.get_json() or {}
    skin_name = data.get('skin_name')
    target_name = data.get('target_name')
    mult = data.get('mult', 2)
    db = get_db()
    c = db.cursor()
    c.execute('SELECT id FROM inventory WHERE user_id = ? AND item_name = ? LIMIT 1', (g.user_id, skin_name))
    skin = c.fetchone()
    if not skin:
        return jsonify({'error': 'skin_not_owned'}), 400
    c.execute('SELECT price, img_url FROM items_db WHERE name = ?', (target_name,))
    target = c.fetchone()
    if not target:
        return jsonify({'error': 'target_not_found'}), 400
    win_chance = 1.0 / mult
    is_win = random.random() < win_chance
    c.execute('DELETE FROM inventory WHERE id = ?', (skin['id'],))
    c.execute('SELECT balance, xp, level FROM users WHERE id = ?', (g.user_id,))
    user = c.fetchone()
    new_xp = user['xp'] + 50
    new_level = user['level']
    while new_xp >= new_level * 100:
        new_xp -= new_level * 100
        new_level += 1
    if is_win:
        c.execute('INSERT INTO inventory (user_id, item_name, item_price, item_img) VALUES (?, ?, ?, ?)',
                  (g.user_id, target_name, target['price'], target['img_url']))
        c.execute('UPDATE users SET xp = ?, level = ? WHERE id = ?', (new_xp, new_level, g.user_id))
        db.commit()
        return jsonify({'win': True, 'item': target_name, 'img': target['img_url'], 'xp': new_xp, 'level': new_level})
    else:
        c.execute('UPDATE users SET xp = ?, level = ? WHERE id = ?', (new_xp, new_level, g.user_id))
        db.commit()
        return jsonify({'win': False, 'item': skin_name, 'xp': new_xp, 'level': new_level})

@app.route('/api/boss', methods=['GET'])
def api_boss():
    db = get_db()
    c = db.cursor()
    c.execute('SELECT hp, max_hp FROM boss WHERE id = 1')
    row = c.fetchone()
    return jsonify({'hp': row['hp'], 'max_hp': row['max_hp']})

@app.route('/api/attack_boss', methods=['POST'])
def api_attack_boss():
    err = require_user()
    if err:
        return err
    db = get_db()
    c = db.cursor()
    c.execute('SELECT balance FROM users WHERE id = ?', (g.user_id,))
    user = c.fetchone()
    if user['balance'] < 50:
        return jsonify({'error': 'not_enough_money'}), 400
    c.execute('SELECT hp FROM boss WHERE id = 1')
    boss = c.fetchone()
    if boss['hp'] <= 0:
        return jsonify({'error': 'boss_dead'}), 400
    new_balance = user['balance'] - 50
    new_hp = boss['hp'] - 200
    reward = 0
    if new_hp <= 0:
        new_hp = 0
        reward = 5000
        new_balance += reward
    c.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, g.user_id))
    c.execute('UPDATE boss SET hp = ? WHERE id = 1', (new_hp,))
    db.commit()
    return jsonify({'balance': new_balance, 'hp': new_hp, 'reward': reward, 'boss_dead': new_hp <= 0})

@app.route('/api/leaderboard', methods=['GET'])
def api_leaderboard():
    db = get_db()
    c = db.cursor()
    c.execute('''SELECT first_name, balance, level, xp FROM users
                 WHERE is_admin = 0
                 ORDER BY balance DESC LIMIT 10''')
    rows = c.fetchall()
    return jsonify([{
        'name': r['first_name'] or 'Игрок',
        'balance': r['balance'],
        'level': r['level'],
        'xp': r['xp'],
    } for r in rows])

@app.route('/api/admin/balance', methods=['POST'])
def api_admin_balance():
    err = require_user()
    if err:
        return err
    if not g.user.get('is_admin'):
        return jsonify({'error': 'admin_required'}), 403
    data = request.get_json() or {}
    target_id = data.get('target_id')
    amount = data.get('amount', 0)
    mode = data.get('mode', 1)
    db = get_db()
    c = db.cursor()
    c.execute('SELECT id, balance FROM users WHERE telegram_id = ? OR id = ?', (target_id, target_id))
    row = c.fetchone()
    if not row:
        return jsonify({'error': 'user_not_found'}), 404
    new_balance = row['balance'] + (amount if mode == 1 else -amount)
    c.execute('UPDATE users SET balance = ? WHERE id = ?', (new_balance, row['id']))
    db.commit()
    return jsonify({'ok': True, 'new_balance': new_balance})

@app.route('/api/admin/give_skin', methods=['POST'])
def api_admin_give_skin():
    err = require_user()
    if err:
        return err
    if not g.user.get('is_admin'):
        return jsonify({'error': 'admin_required'}), 403
    data = request.get_json() or {}
    target_id = data.get('target_id')
    skin_name = data.get('skin_name')
    db = get_db()
    c = db.cursor()
    c.execute('SELECT id FROM users WHERE telegram_id = ? OR id = ?', (target_id, target_id))
    row = c.fetchone()
    if not row:
        return jsonify({'error': 'user_not_found'}), 404
    c.execute('SELECT price, img_url FROM items_db WHERE name = ?', (skin_name,))
    item = c.fetchone()
    if not item:
        return jsonify({'error': 'item_not_found'}), 404
    c.execute('INSERT INTO inventory (user_id, item_name, item_price, item_img) VALUES (?, ?, ?, ?)',
              (row['id'], skin_name, item['price'], item['img_url']))
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/admin/reset_all', methods=['POST'])
def api_admin_reset_all():
    err = require_user()
    if err:
        return err
    if not g.user.get('is_admin'):
        return jsonify({'error': 'admin_required'}), 403
    db = get_db()
    c = db.cursor()
    c.execute('UPDATE users SET balance = 0 WHERE is_admin = 0')
    c.execute('DELETE FROM inventory WHERE user_id IN (SELECT id FROM users WHERE is_admin = 0)')
    db.commit()
    return jsonify({'ok': True})

@app.route('/api/admin/all_users', methods=['GET'])
def api_admin_all_users():
    err = require_user()
    if err:
        return err
    if not g.user.get('is_admin'):
        return jsonify({'error': 'admin_required'}), 403
    db = get_db()
    c = db.cursor()
    c.execute('SELECT telegram_id, first_name, balance, level FROM users WHERE is_admin = 0')
    rows = c.fetchall()
    return jsonify([{
        'telegram_id': r['telegram_id'],
        'first_name': r['first_name'],
        'balance': r['balance'],
        'level': r['level'],
    } for r in rows])

@app.route('/')
def index():
    return jsonify({'status': 'ok', 'message': 'Huzkizz Skins API'})

if __name__ == '__main__':
    with app.app_context():
        init_db()
        seed_static_data()
    app.run(host='0.0.0.0', port=5000, debug=True)