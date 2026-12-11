import sqlite3,time,os,secrets,hashlib,hmac,asyncio
from pathlib import Path
from contextlib import contextmanager,asynccontextmanager
import jwt
from fastapi import FastAPI,HTTPException,Depends,WebSocket,WebSocketDisconnect
from fastapi.security import HTTPBearer
from pydantic import BaseModel,Field
BASE=Path(__file__).parent
DB=os.getenv('TICKET_DB',str(BASE/'tickets.db'))
KEY=(BASE/'.secret').read_text().strip() if (BASE/'.secret').exists() else os.environ['TICKET_SECRET']
MOVIES=[('Interstellar','Science fiction','Space, time and the survival of humanity.'),('Inception','Thriller','A journey through layers of dreams.'),('The Dark Knight','Action','A city faces its greatest challenge.'),('Dune: Part Two','Adventure','A struggle for the future of a desert world.'),('Oppenheimer','Drama','The story of a scientist and his legacy.'),('Avatar','Fantasy','Explore a distant world.')]
SEATS=[f'{r}{n}' for r in 'ABCDE' for n in range(1,9)]
@contextmanager
def db():
 c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
 try:
  c.execute('BEGIN IMMEDIATE'); yield c; c.commit()
 except BaseException: c.rollback(); raise
 finally: c.close()
def init():
 with db() as c:
  c.execute('CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,password TEXT)')
  c.execute('CREATE TABLE IF NOT EXISTS bookings(id TEXT PRIMARY KEY,user INTEGER,show INTEGER,seats TEXT,status TEXT,expires REAL)')
  c.execute('CREATE TABLE IF NOT EXISTS seats(show INTEGER,seat TEXT,booking TEXT,PRIMARY KEY(show,seat))')
def expire(c):
 c.execute("DELETE FROM seats WHERE booking IN (SELECT id FROM bookings WHERE status='held' AND expires<=?)",(time.time(),))
 c.execute("UPDATE bookings SET status='expired' WHERE status='held' AND expires<=?",(time.time(),))
def snapshot(show):
 with db() as c:
  expire(c); return {r['seat']:r['status'] for r in c.execute('SELECT s.seat,b.status FROM seats s JOIN bookings b ON s.booking=b.id WHERE s.show=?',(show,))}
@asynccontextmanager
async def lifespan(app):
 init()
 async def sweep():
  while True:
   with db() as c: expire(c)
   await asyncio.sleep(2)
 task=asyncio.create_task(sweep())
 try: yield
 finally: task.cancel()
app=FastAPI(title='TicketConnect',lifespan=lifespan)
class Credentials(BaseModel):
 email:str=Field(min_length=3,max_length=120)
 password:str=Field(min_length=8,max_length=128)
class Hold(BaseModel):
 show:int
 seats:list[str]=Field(min_length=1,max_length=8)
class Payment(BaseModel):
 success:bool=True
def password(p,s): return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),600000).hex()
def user(t=Depends(HTTPBearer())):
 try: return int(jwt.decode(t.credentials,KEY,algorithms=['HS256'])['sub'])
 except Exception: raise HTTPException(401,'Invalid token')
@app.post('/api/register')
def register(a:Credentials):
 s=secrets.token_hex(16)
 try:
  with db() as c: c.execute('INSERT INTO users(email,password) VALUES (?,?)',(a.email.lower().strip(),s+':'+password(a.password,s)))
 except sqlite3.IntegrityError: raise HTTPException(409,'Account exists')
 return {'ok':True}
@app.post('/api/login')
def login(a:Credentials):
 with db() as c: r=c.execute('SELECT * FROM users WHERE email=?',(a.email.lower().strip(),)).fetchone()
 if not r: raise HTTPException(401,'Invalid credentials')
 s,h=r['password'].split(':')
 if not hmac.compare_digest(h,password(a.password,s)): raise HTTPException(401,'Invalid credentials')
 return {'token':jwt.encode({'sub':str(r['id']),'exp':int(time.time())+86400},KEY,algorithm='HS256')}
@app.get('/api/movies')
def movies(): return [{'id':i,'title':m[0],'genre':m[1],'description':m[2],'shows':[{'id':i*3+j,'time':t} for j,t in enumerate(['11:00 AM','3:00 PM','7:00 PM'])]} for i,m in enumerate(MOVIES)]
def valid(show):
 if not 0<=show<len(MOVIES)*3: raise HTTPException(404,'Show not found')
@app.get('/api/shows/{show}/seats')
def seats(show:int):
 valid(show); return {'seats':SEATS,'occupied':snapshot(show)}
@app.websocket('/ws/{show}')
async def ws(w:WebSocket,show:int):
 await w.accept()
 if not 0<=show<len(MOVIES)*3: await w.close(); return
 try:
  while True:
   await w.send_json(await asyncio.to_thread(snapshot,show)); await asyncio.sleep(1)
 except (WebSocketDisconnect,RuntimeError): pass
@app.post('/api/hold')
def hold(a:Hold,u=Depends(user)):
 valid(a.show)
 if len(set(a.seats))!=len(a.seats) or not set(a.seats)<=set(SEATS): raise HTTPException(400,'Invalid seats')
 b=secrets.token_hex(8); end=time.time()+120
 try:
  with db() as c:
   expire(c); c.execute('INSERT INTO bookings VALUES (?,?,?,?,?,?)',(b,u,a.show,','.join(a.seats),'held',end))
   c.executemany('INSERT INTO seats VALUES (?,?,?)',[(a.show,s,b) for s in a.seats])
 except sqlite3.IntegrityError: raise HTTPException(409,'Seat already reserved')
 return {'id':b,'expires':end,'amount':200*len(a.seats)}
@app.get('/api/bookings')
def bookings(u=Depends(user)):
 with db() as c:
  expire(c); return [dict(r) for r in c.execute('SELECT id,show,seats,status,expires FROM bookings WHERE user=? ORDER BY rowid DESC',(u,))]
@app.post('/api/bookings/{b}/pay')
def pay(b:str,a:Payment,u=Depends(user)):
 with db() as c:
  expire(c); r=c.execute('SELECT * FROM bookings WHERE id=? AND user=?',(b,u)).fetchone()
  if not r or r['status']!='held': raise HTTPException(409,'Reservation unavailable')
  status='confirmed' if a.success else 'cancelled'
  c.execute('UPDATE bookings SET status=? WHERE id=?',(status,b))
  if not a.success: c.execute('DELETE FROM seats WHERE booking=?',(b,))
 return {'status':status,'ticket':b}
@app.post('/api/bookings/{b}/cancel')
def cancel(b:str,u=Depends(user)):
 with db() as c:
  expire(c); r=c.execute('SELECT * FROM bookings WHERE id=? AND user=?',(b,u)).fetchone()
  if not r or r['status'] not in ('held','confirmed'): raise HTTPException(409,'Cannot cancel')
  c.execute("UPDATE bookings SET status='cancelled' WHERE id=?",(b,)); c.execute('DELETE FROM seats WHERE booking=?',(b,))
 return {'status':'cancelled'}
