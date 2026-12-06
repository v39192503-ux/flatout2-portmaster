"""Focused ownership/memory guard tests; fake PIDs never reach real os.kill."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('build_local_guard_tested',HERE/'build_local.py')
b=importlib.util.module_from_spec(spec);spec.loader.exec_module(b)
if __name__ == '__main__':
    sys.path.insert(0, str(HERE.parents[1]/'tools'))
    from test_workspace import acquire
    lease=acquire('flatout2','build-safety')
    CHECK=lease.path/'safety'
else:
    CHECK=Path(os.environ.get('FO2_TEST_SAFETY_WORK', str(HERE/'build-safety-check')))
CHECK.mkdir(exist_ok=True)
UID=os.getuid()


def reset():
    b.CANCEL.clear();b.BUDGET_FAILURE.clear();b.BUDGET_REASON.clear();b.ACTIVE.clear();b.STOP_AUDIT.clear();b.STOP_AUDIT_PATH=None


class SafetyTests(unittest.TestCase):
    def setUp(self):
        reset();self.proc={};self.signals=[]
        # Mandatory interception for every fake-process test, even tests which
        # intend to send no signal. A fake PID can never reach the real API.
        self.kill_patch=mock.patch.object(b.os,'kill',side_effect=self.kill);self.kill_patch.start();self.addCleanup(self.kill_patch.stop)
        self.info_patch=mock.patch.object(b,'process_info',side_effect=lambda pid:self.proc.get(pid));self.info_patch.start();self.addCleanup(self.info_patch.stop)
        self.children_patch=mock.patch.object(b,'process_children',side_effect=self.children);self.children_patch.start();self.addCleanup(self.children_patch.stop)
        self.directory=Path(tempfile.mkdtemp(prefix='unit-',dir=CHECK))
    def tearDown(self):reset()
    def add(self,pid,parent,start=None,uid=UID):
        self.proc[pid]={'pid':pid,'ppid':parent,'uid':uid,'starttime':start or str(pid*10),'state':'S'}
    def children(self,pid):return [n for n,x in self.proc.items()if x['ppid']==pid] if pid in self.proc else None
    def kill(self,pid,number):
        self.signals.append((pid,number));self.proc[pid]['state']='Z'
    def root(self,pid=1001):
        self.add(pid,999);p=types.SimpleNamespace(pid=pid,returncode=None);identity=b.birth_identity(self.proc[pid]);b.ACTIVE[pid]=(p,identity);return p,identity
    def test_owned_grandchild_leaf_then_parent_then_root(self):
        p,identity=self.root();self.add(1002,1001);self.add(1003,1002)
        b.stop_owned_children(timeout=.1,grace=.001,poll_interval=.001)
        self.assertEqual(self.signals,[(1003,signal.SIGTERM),(1002,signal.SIGTERM),(1001,signal.SIGTERM)])
        self.assertTrue(all(row['target']['uid']==UID for row in b.STOP_AUDIT if row['action']=='sent'))
        self.assertEqual(len(b.STOP_AUDIT[0]['ancestry']),3)
    def test_foreign_uid_descendant_and_root_not_signaled(self):
        self.root();self.add(1002,1001,uid=UID+1)
        b.stop_owned_children(timeout=.005,grace=.001,poll_interval=.001)
        self.assertEqual(self.signals,[])
        self.assertTrue(any(row['action']=='stop_incomplete'for row in b.STOP_AUDIT))
    def test_reused_descendant_identity_not_signaled(self):
        p,identity=self.root();self.add(1002,1001)
        record=b.owned_tree(p,identity)[-1];self.proc[1002]['starttime']='REUSED'
        self.assertFalse(b.signal_owned_leaf(record,signal.SIGTERM));self.assertEqual(self.signals,[])
    def test_reused_root_blocks_descendant_signal(self):
        p,identity=self.root();self.add(1002,1001);record=b.owned_tree(p,identity)[-1]
        self.proc[1001]['starttime']='REUSED'
        self.assertFalse(b.signal_owned_leaf(record,signal.SIGTERM));self.assertEqual(self.signals,[])
    def test_reparented_descendant_not_signaled(self):
        p,identity=self.root();self.add(1002,1001);record=b.owned_tree(p,identity)[-1]
        self.proc[1002]['ppid']=9999
        self.assertFalse(b.signal_owned_leaf(record,signal.SIGTERM));self.assertEqual(self.signals,[])
    def test_missing_proc_skipped(self):
        p,identity=self.root();del self.proc[p.pid]
        b.stop_owned_children(timeout=.005,poll_interval=.001)
        self.assertEqual(self.signals,[])
    def test_unreadable_children_blocks_parent(self):
        self.root()
        with mock.patch.object(b,'process_children',return_value=None):b.stop_owned_children(timeout=.005,poll_interval=.001)
        self.assertEqual(self.signals,[])
    def test_sigkill_escalates_only_verified_leaves(self):
        self.root();self.add(1002,1001)
        def stubborn(pid,number):
            self.signals.append((pid,number))
            if number==signal.SIGKILL:self.proc[pid]['state']='Z'
        with mock.patch.object(b.os,'kill',side_effect=stubborn):b.stop_owned_children(timeout=.1,grace=.001,poll_interval=.001)
        self.assertEqual(self.signals,[(1002,signal.SIGTERM),(1002,signal.SIGKILL),(1001,signal.SIGTERM),(1001,signal.SIGKILL)])
    def test_ppid_scan_fallback_uses_only_actual_parent_links(self):
        self.root();self.add(1002,1001);self.add(1003,9999);self.add(1004,1001,uid=UID+1)
        entries=[types.SimpleNamespace(name=str(pid))for pid in self.proc]+[types.SimpleNamespace(name='self')]
        scan=mock.MagicMock();scan.__enter__.return_value=iter(entries)
        with mock.patch.object(b.os,'scandir',return_value=scan):self.assertEqual(b.ppid_children(1001),[1002,1004])
        self.assertEqual(self.signals,[])

    def test_low_memory_before_start_preserves_existing_log(self):
        log=self.directory/'compile.log';log.write_bytes(b'previous evidence')
        with mock.patch.object(b,'memory_available',return_value=2*b.GIB),mock.patch.object(b.subprocess,'Popen')as popen:
            result=b.run_logged(['fake-compiler'],log,{},self.directory,guard_memory=True)
        self.assertEqual(result['exit'],75);self.assertTrue(result['cancelled_before_start']);popen.assert_not_called();self.assertEqual(log.read_bytes(),b'previous evidence')
    def test_wnohang_live_budget_abort_is_75(self):
        p,identity=self.root();b.ACTIVE.clear()
        usage=types.SimpleNamespace(ru_maxrss=123)
        waits=[(0,0,None),(p.pid,signal.SIGTERM,usage)]
        with mock.patch.object(b.subprocess,'Popen',return_value=p),mock.patch.object(b.os,'wait4',side_effect=waits)as wait4,mock.patch.object(b,'memory_available',side_effect=[4*b.GIB,2*b.GIB]),mock.patch.object(b.time,'sleep',return_value=None):
            result=b.run_logged(['fake-compiler'],self.directory/'compile.log',{},self.directory,guard_memory=True)
        self.assertEqual(result['exit'],75);self.assertEqual(result['process_exit'],-signal.SIGTERM);self.assertEqual(result['memory_guard']['minimum_available_bytes'],2*b.GIB)
        self.assertTrue(all(call.args[1]==os.WNOHANG for call in wait4.call_args_list));self.assertEqual(b.ACTIVE,{})
    def test_user_cancel_is_130_and_prevents_start(self):
        b.CANCEL.set()
        with mock.patch.object(b.subprocess,'Popen')as popen:result=b.run_logged(['fake'],self.directory/'unused',{},self.directory,guard_memory=True)
        self.assertEqual(result['exit'],130);self.assertFalse(result['budget_failure']);popen.assert_not_called()
    def test_budget_abort_does_not_replace_completed_object_or_receipt(self):
        obj=self.directory/'cached.o';header=bytearray(20);header[:6]=b'\x7fELF\x02\x01';struct.pack_into('<HH',header,16,1,183);obj.write_bytes(header)
        source=self.directory/'unit.c';source.write_text('int unit;\n');receipt=self.directory/'receipt.json';temporary=self.directory/'cached.o.tmp';temporary.write_bytes(b'interrupted partial')
        job={'target':'fixture','source':source,'object':obj,'temporary':temporary,'receipt':receipt,'depfile':self.directory/'unused.d','log':self.directory/'compile.log','command':['fake-compiler'],'fingerprint':'same'}
        b.atomic_json(receipt,{'command':job['command'],'fingerprint':'same','object_sha256':b.sha(obj),'dependencies':{str(source):b.sha(source)}})
        before=(obj.read_bytes(),receipt.read_bytes(),temporary.read_bytes());self.assertTrue(b.cached(job))
        with mock.patch.object(b,'run_logged',return_value={'exit':75,'rss_bytes':123,'seconds':.1,'budget_failure':True}):row=b.compile_one(job,{},self.directory)
        self.assertEqual(row['exit'],75);self.assertEqual(before,(obj.read_bytes(),receipt.read_bytes(),temporary.read_bytes()));self.assertTrue(b.cached(job))
    def test_memory_floor_boundary(self):
        with mock.patch.object(b,'memory_available',return_value=3*b.GIB):self.assertEqual(b.guarded_memory_sample(),3*b.GIB)
        self.assertFalse(b.CANCEL.is_set())
        with mock.patch.object(b,'memory_available',return_value=3*b.GIB-1):b.guarded_memory_sample()
        self.assertTrue(b.BUDGET_FAILURE.is_set());self.assertTrue(b.CANCEL.is_set())


def real_tree_probe():
    reset();directory=lease.evidence/'real-tree';directory.mkdir();b.STOP_AUDIT_PATH=directory/'stop-audit.json'
    # Actual native Python process hierarchy, created solely by this probe. All
    # levels naturally finish after seven seconds if stopping fails; no external
    # process, process group, daemon or chat session is selected.
    fd=lease.pass_fds[0]
    leaf='import time; time.sleep(7)'
    child='import subprocess,sys; p=subprocess.Popen([sys.executable,"-P","-c",'+repr(leaf)+'],pass_fds=('+str(fd)+',)); print("LEAF",p.pid,flush=True); p.wait()'
    root='import subprocess,sys; p=subprocess.Popen([sys.executable,"-P","-c",'+repr(child)+'],pass_fds=('+str(fd)+',)); print("CHILD",p.pid,flush=True); p.wait()'
    samples=iter([8*b.GIB]*4+[2*b.GIB]*100)
    with mock.patch.object(b,'memory_available',side_effect=lambda:next(samples)):
        result=b.run_logged([sys.executable,'-P','-c',root],directory/'tree.log',
                            os.environ.copy(),CHECK,guard_memory=True,pass_fds=lease.pass_fds)
    b.atomic_json(directory/'probe-result.json',result)
    sent=[row for row in b.STOP_AUDIT if row['action']=='sent'];targets={row['target']['pid']:row['target']for row in sent}
    owned={identity['pid']:identity for row in sent for identity in row['ancestry']}
    alive=[identity for pid,identity in owned.items()if b.live_identity(b.process_info(pid),identity)]
    assert result['exit']==75 and not alive and not b.ACTIVE,(result,alive)
    assert any(len(row['ancestry'])==3 for row in sent),'Probe did not verify a real grandchild stop'
    assert len(owned)>=3,'Probe did not exercise a three-level task-owned tree'
    # A parent may exit on its own as soon as its child is reaped.
    evidence={'result':result,'stop_audit':str(b.STOP_AUDIT_PATH),'log':str(directory/'tree.log'),'signaled_distinct_owned_processes':len(targets),'verified_owned_processes':len(owned),'maximum_verified_ancestry':max(len(row['ancestry'])for row in sent),'all_verified_birth_identities_stopped':not alive,'memory_values_injected':True,'real_os_kill_only_for_probe_created_verified_tree':True}
    reset();return evidence


if __name__=='__main__':
    stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromTestCase(SafetyTests)
    with contextlib.redirect_stdout(stream):result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite)
    unit_log=lease.evidence/'unit-results.txt'
    unit_log.write_text(stream.getvalue());print(stream.getvalue())
    if not result.wasSuccessful():raise SystemExit(1)
    probe=real_tree_probe()
    report={'status':'passed','fake_signal_tests':result.testsRun,'fake_process_os_kill_intercepted':True,'unit_log':str(unit_log),'real_owned_tree_probe':probe,'driver_sha256':hashlib.sha256((HERE/'build_local.py').read_bytes()).hexdigest(),'not_run':['Real clang compilation','Full engine build','APK build/install','Actual low-system-memory condition']}
    (lease.evidence/'build-local-safety-validation.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
