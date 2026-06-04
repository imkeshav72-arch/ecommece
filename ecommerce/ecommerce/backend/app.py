from flask import Flask, jsonify, request
from flask_cors import CORS
import sqlite3, os, json, random
from datetime import datetime
from collections import defaultdict

app = Flask(__name__)
CORS(app)
DB = os.getenv("DB_PATH", "shop.db")

def get_db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

def init_db():
    with get_db() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT, category TEXT, brand TEXT,
            price REAL, original_price REAL, description TEXT,
            image_emoji TEXT, rating REAL, reviews INTEGER,
            stock INTEGER, tags TEXT
        );
        CREATE TABLE IF NOT EXISTS views (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT, product_id INTEGER, ts TEXT
        );
        CREATE TABLE IF NOT EXISTS cart_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT, product_id INTEGER, action TEXT, ts TEXT
        );
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT, items TEXT, total REAL,
            customer TEXT, status TEXT, created TEXT
        );
        """)
        count = db.execute("SELECT COUNT(*) as c FROM products").fetchone()["c"]
        if count == 0:
            products = [
                ("iPhone 15 Pro","Electronics","Apple",999,1099,"Latest iPhone with titanium design","📱",4.8,2341,50,"smartphone,apple,ios,mobile"),
                ("Samsung Galaxy S24","Electronics","Samsung",849,999,"Flagship Android with AI features","📱",4.7,1876,45,"smartphone,samsung,android,mobile"),
                ("MacBook Air M3","Laptops","Apple",1299,1399,"Ultra-thin laptop with M3 chip","💻",4.9,987,30,"laptop,apple,macbook,computer"),
                ("Dell XPS 15","Laptops","Dell",1199,1299,"Premium Windows laptop for creators","💻",4.6,765,25,"laptop,dell,windows,computer"),
                ("Sony WH-1000XM5","Audio","Sony",349,399,"Best-in-class noise cancelling headphones","🎧",4.8,3210,80,"headphones,sony,audio,wireless"),
                ("AirPods Pro 2","Audio","Apple",249,279,"Active noise cancellation earbuds","🎧",4.7,5432,100,"earbuds,apple,audio,wireless"),
                ("iPad Air","Tablets","Apple",749,799,"Powerful tablet for work and creativity","📱",4.7,1234,40,"tablet,apple,ipad"),
                ("Samsung Galaxy Tab S9","Tablets","Samsung",649,699,"Premium Android tablet","📱",4.6,876,35,"tablet,samsung,android"),
                ("Apple Watch Series 9","Wearables","Apple",399,429,"Advanced health tracking smartwatch","⌚",4.8,2109,60,"smartwatch,apple,wearable,fitness"),
                ("Garmin Fenix 7","Wearables","Garmin",699,749,"Rugged GPS multisport smartwatch","⌚",4.7,654,25,"smartwatch,garmin,gps,sports"),
                ("LG 27\" 4K Monitor","Monitors","LG",449,499,"Ultra-sharp 4K display for professionals","🖥️",4.6,543,20,"monitor,lg,4k,display"),
                ("Logitech MX Master 3","Accessories","Logitech",99,119,"Advanced wireless mouse","🖱️",4.8,8765,150,"mouse,logitech,wireless,productivity"),
                ("Mechanical Keyboard","Accessories","Keychron",129,149,"Wireless mechanical keyboard","⌨️",4.7,3421,75,"keyboard,keychron,mechanical,productivity"),
                ("Nintendo Switch OLED","Gaming","Nintendo",349,349,"Hybrid gaming console","🎮",4.9,6543,55,"gaming,nintendo,console"),
                ("PS5 Controller","Gaming","Sony",69,79,"DualSense wireless controller","🎮",4.8,9876,200,"gaming,sony,playstation,controller"),
                ("Kindle Paperwhite","E-Readers","Amazon",139,159,"Waterproof e-reader with adjustable light","📖",4.8,12345,120,"ereader,amazon,kindle,books"),
            ]
            db.executemany("INSERT INTO products(name,category,brand,price,original_price,description,image_emoji,rating,reviews,stock,tags) VALUES(?,?,?,?,?,?,?,?,?,?,?)", products)
        db.commit()

init_db()

# ── Recommendation Engine ──────────────────────────────────────────────────────

def get_recommendations(product_id, session_id, limit=4):
    with get_db() as db:
        target = db.execute("SELECT * FROM products WHERE id=?", (product_id,)).fetchone()
        if not target: return []

        all_products = db.execute("SELECT * FROM products WHERE id!=? AND stock>0", (product_id,)).fetchall()
        scored = []

        target_tags = set(target["tags"].split(",")) if target["tags"] else set()
        target_cat = target["category"]
        target_brand = target["brand"]

        for p in all_products:
            score = 0
            p_tags = set(p["tags"].split(",")) if p["tags"] else set()

            # Same category = high score
            if p["category"] == target_cat: score += 40
            # Same brand
            if p["brand"] == target_brand: score += 20
            # Tag overlap
            tag_overlap = len(target_tags & p_tags)
            score += tag_overlap * 10
            # Similar price range (±30%)
            price_diff = abs(p["price"] - target["price"]) / max(target["price"], 1)
            if price_diff < 0.3: score += 15
            # High rating boost
            score += p["rating"] * 3
            # Popularity
            score += min(p["reviews"] / 1000, 5)
            # Random noise for variety
            score += random.uniform(0, 5)

            scored.append((p, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [dict(p) for p, _ in scored[:limit]]

def get_trending(limit=4):
    with get_db() as db:
        # Most viewed recently
        viewed = db.execute("""
            SELECT product_id, COUNT(*) as cnt FROM views
            WHERE ts > datetime('now','-7 days')
            GROUP BY product_id ORDER BY cnt DESC LIMIT ?
        """, (limit,)).fetchall()
        if viewed:
            ids = [r["product_id"] for r in viewed]
            rows = db.execute(f"SELECT * FROM products WHERE id IN ({','.join('?'*len(ids))}) AND stock>0", ids).fetchall()
            if rows: return [dict(r) for r in rows]
        # Fallback: highest rated
        rows = db.execute("SELECT * FROM products WHERE stock>0 ORDER BY rating DESC, reviews DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]

# ── Routes ─────────────────────────────────────────────────────────────────────

@app.route("/api/products")
def products():
    cat = request.args.get("category","")
    search = request.args.get("search","").lower()
    sort = request.args.get("sort","featured")
    with get_db() as db:
        rows = db.execute("SELECT * FROM products WHERE stock>0").fetchall()
    data = [dict(r) for r in rows]
    for p in data:
        p["discount"] = round((1 - p["price"]/p["original_price"])*100) if p["original_price"]>p["price"] else 0
    if cat and cat!="All": data=[p for p in data if p["category"]==cat]
    if search: data=[p for p in data if search in p["name"].lower() or search in p["brand"].lower()]
    if sort=="price_asc": data.sort(key=lambda x:x["price"])
    elif sort=="price_desc": data.sort(key=lambda x:x["price"],reverse=True)
    elif sort=="rating": data.sort(key=lambda x:x["rating"],reverse=True)
    elif sort=="popular": data.sort(key=lambda x:x["reviews"],reverse=True)
    return jsonify({"success":True,"data":data})

@app.route("/api/products/<int:pid>")
def product(pid):
    session_id = request.args.get("session","anon")
    with get_db() as db:
        row = db.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
        if not row: return jsonify({"success":False,"error":"Not found"}),404
        # Track view
        db.execute("INSERT INTO views(session_id,product_id,ts) VALUES(?,?,?)", (session_id,pid,datetime.now().isoformat()))
        db.commit()
    p = dict(row)
    p["discount"] = round((1-p["price"]/p["original_price"])*100) if p["original_price"]>p["price"] else 0
    p["recommendations"] = get_recommendations(pid, session_id)
    return jsonify({"success":True,"data":p})

@app.route("/api/recommend/trending")
def trending():
    return jsonify({"success":True,"data":get_trending()})

@app.route("/api/recommend/similar/<int:pid>")
def similar(pid):
    recs = get_recommendations(pid,"",6)
    return jsonify({"success":True,"data":recs})

@app.route("/api/categories")
def categories():
    with get_db() as db:
        rows = db.execute("SELECT DISTINCT category FROM products").fetchall()
    return jsonify({"success":True,"data":["All"]+[r["category"] for r in rows]})

@app.route("/api/orders", methods=["POST"])
def order():
    b = request.get_json(silent=True) or {}
    for f in ["items","total","customer"]:
        if not b.get(f): return jsonify({"success":False,"error":f"{f} required"}),400
    with get_db() as db:
        db.execute("INSERT INTO orders(session_id,items,total,customer,status,created) VALUES(?,?,?,?,?,?)",
            (b.get("session_id","anon"), json.dumps(b["items"]), b["total"],
             json.dumps(b["customer"]), "confirmed", datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        db.commit()
        oid = db.execute("SELECT last_insert_rowid() as id").fetchone()["id"]
    return jsonify({"success":True,"data":{"order_id":oid,"status":"confirmed"}}),201

@app.route("/api/health")
def health(): return jsonify({"status":"ok"})

if __name__ == "__main__":
    print("🛒 E-Commerce API on http://localhost:5000")
    app.run(host="0.0.0.0", port=int(os.getenv("PORT",5000)), debug=True)
