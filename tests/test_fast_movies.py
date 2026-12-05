"""Exercita SQL/commits em um adaptador SQLite; não substitui homologação em MariaDB."""
import json,sqlite3,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import test_core
from agent import Agent
from fast_movies import execute
class Cursor:
 def __init__(self,c):self.c=c;self.rows=None;self.lastrowid=None
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def execute(self,sql,args=()):
  self.c.calls+=1;self.rows=None
  if 'GET_LOCK' in sql:self.rows=[{'locked':1}];return
  if 'RELEASE_LOCK' in sql:self.rows=[{}];return
  sql=sql.replace('%s','?').replace(' FOR UPDATE','').replace('ON DUPLICATE KEY UPDATE on_demand=0','ON CONFLICT(stream_id,server_id) DO UPDATE SET on_demand=0')
  self.cur=self.c.db.execute(sql,args);self.lastrowid=self.cur.lastrowid
 def executemany(self,sql,args):
  self.c.calls+=1
  sql=sql.replace('%s','?').replace('ON DUPLICATE KEY UPDATE on_demand=0','ON CONFLICT(stream_id,server_id) DO UPDATE SET on_demand=0')
  self.cur=self.c.db.executemany(sql,args)
 def fetchall(self):return self.rows if self.rows is not None else [dict(r) for r in self.cur.fetchall()]
 def fetchone(self):return self.rows[0] if self.rows is not None else (lambda r:dict(r) if r else None)(self.cur.fetchone())
class Connection:
 def __init__(self):
  self.calls=0;self.commits=0;self.db=sqlite3.connect(':memory:');self.db.row_factory=sqlite3.Row
  self.db.executescript('''CREATE TABLE streams(id INTEGER PRIMARY KEY, type INTEGER,category_id TEXT,stream_display_name TEXT,stream_source TEXT,stream_icon TEXT,notes TEXT,direct_source INTEGER,channel_id TEXT,tmdb_id INTEGER,movie_properties TEXT,added INTEGER); CREATE TABLE streams_categories(id INTEGER PRIMARY KEY,category_name TEXT,category_type TEXT,is_adult INTEGER,parent_id INTEGER); CREATE TABLE streams_servers(stream_id INTEGER,server_id INTEGER,on_demand INTEGER,UNIQUE(stream_id,server_id)); CREATE TABLE bouquets(id INTEGER PRIMARY KEY,bouquet_movies TEXT); INSERT INTO bouquets VALUES(1,'[]');''')
 def cursor(self):return Cursor(self)
 def __enter__(self):return self
 def __exit__(self,*args):pass
 def commit(self):self.commits+=1;self.db.commit()
 def rollback(self):self.db.rollback()
class Fast(unittest.TestCase):
 def setup_agent(self,n=1200):
  c=Connection();a=Agent.__new__(Agent);a.cfg={'apply_imports':True,'movie_batch_size':500};a.types={'movie':2};a.report_at=0
  a.inv={'servers':[{'id':1}],'bouquets':[{'id':1}],'categories':[]};a.connect=lambda:c
  a.safe_lines=lambda url:iter(('#EXTM3U\n'+'\n'.join(f'#EXTINF:-1 group-title="Ação",Movie {i}\nhttps://example.test/movie/{i}.mp4' for i in range(n))).splitlines())
  a.progress=lambda j,result,status='running':None
  j={'id':'a'*32,'source_id':'source','url':'https://example.test/m3u','options':{'server_id':1,'bouquet_ids':[1],'direct_source':True,'on_demand':False,'allow_duplicates':False,'selected_total':n}}
  return a,c,j
 def test_bulk_import_updates_owned_and_preserves_metadata(self):
  a,c,j=self.setup_agent()
  execute(a,j)
  self.assertEqual(c.db.execute('SELECT count(*) FROM streams').fetchone()[0],1200)
  self.assertEqual(c.commits,3)
  self.assertLess(c.calls,40) # Queries depend on batches, not 1200 films.
  self.assertEqual(len(json.loads(c.db.execute('SELECT bouquet_movies FROM bouquets').fetchone()[0])),1200)
  c.db.execute('UPDATE streams SET movie_properties=? WHERE id=1',('{"plot":"preserve"}',));c.db.commit()
  execute(a,j)
  self.assertEqual(c.db.execute('SELECT count(*) FROM streams').fetchone()[0],1200)
  self.assertEqual(json.loads(c.db.execute('SELECT movie_properties FROM streams WHERE id=1').fetchone()[0])['plot'],'preserve')
 def test_cancellation_rolls_back_uncommitted_batch(self):
  a,c,j=self.setup_agent(100)
  def progress(j,result,status='running'):
   if c.db.execute('SELECT count(*) FROM streams').fetchone()[0]:raise RuntimeError('lease cancelled')
  a.progress=progress
  with self.assertRaises(RuntimeError):execute(a,j)
  self.assertEqual(c.db.execute('SELECT count(*) FROM streams').fetchone()[0],0)
 def test_dry_run_changes_nothing(self):
  a,c,j=self.setup_agent(100);a.cfg['apply_imports']=False;execute(a,j)
  self.assertEqual(c.db.execute('SELECT count(*) FROM streams').fetchone()[0],0)
  self.assertEqual(c.db.execute('SELECT count(*) FROM streams_categories').fetchone()[0],0)
if __name__=='__main__':unittest.main()
