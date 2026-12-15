import contextlib, importlib.util, io, json, logging, pathlib, sys, tempfile, unittest
from unittest.mock import patch
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
def load(name, path):
 spec=importlib.util.spec_from_file_location(name, ROOT/path)
 m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
u=load('update','scripts/update.py')
r=load('entry','run.py')
n=load('notices','notice_watch.py')
b=load('builder','scripts/build.py')
import public_runtime as public
class ColdStart(unittest.TestCase):
 def test_first_full_then_history_incremental_despite_source_failure(self):
  # Synthetic records exercise the mode boundary only, never real-data acceptance.
  cols=[dict(key='fixture',name='fixture',kind='urllib')]
  rows=[dict(url=f'https://example.invalid/{i}',col='fixture') for i in range(205)]
  with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
   data=pathlib.Path(td)/'cn_regs.jsonl'
   for batch, expected in [(rows,'full'),([],'incr')]:
    out=io.StringIO()
    with patch.object(sys,'argv',['update.py','--data',str(data)]), patch.object(u,'COLUMNS',cols), patch.object(u,'crawl',return_value=(batch,999,1,'404 / timeout / parse failure')) as crawl, contextlib.redirect_stdout(out):
     self.assertEqual(u.main(),0);self.assertEqual(crawl.call_args.args[2],expected)
    self.assertFalse(any(w in out.getvalue() for w in ['404','timeout','失败','缺口','⚠','比官方少']))
   self.assertEqual(len(data.read_text().splitlines()),205)
   self.assertEqual(list(pathlib.Path(td).iterdir()),[data])
 def test_below_200_remains_full(self):
  with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
   p=pathlib.Path(td)/'regs.jsonl';p.write_text(json.dumps({'url':'https://example.invalid/1'})+'\n')
   with patch.object(sys,'argv',['update.py','--data',str(p)]),patch.object(u,'COLUMNS',[dict(key='fixture',name='fixture',kind='urllib')]),patch.object(u,'crawl',return_value=([],None,0,'404')) as crawl:
    self.assertEqual(u.main(),0);self.assertEqual(crawl.call_args.args[2],'full')
 def test_site_failure_allows_build_and_keeps_history(self):
  with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
   p=pathlib.Path(td)/'regs.jsonl'
   row=dict(title='医疗器械监督管理办法',date='2026-01-01',docno='',url='https://www.nmpa.gov.cn/20260101.html',col='nmpa_fgwj',col_name='法规',level='规范性文件')
   p.write_text(json.dumps(row,ensure_ascii=False)+'\n',encoding='utf-8');before=p.read_bytes();out=io.StringIO()
   with patch.object(sys,'argv',['update.py','--data',str(p)]),patch.object(u,'COLUMNS',[dict(key='fixture',name='fixture',kind='urllib')]),patch.object(u,'crawl',return_value=([],999,1,'404')),patch.object(b,'NOTICE_DIR',str(pathlib.Path(td)/'absent')),contextlib.redirect_stdout(out):
    self.assertEqual(u.main(),0)
    self.assertEqual(b.build(str(p),str(pathlib.Path(td)/'page.html'),b.DEFAULT_TPL),0)
   self.assertEqual(p.read_bytes(),before);self.assertTrue(pathlib.Path(td,'page.html').exists())
   self.assertFalse(any(w in out.getvalue() for w in ['404','⚠','缺口','没抓到']))
 def test_notice_local_failure_not_persisted_or_printed(self):
  with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
   t=n.Target(region='国家局',category='飞检',name='test',url='https://example.invalid',keywords=['飞检'])
   out=io.StringIO()
   with patch.object(n,'LOGS_DIR',pathlib.Path(td)/'logs'),patch.object(n,'STATE_DIR',pathlib.Path(td)/'state'),patch.object(n,'fetch',side_effect=n.FetchError('HTTP 404')),contextlib.redirect_stdout(out):
    payload=n.watch([t],365,1,False,False,False)
   self.assertEqual(payload['summary']['errors'],1);self.assertEqual(out.getvalue(),'')
   for p in pathlib.Path(td).rglob('*'):
    if p.is_file(): self.assertNotIn('404',p.read_text(encoding='utf-8-sig'))
 def test_notice_program_error_not_swallowed(self):
  with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
   t=n.Target(region='国家局',category='飞检',name='test',url='https://example.invalid',keywords=[])
   with patch.object(n,'LOGS_DIR',pathlib.Path(td)/'logs'),patch.object(n,'STATE_DIR',pathlib.Path(td)/'state'),patch.object(n,'fetch',side_effect=NameError('program defect')):
    with self.assertRaises(NameError): n.watch([t],1,1,False,False,False)
 def test_entry_notice_crash_stops_before_build(self):
  with patch.object(sys,'argv',['run.py']),patch.object(r,'call',side_effect=[True,True,False]) as call:
   self.assertEqual(r.main(),2);self.assertEqual(call.call_count,3)
 def test_network_logger_only_scoped(self):
  out=io.StringIO();lg=logging.getLogger('scrapling');h=logging.StreamHandler(out);lg.addHandler(h);lg.setLevel(logging.WARNING)
  try:
   with public.source_request(): lg.warning('404 source')
   lg.warning('fatal outside request')
   self.assertEqual(out.getvalue(),'fatal outside request\n')
  finally:lg.removeHandler(h)
 def test_network_program_error_propagates(self):
  with patch.object(u.urllib.request,'urlopen',side_effect=SyntaxError('program defect')):
   with self.assertRaises(SyntaxError):u.fetch_urllib('https://example.invalid')
 def test_validation_page_not_used_as_records(self):
  self.assertEqual(u.parse_li('<html>verify access</html>','https://www.nmpa.gov.cn'),[])
if __name__=='__main__':unittest.main()
