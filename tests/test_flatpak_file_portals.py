"""Test bundled folder/screenshot portal helpers against a PRIVATE D-Bus only."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import time
import unittest
from gi.repository import Gio,GLib

XML='''<node>
<interface name="org.freedesktop.portal.FileChooser"><method name="OpenFile"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method></interface>
<interface name="org.freedesktop.portal.OpenURI"><method name="OpenFile"><arg type="s" direction="in"/><arg type="h" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method></interface>
<interface name="org.freedesktop.portal.Screenshot"><method name="Screenshot"><arg type="s" direction="in"/><arg type="a{sv}" direction="in"/><arg type="o" direction="out"/></method></interface>
</node>'''

class FilePortalsTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  if os.environ.get('JUH_TEST_PRIVATE_BUS')!='1':raise unittest.SkipTest('Requires a private test bus')
  cls.tmp=tempfile.TemporaryDirectory();cls.calls=[];cls.cancel=False;cls.valid_fd=False
  cls.bus=Gio.bus_get_sync(Gio.BusType.SESSION,None)
  owner=cls.bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','NameHasOwner',GLib.Variant('(s)',('org.freedesktop.portal.Desktop',)),None,0,2000,None).unpack()[0]
  if owner:raise RuntimeError('Refusing to replace desktop portal')
  cls.bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',GLib.Variant('(su)',('org.freedesktop.portal.Desktop',4)),None,0,2000,None)
  cls.reg=[cls.bus.register_object('/org/freedesktop/portal/desktop',iface,cls.method,None,None) for iface in Gio.DBusNodeInfo.new_for_xml(XML).interfaces]
  fm='''<node><interface name="org.freedesktop.FileManager1"><method name="ShowFolders"><arg type="as" direction="in"/><arg type="s" direction="in"/></method></interface></node>'''
  cls.bus.call_sync('org.freedesktop.DBus','/org/freedesktop/DBus','org.freedesktop.DBus','RequestName',GLib.Variant('(su)',('org.freedesktop.FileManager1',4)),None,0,2000,None)
  cls.reg.append(cls.bus.register_object('/org/freedesktop/FileManager1',Gio.DBusNodeInfo.new_for_xml(fm).interfaces[0],cls.method,None,None))
 @staticmethod
 def method(bus,sender,path,interface,method,args,invocation):
  cls=FilePortalsTest;values=args.unpack();cls.calls.append(interface)
  if interface=='org.freedesktop.FileManager1':
   cls.folders=values
   if cls.cancel:invocation.return_dbus_error('org.freedesktop.DBus.Error.AccessDenied','denied')
   else:invocation.return_value(GLib.Variant('()',()))
   return
  options=values[-1]
  result={};status=1 if cls.cancel else 0
  if interface.endswith('FileChooser'):
   result={'uris':GLib.Variant('as',[Path(cls.tmp.name).as_uri()])}
  elif interface.endswith('OpenURI'):
   fd=invocation.get_message().get_unix_fd_list().get(values[1])
   cls.valid_fd=stat.S_ISDIR(os.fstat(fd).st_mode);os.close(fd)
  else:result={'uri':GLib.Variant('s','file:///tmp/test-screenshot.png')}
  request='/org/freedesktop/portal/desktop/request/'+sender[1:].replace('.','_')+'/'+options['handle_token']
  invocation.return_value(GLib.Variant('(o)',(request,)))
  bus.emit_signal(sender,request,'org.freedesktop.portal.Request','Response',GLib.Variant('(ua{sv})',(status,result)))
 def run_helper(self,name):
  proc=subprocess.Popen([sys.executable,str(Path(__file__).resolve().parents[1]/'overlay'/name)],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  deadline=time.monotonic()+8
  while proc.poll() is None and time.monotonic()<deadline:
   while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
   time.sleep(.005)
  if proc.poll() is None:proc.kill()
  stdout,stderr=proc.communicate(timeout=2);self.assertEqual(proc.returncode,0,stderr)
  return stdout
 def setUp(self):
  type(self).calls.clear();type(self).cancel=False;type(self).valid_fd=False
 def test_folder_fd_forwarded(self):
  self.run_helper('portal_choose_folder.py');self.assertTrue(self.valid_fd)
  self.assertEqual(len(self.calls),2)
 def test_cancel_does_not_open_folder(self):
  type(self).cancel=True;self.run_helper('portal_choose_folder.py');self.assertEqual(len(self.calls),1)
 def test_files_uses_file_manager_not_a_chooser(self):
  helper=Path(__file__).resolve().parents[1]/'overlay/portal_open_folder.py'
  proc=subprocess.Popen([sys.executable,str(helper),'/tmp'],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
  deadline=time.monotonic()+8
  while proc.poll() is None and time.monotonic()<deadline:
   while GLib.MainContext.default().pending():GLib.MainContext.default().iteration(False)
   time.sleep(.005)
  if proc.poll() is None:proc.kill()
  _out,err=proc.communicate(timeout=2)
  self.assertEqual(proc.returncode,0,err)
  self.assertIn('org.freedesktop.FileManager1',self.calls)
  self.assertNotIn('org.freedesktop.portal.FileChooser',self.calls)
 def test_screenshot_requires_an_output_mode(self):
  helper=Path(__file__).resolve().parents[1]/'overlay/portal_screenshot.py'
  proc=subprocess.run([sys.executable,str(helper)],capture_output=True,text=True)
  self.assertEqual(proc.returncode,1)
  self.assertIn('--output',proc.stderr)
 @classmethod
 def tearDownClass(cls):
  for reg in cls.reg:cls.bus.unregister_object(reg)
  for name in ('org.freedesktop.portal.Desktop','org.freedesktop.FileManager1'):
   cls.bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                     "ReleaseName", GLib.Variant("(s)", (name,)), None, 0, 2000, None)
  cls.tmp.cleanup()

if __name__=='__main__':unittest.main()
