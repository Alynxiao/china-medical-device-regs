import importlib.util, os, pathlib, sys, tempfile, unittest
from unittest.mock import patch
ROOT=pathlib.Path(os.environ.get('REGS_TEST_ROOT', pathlib.Path(__file__).resolve().parents[1]))
spec=importlib.util.spec_from_file_location('check_env',ROOT/'scripts/check_env.py'); c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)
class BrowserRegression(unittest.TestCase):
 def test_empty_old_directory_is_not_browser(self):
  with tempfile.TemporaryDirectory(dir=ROOT.parent) as td:
   pathlib.Path(td,'ms-playwright','chromium-000').mkdir(parents=True)
   with patch.dict(os.environ,{'LOCALAPPDATA':td,'PLAYWRIGHT_BROWSERS_PATH':td},clear=False):
    self.assertFalse(c.has_browser())
 def test_missing_components_install_uses_current_python(self):
  with patch.object(c,'missing_components',side_effect=[['patchright==1.64.3'],[]]), patch.object(c,'child',return_value=type('R',(),{'returncode':0})()), patch.object(c,'has_browser',return_value=True), patch.object(c,'run_install',return_value=True) as install:
   self.assertTrue(c.ensure_environment(True))
   cmd=install.call_args.args[0]
   self.assertEqual(cmd[:4],[sys.executable,'-m','pip','install'])
   self.assertIn('patchright==1.64.3',cmd)
 def test_install_failure_stops(self):
  with patch.object(c,'missing_components',return_value=[]), patch.object(c,'has_browser',return_value=False) as probe, patch.object(c,'run_install',return_value=False):
   self.assertFalse(c.ensure_environment(True));self.assertEqual(probe.call_count,1)
 def test_browser_installed_must_reprobe(self):
  with patch.object(c,'missing_components',return_value=[]), patch.object(c,'has_browser',side_effect=[False,False]) as probe, patch.object(c,'run_install',return_value=True):
   self.assertFalse(c.ensure_environment(True));self.assertEqual(probe.call_count,2)
 def test_missing_browser_install_success(self):
  with patch.object(c,'missing_components',return_value=[]), patch.object(c,'has_browser',side_effect=[False,True]), patch.object(c,'run_install',return_value=True) as install:
   self.assertTrue(c.ensure_environment(True));self.assertEqual(install.call_args.args[0],[sys.executable,'-m','patchright','install','chromium'])
 def test_missing_components_must_revalidate(self):
  with patch.object(c,'missing_components',return_value=['patchright==1.64.3']), patch.object(c,'child',return_value=type('R',(),{'returncode':0})()), patch.object(c,'run_install',return_value=True), patch.object(c,'has_browser') as probe:
   self.assertFalse(c.ensure_environment(True));probe.assert_not_called()
 def test_no_install_reports_without_changes(self):
  with patch.object(c,'missing_components',return_value=['patchright']),patch.object(c,'run_install') as install:
   self.assertFalse(c.ensure_environment(False));install.assert_not_called()
 def test_entry_does_not_fetch_when_check_fails(self):
  spec=importlib.util.spec_from_file_location('entry',ROOT/'run.py');r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)
  with patch.object(sys,'argv',['run.py']),patch.object(r,'call',return_value=False) as call:
   self.assertEqual(r.main(),2);self.assertEqual(call.call_count,1)
 def test_existing_environment_does_not_install_or_upgrade(self):
  with patch.object(c,'missing_components',return_value=[]),patch.object(c,'has_browser',return_value=True),patch.object(c,'run_install') as install:
   self.assertTrue(c.ensure_environment(True));install.assert_not_called()
 def test_probe_launch_failure_is_not_accepted(self):
  with patch.object(c,'child',return_value=type('R',(),{'returncode':1,'stdout':'','stderr':'bad executable'})()):
   self.assertFalse(c.has_browser())
 def test_upgrade_includes_installation_files(self):
  spec=importlib.util.spec_from_file_location('upgrade',ROOT/'scripts/upgrade.py');u=importlib.util.module_from_spec(spec);spec.loader.exec_module(u)
  files={pathlib.Path(p).as_posix() for p in u.whitelisted_files(str(ROOT))}
  for p in ['scripts/check_env.py','scripts/test_installation.py','run.py','启动.bat']:
   self.assertIn(p,files)
if __name__=='__main__': unittest.main()
