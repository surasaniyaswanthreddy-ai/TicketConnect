import os,tempfile,time
from pathlib import Path
os.environ['TICKET_DB']=str(Path(tempfile.mkdtemp())/'test.db')
from main import app,db
from fastapi.testclient import TestClient
def test_booking_flow():
 with TestClient(app) as c:
  def auth(email):
   a={'email':email,'password':'test-password'}
   assert c.post('/api/register',json=a).status_code==200
   return {'Authorization':'Bearer '+c.post('/api/login',json=a).json()['token']}
  a=auth('a@example.test'); b=auth('b@example.test')
  assert len(c.get('/api/movies').json())==6
  assert c.post('/api/hold',json={'show':0,'seats':['A1']}).status_code==401
  h=c.post('/api/hold',headers=a,json={'show':0,'seats':['A1']}); assert h.status_code==200
  k=h.json()['id']; assert c.post('/api/hold',headers=b,json={'show':0,'seats':['A1']}).status_code==409
  assert c.post(f'/api/bookings/{k}/pay',headers=b,json={'success':True}).status_code==409
  assert c.post(f'/api/bookings/{k}/pay',headers=a,json={'success':True}).json()['status']=='confirmed'
  assert c.post(f'/api/bookings/{k}/cancel',headers=a).status_code==200
  h=c.post('/api/hold',headers=b,json={'show':0,'seats':['A1']}).json()
  with db() as conn: conn.execute('UPDATE bookings SET expires=? WHERE id=?',(time.time()-1,h['id']))
  assert 'A1' not in c.get('/api/shows/0/seats').json()['occupied']
  assert c.post('/api/hold',headers=a,json={'show':0,'seats':['A1','A1']}).status_code==400
  h=c.post('/api/hold',headers=a,json={'show':0,'seats':['A2']}).json()
  assert c.post(f"/api/bookings/{h['id']}/pay",headers=a,json={'success':False}).json()['status']=='cancelled'
  with c.websocket_connect('/ws/0') as w: assert w.receive_json()=={}
