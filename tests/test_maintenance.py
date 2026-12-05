import unittest,tempfile,json
from pathlib import Path
from test_fast_movies import Connection
from extensions import maintenance
class AgentStub:
 def __init__(self,c):self.cfg={'extension_data':tempfile.mkdtemp(),'allow_maintenance':True};self.types={'live':1};self.c=c;self.last=None
 def progress(self,j,result,status='running'):self.last=(json.loads(json.dumps(result)),status)
class Maintenance(unittest.TestCase):
 def setup_case(self):
  c=Connection();c.db.executescript("ALTER TABLE streams ADD COLUMN epg_id INTEGER;INSERT INTO streams(id,type,stream_display_name,stream_source) VALUES(1,1,'Old HD','[\"https://example.test/live.ts\"]');")
  a=AgentStub(c);j={'id':'a'*32,'kind':'maintenance','lease':'lease','server_id':'server','operation':'rename','ids':[1],'query':'','find':'Old','replace':'New','epg_id':0,'channel_id':'','bouquet_id':0,'preview_job_id':'','apply':False}
  return c,a,j
 def test_changed_row_rejects_whole_apply(self):
  c,a,j=self.setup_case();maintenance(a,c,j);token=a.last[0]['preview_token']
  c.db.execute("UPDATE streams SET stream_display_name='Someone else changed' WHERE id=1");c.db.commit()
  with self.assertRaises(ValueError):maintenance(a,c,{**j,'id':'b'*32,'apply':True,'preview_job_id':j['id'],'preview_token':token})
  self.assertEqual(c.db.execute('SELECT stream_display_name FROM streams').fetchone()[0],'Someone else changed')
 def test_apply_and_restore_with_backup(self):
  c,a,j=self.setup_case();maintenance(a,c,j);token=a.last[0]['preview_token']
  apply={**j,'id':'b'*32,'apply':True,'preview_job_id':j['id'],'preview_token':token};maintenance(a,c,apply)
  self.assertEqual(c.db.execute('SELECT stream_display_name FROM streams').fetchone()[0],'New HD')
  self.assertTrue((Path(a.cfg['extension_data'])/('backup-'+'b'*32+'.json')).exists())
  restore={**j,'id':'c'*32,'operation':'restore','find':'b'*32,'replace':''};maintenance(a,c,restore);token=a.last[0]['preview_token']
  maintenance(a,c,{**restore,'id':'d'*32,'apply':True,'preview_job_id':restore['id'],'preview_token':token})
  self.assertEqual(c.db.execute('SELECT stream_display_name FROM streams').fetchone()[0],'Old HD')
if __name__=='__main__':unittest.main()
