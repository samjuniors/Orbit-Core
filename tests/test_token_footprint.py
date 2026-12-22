"""Guards for the context Orbit adds to every host session (tool list and start-up docs)."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'source' / 'runtime'))
import orbit_mcp  # noqa: E402


def tools_list():
    reply = orbit_mcp.handle(None, {'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})
    return reply['result']['tools']


class AdvertisedSchemaTests(unittest.TestCase):
    def test_default_list_is_the_full_unchanged_catalog(self):
        with mock.patch.dict(os.environ, {'ORBIT_TOOLSET': ''}):
            self.assertEqual(tools_list(), orbit_mcp.TOOLS)

    def test_core_toolset_is_opt_in_and_other_tools_stay_callable(self):
        with mock.patch.dict(os.environ, {'ORBIT_TOOLSET': 'core'}):
            names = {t['name'] for t in tools_list()}
        self.assertEqual(names, set(orbit_mcp.CORE_TOOLS))
        for name in ('orbit_project_resume', 'orbit_project_scan', 'orbit_task_plan',
                     'orbit_task_list', 'orbit_project_checkpoint'):
            self.assertIn(name, orbit_mcp.SERVER_INSTRUCTIONS)
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {
                'ORBIT_TOOLSET': 'core', 'ORBIT_LOCAL_DB': str(Path(tmp) / 'm.sqlite3')}):
            conn = orbit_mcp.db_connect()
            try:
                reply = orbit_mcp.handle(conn, {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/call',
                                                'params': {'name': 'orbit_gate_evaluate',
                                                           'arguments': {'checks': [{'name': 'x', 'passed': True}]}}})
            finally:
                conn.close()
        self.assertNotIn('error', reply)

    def test_tool_results_use_compact_json(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(os.environ, {
                'ORBIT_LOCAL_DB': str(Path(tmp) / 'm.sqlite3')}):
            conn = orbit_mcp.db_connect()
            try:
                reply = orbit_mcp.handle(conn, {'jsonrpc': '2.0', 'id': 3, 'method': 'tools/call',
                                                'params': {'name': 'orbit_memory_recall',
                                                           'arguments': {'project': 'demo'}}})
            finally:
                conn.close()
        text = reply['result']['content'][0]['text']
        self.assertEqual(text, json.dumps(json.loads(text), ensure_ascii=False, separators=(',', ':')))


class StartupDocTests(unittest.TestCase):
    def test_handoff_read_at_session_start_stays_small(self):
        size = (ROOT / 'docs' / 'AGENT-HANDOFF.md').stat().st_size
        self.assertLess(size, 24 * 1024,
                        'Move older dated snapshots to docs/AGENT-HANDOFF-HISTORY.md (see section 6).')


if __name__ == '__main__':
    unittest.main()
