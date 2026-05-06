from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse, FileResponse
import json, base64, os, sqlite3
from PIL import Image
from io import BytesIO

app = FastAPI()

PHOTO_DIR = "EnrollPhoto"
os.makedirs(PHOTO_DIR, exist_ok=True)

# ---------- DATABASE ----------
conn = sqlite3.connect("hr.db", check_same_thread=False)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT,
    photo TEXT
)
""")
conn.commit()

devices = []
hrs = []

# ---------- UI ----------
html = """
<!DOCTYPE html>
<html>
<head>
<style>
body { font-family: Arial; padding: 20px; background: #f5f5f5; }
h2 { color: #333; }
input, button { padding: 8px; margin: 5px; }
button { cursor: pointer; }
table { border-collapse: collapse; width: 100%; background: white; }
th, td { border: 1px solid #ddd; padding: 10px; text-align: center; }
th { background: #333; color: white; }
img { border-radius: 5px; }
#search { width: 250px; }
</style>
</head>

<body>

<h2>HR Panel</h2>

<input id="name" placeholder="Name">
<input id="id" placeholder="Personnel ID">
<input type="file" id="img">

<button onclick="add()">Add</button>

<h3>Users</h3>

<input id="search" placeholder="Search by name or ID" onkeyup="search()">

<table>
<thead>
<tr>
<th>ID</th>
<th>Name</th>
<th>Photo</th>
<th>Action</th>
</tr>
</thead>
<tbody id="table"></tbody>
</table>

<pre id="out"></pre>

<script>
let ws = new WebSocket("ws://127.0.0.1:8080/hrws");

ws.onmessage = e => {
 let data = JSON.parse(e.data);

 if(data.type === "list"){
    let tb = document.getElementById("table");
    tb.innerHTML = "";

    data.users.forEach(u=>{
        let row = `
        <tr>
        <td>${u.id}</td>
        <td>${u.name}</td>
        <td><img src="/photo/${u.photo}" width="60"></td>
        <td><button onclick="del(${u.id})">Delete</button></td>
        </tr>
        `;
        tb.innerHTML += row;
    });
 } else {
    document.getElementById("out").innerText = e.data;
 }
};

function toBase64(file){
 return new Promise(r=>{
  let fr=new FileReader();
  fr.onload=()=>r(fr.result.split(",")[1]);
  fr.readAsDataURL(file);
 });
}

async function add(){
 let name=document.getElementById("name").value;
 let id=parseInt(document.getElementById("id").value);
 let file=document.getElementById("img").files[0];

 if(!file){ alert("Select image"); return; }

 let img=await toBase64(file);

 ws.send(JSON.stringify({
  action:"add",
  id:id,
  name:name,
  img:img
 }));
}

function del(id){
 ws.send(JSON.stringify({
  action:"delete",
  id:id
 }));
}

function search(){
 let value = document.getElementById("search").value.toLowerCase();
 let rows = document.querySelectorAll("#table tr");

 rows.forEach(row=>{
    let text = row.innerText.toLowerCase();

    if(text.includes(value)){
        row.style.display = "";
    } else {
        row.style.display = "none";
    }
 });
}
</script>

</body>
</html>
"""

@app.get("/hr")
async def hr():
    return HTMLResponse(html)

# ---------- IMAGE ----------
def save_image(uid, img64):
    data = base64.b64decode(img64)
    img = Image.open(BytesIO(data)).convert("RGB")
    name = f"LF{uid:08d}.jpg"
    path = os.path.join(PHOTO_DIR, name)
    img.save(path)
    return name

def delete_image(uid):
    name = f"LF{uid:08d}.jpg"
    path = os.path.join(PHOTO_DIR, name)
    if os.path.exists(path):
        os.remove(path)

# ---------- DB ----------
def add_user(uid, name, photo):
    cur.execute("INSERT OR REPLACE INTO users VALUES (?, ?, ?)", (uid, name, photo))
    conn.commit()

def delete_user(uid):
    cur.execute("DELETE FROM users WHERE id=?", (uid,))
    conn.commit()

def get_users():
    cur.execute("SELECT id, name, photo FROM users")
    return [{"id": r[0], "name": r[1], "photo": r[2]} for r in cur.fetchall()]

# ---------- PHOTO ----------
@app.get("/photo/{filename}")
async def get_photo(filename: str):
    path = os.path.join(PHOTO_DIR, filename)
    return FileResponse(path)

# ---------- DEVICE ----------
@app.websocket("/ws")
async def device(ws: WebSocket):
    await ws.accept()
    devices.append(ws)

    try:
        while True:
            msg = await ws.receive_text()
            for h in hrs:
                await h.send_text(msg)
    except:
        devices.remove(ws)

# ---------- HR ----------
@app.websocket("/hrws")
async def hrws(ws: WebSocket):
    await ws.accept()
    hrs.append(ws)

    await ws.send_text(json.dumps({
        "type":"list",
        "users": get_users()
    }))

    try:
        while True:
            data = json.loads(await ws.receive_text())

            if data["action"] == "add":
                file = save_image(data["id"], data["img"])
                add_user(data["id"], data["name"], file)

            if data["action"] == "delete":
                delete_image(data["id"])
                delete_user(data["id"])

            await ws.send_text(json.dumps({
                "type":"list",
                "users": get_users()
            }))

            for d in devices:
                await d.send_text(json.dumps(data))

    except:
        hrs.remove(ws)

# ---------- RUN ----------
if __name__== "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)